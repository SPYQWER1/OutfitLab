"""Convenience launcher for an OutfitLab checkout next to X."""
import argparse, webbrowser
from pathlib import Path
from outfitlab import main, ROOT

if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--x",type=Path,default=ROOT.parent/"X")
    p.add_argument("--limit",type=int,default=200)
    p.add_argument("--no-open",action="store_true")
    args=p.parse_args()
    main(["select","--db",str(args.x/"workbench.db"),"--images",str(args.x/"素材库"/"服装整理"),"--limit",str(args.limit)])
    if not args.no_open:
        webbrowser.open((ROOT/"local"/"index.html").as_uri())
