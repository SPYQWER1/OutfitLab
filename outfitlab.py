"""Local-first garment catalog curation; no network, no source DB writes."""
from __future__ import annotations
import argparse, hashlib, json, sqlite3
from contextlib import closing
from pathlib import Path

RULES = {
    "吊带": 3, "抹胸": 4, "露肩": 3, "露背": 5, "开衩": 4,
    "镂空": 4, "短裙": 2, "修身": 2, "蕾丝": 3, "丝袜": 2,
    "挂脖": 3, "低领": 3, "V领": 2, "一字肩": 3, "高跟": 1,
    "紧身": 2, "透肤": 2, "网纱": 3, "鱼尾": 1, "裹身": 2,
    "不对称": 2, "斜肩": 2, "细肩带": 3, "亮片": 2, "丝绒": 1,
}
STYLE = {
    "轻熟": {"修身", "裹身", "鱼尾", "挂脖", "V领"},
    "辣妹": {"短裙", "吊带", "抹胸", "镂空", "斜肩", "细肩带"},
    "派对": {"亮片", "抹胸", "开衩", "露背", "高跟"},
    "甜酷": {"蕾丝", "网纱", "一字肩", "不对称"},
}
IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp"}
LICENSES = {"CC0-1.0", "CC-BY-4.0", "CC-BY-SA-4.0"}
ROOT = Path(__file__).resolve().parent
PRIVATE = ROOT / "local"

def classify(description: str):
    labels = [tag for tag in RULES if tag.casefold() in description.casefold()]
    # Synonyms should not inflate ranking.
    score = sum(RULES[k] for k in labels)
    for group in ({"露肩", "一字肩", "斜肩"}, {"修身", "紧身", "裹身"}, {"吊带", "细肩带"}):
        scores = sorted((RULES[k] for k in labels if k in group), reverse=True)
        score -= sum(scores[1:])
    styles = [name for name, terms in STYLE.items() if len(terms.intersection(labels)) >= 2]
    return labels, score, styles or ["风格待确认"]

def valid_image_path(folder: Path, name: str):
    if "/" in name or "\\" in name or Path(name).name != name:
        return None
    f = folder / name
    if f.suffix.lower() not in IMAGE_SUFFIXES or f.is_symlink() or not f.is_file():
        return None
    if f.resolve().parent != folder.resolve():
        return None
    return f.resolve()

def select_catalog(db: Path, images: Path, limit: int=200, min_score: int=5):
    if not 1 <= limit <= 10000:
        raise ValueError("limit must be 1 to 10000")
    records = []
    with closing(sqlite3.connect(db.resolve().as_uri()+"?mode=ro", uri=True)) as con:
        rows = con.execute("SELECT rep_id,rep_filename,outfit_name,items_detail,shoes,accessories FROM outfit_catalog").fetchall()
    for rid, name, title, detail, shoes, accessories in rows:
        tags, score, styles = classify(" ".join(v or "" for v in (title, detail, shoes)))
        if score < min_score:
            continue
        f = valid_image_path(images, name)
        if f is None:
            continue
        records.append({"id": f"local-{rid}", "title": title, "description": detail,
                        "tags": tags, "styles": styles, "score": score,
                        "image": f.as_uri(), "file": str(f), "rights": "unverified"})
    records.sort(key=lambda r: (-r["score"], r["id"]))
    # Exact duplicates only; no per-batch full-library outfit matching.
    selected, seen = [], set()
    for row in records:
        digest = hashlib.sha256(Path(row["file"]).read_bytes()).hexdigest()
        if digest in seen:
            continue
        seen.add(digest)
        selected.append(dict(row, sha256=digest))
        if len(selected) == limit:
            break
    return selected, {"catalog": len(rows), "matched": len(records), "selected": len(selected), "rights_verified": 0}

def render_view(rows, target: Path, is_local: bool):
    # Escape closing script tags in untrusted descriptions.
    payload = json.dumps(rows, ensure_ascii=False).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    template = (ROOT/"viewer"/"template.html").read_text(encoding="utf-8")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(template.replace("/*CATALOG*/[]",payload).replace("/*LOCAL*/false",str(is_local).lower()),encoding="utf-8")

def read_jsonl(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]

def write_jsonl(path, rows):
    path.write_text("".join(json.dumps(r,ensure_ascii=False)+"\n" for r in rows),encoding="utf-8")

def public_export(manifest: Path, approvals: Path, output: Path):
    """Explicit per-image licensing + garment-only review; no private titles or paths."""
    if output.exists():
        raise ValueError("Choose a new export directory to avoid stale files.")
    rows = read_jsonl(manifest)
    approvals = json.loads(approvals.read_text(encoding="utf-8"))
    if not isinstance(approvals, list):
        raise ValueError("Approvals must be a list.")
    approved = {x["id"]: x for x in approvals}
    if len(approved)!=len(approvals):
        raise ValueError("Duplicate approval IDs.")
    staged=[]
    for r in rows:
        a = approved.get(r["id"])
        if not a or a.get("review") != "approved":
            continue
        if a.get("garment_only") is not True or a.get("redistribution_confirmed") is not True:
            continue
        if a.get("license") not in LICENSES or not isinstance(a.get("evidence"),str) or not a["evidence"].strip():
            continue
        if a["license"] != "CC0-1.0" and not str(a.get("attribution","")).strip():
            continue
        f=Path(r["file"])
        if f.suffix.lower() not in IMAGE_SUFFIXES or not f.is_file() or f.is_symlink():
            raise ValueError("Approved source missing or invalid.")
        digest=hashlib.sha256(f.read_bytes()).hexdigest()
        if digest!=r["sha256"] or a.get("sha256")!=digest:
            raise ValueError("Approved image changed; re-review required.")
        tags=[t for t in r["tags"] if t in RULES]
        styles=[s for s in r["styles"] if s in STYLE]
        staged.append((f, {"id": digest[:16], "tags": tags, "styles":styles,
                           "license": a["license"], "attribution": str(a.get("attribution","")),
                           "sha256":digest}))
    if not staged:
        return 0
    # Re-encode to remove embedded metadata, never blindly copy private source bytes.
    from PIL import Image
    clean=[]
    import io
    for f, meta in staged:
        with Image.open(f) as im:
            if im.n_frames != 1:
                raise ValueError("Animated images are not supported.")
            buf=io.BytesIO()
            rgba=im.convert("RGBA")
            rgba.info.clear()
            rgba.save(buf, format="PNG")
        data=buf.getvalue()
        digest=hashlib.sha256(data).hexdigest()
        meta["sha256"]=digest
        meta["image"]="images/"+meta["id"]+".png"
        clean.append((data,meta))
    output.mkdir(parents=True,exist_ok=False)
    (output/"images").mkdir()
    for data, meta in clean:
        (output/meta["image"]).write_bytes(data)
    write_jsonl(output/"metadata.jsonl",[meta for _,meta in clean])
    return len(clean)

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest="command",required=True)
    select=sub.add_parser("select")
    select.add_argument("--db",type=Path,required=True); select.add_argument("--images",type=Path,required=True)
    select.add_argument("--limit",type=int,default=200); select.add_argument("--min-score",type=int,default=5)
    exp=sub.add_parser("export")
    exp.add_argument("--approvals",type=Path,required=True); exp.add_argument("--out",type=Path,required=True)
    args=parser.parse_args(argv)
    if args.command=="select":
        rows, stats=select_catalog(args.db,args.images,args.limit,args.min_score)
        PRIVATE.mkdir(exist_ok=True)
        write_jsonl(PRIVATE/"candidates.jsonl",rows)
        (PRIVATE/"stats.json").write_text(json.dumps(stats,ensure_ascii=False,indent=2),encoding="utf-8")
        render_view(rows,PRIVATE/"index.html",True)
        print(json.dumps(stats,ensure_ascii=False))
    else:
        n=public_export(PRIVATE/"candidates.jsonl",args.approvals,args.out)
        print(json.dumps({"exported":n}))
if __name__=="__main__":
    main()
