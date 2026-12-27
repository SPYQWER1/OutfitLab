import unittest,tempfile,sqlite3,json,hashlib
from pathlib import Path
from outfitlab import classify,select_catalog,public_export,render_view,write_jsonl,valid_image_path
class Tests(unittest.TestCase):
    def test_tags(self):
        tags,score,styles=classify("黑色抹胸修身短裙，蕾丝拼接")
        self.assertIn("抹胸",tags);self.assertGreaterEqual(score,8);self.assertIn("辣妹",styles)
    def test_synonyms(self):
        self.assertEqual(classify("修身")[1],classify("修身紧身")[1])
    def test_traversal(self):
        self.assertIsNone(valid_image_path(Path("."),"../secret.png"))
    def test_db_readonly_and_dedup(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);db=p/"test.db";images=p/"images";images.mkdir()
            for name in ("a.png","b.png"):(images/name).write_bytes(b"same")
            con=sqlite3.connect(db)
            con.execute("create table outfit_catalog(rep_id,rep_filename,outfit_name,items_detail,shoes,accessories)")
            con.executemany("insert into outfit_catalog values(?,?,?,?,?,?)",[(1,"a.png","抹胸短裙","修身","",""),(2,"b.png","抹胸短裙","修身","",""),(3,"../secret.png","抹胸短裙","修身","","")])
            con.commit();con.close()
            original=db.read_bytes()
            rows,stats=select_catalog(db,images)
            self.assertEqual(stats["catalog"],3);self.assertEqual(stats["matched"],2);self.assertEqual(len(rows),1);self.assertEqual(db.read_bytes(),original)
    def test_no_rights_export(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);m=p/"m.jsonl";a=p/"a.json";out=p/"out";write_jsonl(m,[{"id":"x"}]);a.write_text("[]")
            self.assertEqual(public_export(m,a,out),0);self.assertFalse(out.exists())
    def test_selection_is_not_authorization(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);m=p/"m.jsonl";a=p/"a.json";out=p/"out";write_jsonl(m,[{"id":"x"}]);a.write_text(json.dumps([{"id":"x","selection":"selected"}]))
            self.assertEqual(public_export(m,a,out),0)
    def test_export_authorized_garment_and_strip_metadata(self):
        from PIL import Image,PngImagePlugin
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);f=p/"source.png";m=p/"m.jsonl";a=p/"a.json";out=p/"out"
            info=PngImagePlugin.PngInfo();info.add_text("private","do not export")
            Image.new("RGB",(4,4),"red").save(f,pnginfo=info)
            digest=hashlib.sha256(f.read_bytes()).hexdigest()
            write_jsonl(m,[{"id":"x","file":str(f),"sha256":digest,"tags":["抹胸"],"styles":["辣妹"],"title":"private title"}])
            a.write_text(json.dumps([{"id":"x","sha256":digest,"review":"approved","garment_only":True,"redistribution_confirmed":True,"license":"CC0-1.0","evidence":"synthetic fixture"}]))
            self.assertEqual(public_export(m,a,out),1)
            meta=json.loads((out/"metadata.jsonl").read_text(encoding="utf8"))
            self.assertNotIn("file",meta);self.assertNotIn("title",meta);self.assertNotIn("evidence",meta)
            with Image.open(out/meta["image"]) as im:self.assertNotIn("private",im.info)
    def test_render_escaped(self):
        with tempfile.TemporaryDirectory() as d:
            target=Path(d)/"test.html";render_view([{"title":"</script><script>alert(1)</script>"}],target,True);self.assertNotIn("</script><script>alert(1)",target.read_text(encoding="utf-8"))
if __name__=="__main__":unittest.main()
