"""Paint the bubbles, the fire, the sparkles and a soft shadow, crop, and write the module: python pack_lollipop.py RENDER_DIR MODULE_DIR"""
import json, math, sys, os
from multiprocessing import Pool
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fx
src, dst = Path(sys.argv[1]), Path(sys.argv[2])
about = json.loads((src / "spots.json").read_text())
n = about["size"]
ppu, k = n / about["wide"], n / 410
W, H, OX, OY = (round(v * k) for v in (640, 720, 60, 310))
FLOOR = OY + n / 2 + .62 * .99756 * ppu
AX = OX + n / 2
BLOWS, PUFFS = (18, 54, 90), (13, 38, 63)
COLORS = [(255, 80, 140), (70, 140, 255), (255, 190, 40), (60, 210, 110), (160, 90, 255), (50, 210, 230)]


def paint(name, i, spots, im):
    """All that belongs in front of and behind this picture."""
    front, behind, size = [], [], (W, H)
    at = lambda q: (q[0] + OX, q[1] + OY)
    now = spots[i]
    if name == "bubbles":
        front.append(fx.bubbles(size, i, [at(s["mouth"]) for s in spots], BLOWS, ppu, len(spots) - 1))
    if name == "fire":
        front.append(fx.fire(size, i, [at(s["mouth"]) for s in spots], PUFFS, ppu))
    if name == "crystals":
        glints = []
        for g, (x, y, s) in enumerate(now["gems"]):
            x, y = at((x, y))
            grow = s - spots[max(0, i - 1)]["gems"][g][2] if spots[max(0, i - 1)]["gems"] else s
            if grow and s < 1:                                  # a ring of sparkles while it comes or goes
                glints += [(x + ppu * .12 * math.cos(a) * (.5 + s), y + ppu * .12 * math.sin(a) * (.5 + s), ppu * .035 * math.sin(math.pi * s), COLORS[g]) for a in (math.tau * q / 5 + g for q in range(5))]
            glints.append((x + ppu * .025, y - ppu * .045, ppu * .055 * s * max(0, math.sin(i * .26 + g * 1.9)) ** 6, COLORS[g]))
        front.append(fx.stars(size, glints))
    if name == "sleep":                                         # a small bubble at the nose grows and shrinks with its breath
        t = i / len(spots)
        r = ppu * (.018 + .052 * (.5 - .5 * math.cos(math.tau * t)) ** .8)
        x, y = at(spots[i]["nose"])
        layer = fx.sheet(size)
        fx.put(layer, fx.bubble(r, 1.0 + .8 * math.sin(math.tau * t)), x - r * .55, y + r * .62)
        front.append(layer)
    return behind, front


def compose(name, i, spots):
    im = Image.new("RGBA", (W, H))
    im.paste(Image.open(src / f"{name}_{i:03d}.png").convert("RGBA"), (OX, OY))
    behind, front = paint(name, i, spots, im)
    shade = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    shade.putalpha(im.split()[3].filter(ImageFilter.GaussianBlur(4.5 * k)).point(lambda v: int(v * .30)))
    out = Image.new("RGBA", (W, H))
    out.paste(shade.crop((0, 0, W, round(FLOOR - 6 * k))), (0, round(6 * k)))
    for layer in (*behind, im, *front):
        out.alpha_composite(layer)
    return out


def clip(job):
    name, spots = job
    done = []
    for i in range(len(spots)):
        px = np.asarray(compose(name, i, spots)).astype(np.float32)
        px = np.dstack([px[..., :3] * px[..., 3:] / 255, px[..., 3]]).round().astype(np.uint8)
        px[px[..., 3] < 3] = 0
        ys, xs = np.nonzero(px[..., 3])
        x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
        file = f"{name}_{i:03d}.webp"
        Image.fromarray(px[y0:y1, x0:x1]).save(dst / file, "WEBP", lossless=True, exact=True, method=2)
        done.append({"file": file, "x": round(float(AX - x0), 2), "y": round(float(FLOOR - y0), 2)})
    return name, done


if __name__ == "__main__":
    dst.mkdir(parents=True, exist_ok=True)
    for f in dst.glob("*.webp"):
        f.unlink()
    with Pool(4) as pool:
        clips = dict(pool.map(clip, about["spots"].items(), chunksize=1))
    (dst / "clips.json").write_text(json.dumps({"fps": 24, "units_per_px": 1 / ppu, "body": 1.12, "clips": clips}))
    print({c: len(v) for c, v in clips.items()}, f"{sum(f.stat().st_size for f in dst.iterdir()) / 1e6:.1f} MB")
