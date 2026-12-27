from pathlib import Path
from outfitlab import render_view,classify,write_jsonl
root=Path(__file__).resolve().parent
demo=root/"docs"/"demo";demo.mkdir(exist_ok=True)
shapes=[
("黑色抹胸修身短裙","M72 60 L168 60 L159 108 L181 218 Q120 232 59 218 L81 108 Z","#292b31"),
("酒红挂脖开衩裙","M104 37 L136 37 L146 65 L166 84 L151 118 L174 240 L124 246 L136 151 L112 245 L65 240 L89 118 L74 84 L94 65 Z","#822e40"),
("香槟细肩带吊带裙","M79 44 L85 44 L97 81 L143 81 L155 44 L161 44 L148 90 L158 120 L177 224 Q120 241 63 224 L82 120 L92 90 Z","#d3ad7f"),
("墨绿一字肩修身裙","M45 76 L83 65 Q120 93 157 65 L195 76 L182 113 L158 105 L151 128 L176 220 Q120 233 64 220 L89 128 L82 105 L58 113 Z","#36584c"),
("蓝灰不对称斜肩短裙","M80 54 L101 54 L161 92 L152 120 L177 213 L63 225 L88 120 L76 92 Z","#64768c"),
("奶白蕾丝裹身短裙","M83 58 L112 90 L157 58 L175 83 L151 124 L181 216 L60 227 L89 124 L65 83 Z","#d4c9b3"),
]
rows=[]
for i,(title,path,color) in enumerate(shapes,1):
    label,score,styles=classify(title)
    name=f"garment-{i:02d}.svg"
    svg=f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 240 280"><rect width="240" height="280" rx="12" fill="#eeece6"/><path d="{path}" fill="{color}" stroke="#34372f" stroke-width="1.5" stroke-linejoin="round"/><path d="M89 120 Q120 128 151 120" fill="none" stroke="#faf7e9" opacity=".45" stroke-width="2"/><path d="M120 95 L120 178" stroke="#faf7e9" opacity=".15" stroke-dasharray="3 4"/><text x="120" y="265" font-size="9" font-family="sans-serif" text-anchor="middle" fill="#6b6b62" letter-spacing="2">OUTFITLAB · {i:02d}</text></svg>'
    (demo/name).write_text(svg,encoding="utf-8")
    rows.append({"id":f"demo-{i:02d}","title":title,"description":"Original illustrative garment sketch","tags":label,"styles":styles,"score":score,"image":f"demo/{name}","license":"CC0-1.0"})
write_jsonl(root/"docs"/"metadata.jsonl",rows)
render_view(rows,root/"docs"/"index.html",False)
