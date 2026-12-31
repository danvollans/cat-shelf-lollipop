"""Render Lollipop: python make_lollipop.py OUT [--part i/n] [--only fly,fire] [--every N] [--full]"""
import argparse, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lollipop_rig import Lollipop
from lollipop_clips import clips
ap = argparse.ArgumentParser()
ap.add_argument("out"); ap.add_argument("--part", default="0/1"); ap.add_argument("--only"); ap.add_argument("--every", type=int, default=1); ap.add_argument("--full", action="store_true"); ap.add_argument("--threads", type=int)
a = ap.parse_args()
WIDE = 2.0
n, k = (820, 16) if a.full else (410, 12)
z = Lollipop(size=(n, n), wide=WIDE, samples=k)
i, parts = map(int, a.part.split("/"))
z.scene.render.threads_mode, z.scene.render.threads = "FIXED", a.threads or max(1, (os.cpu_count() or 4) // parts)
os.makedirs(a.out, exist_ok=True)
jobs = [(c, j, p) for c, v in clips().items() if not a.only or c in a.only.split(",") for j, p in enumerate(v) if j % a.every == 0]
if i == 0:                              # where the mouth, the nose and the crystals are, for the effects
    spots = {}
    for c, v in clips().items():
        spots[c] = []
        for p in v:
            z.pose(**p)
            spot = lambda at, o=None: [round(q, 1) for q in z.where(at, o)]
            spots[c].append(dict(mouth=spot((0, .012, .02), z.lips), nose=spot(z.face(-9, -14, .004)[0], z.neck), gems=[[*spot(at, False), round(s, 3)] for at, s in z.spots] if p["gems"] else []))
    json.dump({"size": n, "wide": WIDE, "spots": spots}, open(f"{a.out}/spots.json", "w"))
for c, j, p in jobs[i::parts]:
    f = f"{a.out}/{c}_{j:03d}.png"
    if not os.path.exists(f):
        z.pose(**p); z.render(f)
