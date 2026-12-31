"""Lollipop's bubbles, fire, sparkles and other things that are painted over the rendered pictures."""
import math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
K = 3


def sheet(size):
    return Image.new("RGBA", size, (0, 0, 0, 0))


def put(img, sprite, x, y):
    img.alpha_composite(sprite, (max(0, round(x - sprite.width / 2)), max(0, round(y - sprite.height / 2)))) if x > sprite.width / 2 and y > sprite.height / 2 else None


def bubble(r, spin=0.0, alpha=1.0, tall=1.0):
    """One soap bubble: a clear middle, a rim in rainbow colours, and two shines."""
    n = int(r * 1.3 * max(1, tall)) + 3
    y, x = np.mgrid[-n:n + 1, -n:n + 1].astype(float)
    y /= tall
    d, a = np.hypot(x, y) / r, np.arctan2(y, x)
    phase = a * 1.0 + spin + d * 2.2
    color = np.stack([.62 + .38 * np.cos(phase + s) for s in (0, 2.1, 4.2)], -1) * [1, .92, 1]
    inside = np.clip((1 - d) * r / 1.2, 0, 1)
    rim = np.exp(-((d - .92) / .085) ** 2) * .95 + np.clip(d, 0, 1) ** 4 * .38 + .13
    shine = np.exp(-(((x / r + .40) * .8 + (y / r + .44) * .6) / .20) ** 2 - ((-(x / r + .40) * .6 + (y / r + .44) * .8) / .11) ** 2) + .7 * np.exp(-((x / r - .42) ** 2 + (y / r - .46) ** 2) / .012)
    shine = np.clip(shine * 1.3, 0, 1)
    op = np.clip(rim + shine, 0, 1) * inside * alpha
    rgb = color * (1 - shine[..., None]) + shine[..., None]
    return Image.fromarray((np.dstack([np.clip(rgb, 0, 1), op]) * 255).round().astype(np.uint8), "RGBA")


def pop(size, x, y, r, t):
    """The moment a bubble bursts: small drops fly out."""
    img = Image.new("RGBA", (size[0] * K, size[1] * K), (255, 255, 255, 0))
    d = ImageDraw.Draw(img)
    for k in range(9):
        a = math.tau * k / 9 + .3
        c = [(255, 140, 200), (120, 220, 255), (190, 160, 255)][k % 3]
        q0, q1, w = r * (.80 + .45 * t), r * (1.05 + .55 * t), r * .11 * (1.1 - t)
        for q in np.linspace(q0, q1, 5):
            X, Y, W = (x + q * math.cos(a)) * K, (y + q * math.sin(a)) * K, w * K
            d.ellipse([X - W, Y - W, X + W, Y + W], fill=(*c, round(255 * (1 - t * .7))))
    return img.resize(size, Image.LANCZOS)


# When each bubble leaves the mouth, how large it gets, where it drifts, and how long it lives.
def blown(starts, ppu):
    rnd, out = random.Random(8), []
    for s in starts:
        for k in range(5):
            out.append(dict(at=s + k * 3.6 + rnd.uniform(-.6, .6), r=ppu * rnd.choice((.045, .06, .075, .10, .115)), x=ppu * rnd.uniform(.32, .80), y=ppu * rnd.uniform(.35, .85), life=rnd.randint(34, 50), spin=rnd.uniform(0, 6)))
    return out


def bubbles(size, i, spots, starts, ppu, last):
    img = sheet(size)
    for b in blown(starts, ppu):
        t = i - b["at"]
        life = min(b["life"], last - 4 - b["at"])
        if t < 0 or t > life + 4:
            continue
        x0, y0 = spots[min(len(spots) - 1, int(b["at"]) + 2)]
        q = min(t, life) / 24
        out = 1 - math.exp(-2.3 * q)
        r = b["r"] * (.30 + .70 * min(1, t / 7) ** .7)
        x = x0 + r * .8 + b["x"] * out + ppu * .022 * math.sin(q * 4 + b["spin"]) * out
        y = y0 - b["y"] * (.55 * q) ** 1.35 + ppu * .035 * out
        if t <= life:
            wob = 1 + .06 * math.sin(t * .8 + b["spin"]) * math.exp(-t / 16)
            put(img, bubble(r, b["spin"] + t * .06, 1, wob), x, y)
        else:
            img.alpha_composite(pop(size, x, y, r, (t - life) / 4))
    return img


def heart(d, x, y, r, fill):
    pts = [(x + r * 16 * math.sin(t) ** 3 / 16, y - r * (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)) / 16) for t in (math.tau * k / 60 for k in range(60))]
    d.polygon(pts, fill=fill)


FLAME = ((1.0, (238, 52, 40)), (.76, (255, 128, 22)), (.50, (255, 206, 52)), (.24, (255, 250, 205)))


def fire(size, i, spots, starts, ppu):
    """Small round puffs of flame from the mouth; each one ends as a pink smoke heart."""
    img = Image.new("RGBA", (size[0] * K, size[1] * K), (250, 90, 40, 0))
    d = ImageDraw.Draw(img)
    glow = Image.new("L", size, 0)
    g = ImageDraw.Draw(glow)
    smoke = Image.new("RGBA", (size[0] * K, size[1] * K), (255, 150, 190, 0))
    e = ImageDraw.Draw(smoke)
    for n, s in enumerate(starts):
        t = i - s
        if not 0 <= t <= 34:
            continue
        x0, y0 = spots[min(len(spots) - 1, s + 1)]
        rnd, dots = random.Random(n + 3), []
        for k in range(44):
            born, speed, side = k * .12, rnd.uniform(.75, 1.05), rnd.uniform(-1, 1)
            q = t - born
            life = 9 + 4 * rnd.random()
            if not 0 <= q <= life:
                continue
            u = q / life
            way = ppu * .56 * speed * (1 - math.exp(-2.6 * u))
            r = ppu * (.020 + .085 * math.sin(math.pi * min(1, u * .80 + .10)) ** .9) * (1 - max(0, u - .72) / .28) * (1 - .35 * abs(side))
            dots.append((x0 + ppu * .015 + way, y0 + side * way * .20 - ppu * .10 * u * u, r))
        for scale, c in FLAME:
            for x, y, r in dots:
                q = r * scale
                X, Y = x + (1 - scale) * -r * .35, y + (1 - scale) * r * .25
                d.ellipse([(X - q) * K, (Y - q) * K, (X + q) * K, (Y + q) * K], fill=(*c, 255))
        for x, y, r in dots:
            g.ellipse([x - r * 1.5, y - r * 1.5, x + r * 1.5, y + r * 1.5], fill=150)
        if t >= 11:                                             # and then a little heart of smoke rises
            u = (t - 11) / 23
            r = ppu * (.045 + .075 * min(1, u * 2.4)) * K
            a = round(235 * min(1, u * 6) * min(1, (1 - u) * 2.2))
            X, Y = (x0 + ppu * (.50 + .05 * u + .02 * math.sin(u * 7))) * K, (y0 - ppu * (.06 + .42 * u)) * K
            heart(e, X, Y, r * 1.14, (214, 70, 128, a))
            heart(e, X, Y, r, (255, 158, 196, a))
            e.ellipse([X - r * .62, Y - r * .55, X - r * .28, Y - r * .25], fill=(255, 232, 240, a))
    out = Image.new("RGBA", size, (255, 120, 40, 0))
    out.putalpha(glow.filter(ImageFilter.GaussianBlur(ppu / 20)).point(lambda v: int(v * .7)))
    for layer in (img, smoke):
        out.alpha_composite(layer.convert("RGBa").resize(size, Image.LANCZOS).convert("RGBA"))
    return out


def stars(size, spots):
    """Four-pointed sparkles: (x, y, radius, colour)."""
    img = Image.new("RGBA", (size[0] * K, size[1] * K), (255, 255, 255, 0))
    d = ImageDraw.Draw(img)
    for x, y, r, c in spots:
        if r > .5:
            for q, f in ((1.0, (*c, 255)), (.62, (255, 255, 255, 255))):
                d.polygon([((x + r * q * (1 if k % 2 == 0 else .26) * math.cos(math.pi * k / 4)) * K, (y + r * q * (1 if k % 2 == 0 else .26) * math.sin(math.pi * k / 4)) * K) for k in range(8)], fill=f)
    return img.convert("RGBa").resize(size, Image.LANCZOS).convert("RGBA")
