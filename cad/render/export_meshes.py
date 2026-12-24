"""把 CAD 零件（完整與剖半）轉成網頁渲染用的 JSON。執行：python export_meshes.py"""
import json, sys
from pathlib import Path
HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent))
import patch

def mesh(s):
    v, t = s.val().tessellate(.03, .12) if len(s.vals()) == 1 else patch.cq.Compound.makeCompound(s.vals()).tessellate(.03, .12)
    return {"v": [round(c, 4) for p in v for c in p.toTuple()], "t": [i for f in t for i in f]}

ps = patch.parts()
data = {"P": patch.P, "z": patch.z_levels(), "full": {n: mesh(s) for n, s in ps.items()}, "cut": {n: mesh(s) for n, s in patch.cutaway(ps).items() if s.vals()}}
(HERE / "meshes.json").write_text(json.dumps(data))
print({k: len(v["t"]) // 3 for k, v in data["full"].items()})
