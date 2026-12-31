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
    for n, s in enumerate(starts):
        for k in range(5):
            out.append(dict(at=s + k * 4.0 + rnd.uniform(-.6, .6), r=ppu * rnd.choice((.045, .06, .075, .10, .115)), x=ppu * (.26 + .60 * ((k * .40 + n * .27) % 1)), y=ppu * (.12 + 1.0 * ((k * .62 + n * .35) % 1)), life=rnd.randint(34, 50), spin=rnd.uniform(0, 6)))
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


FLAME = ((1.0, (255, 122, 112)), (.76, (255, 184, 112)), (.48, (255, 240, 176)))      # strawberry, peach, lemon


def drop(x, y, r, long, lean, sway, phase):
    """The outline of a flame: round in front, with a soft tail that waves behind it."""
    pts = []
    for k in range(72):
        a = math.tau * k / 72
        back = (1 + math.cos(a)) / 2                            # 1 at the tip of the tail
        u, v = -r * math.cos(a) * (long if math.cos(a) > 0 else 1), r * math.sin(a) * (1 - .80 * back ** 1.3)
        v += r * sway * back ** 1.5 * math.sin(phase - 2.2 * back)
        pts.append((x + u * math.cos(lean) - v * math.sin(lean), y + u * math.sin(lean) + v * math.cos(lean)))
    return pts


def fire(size, i, spots, starts, ppu):
    """Small soft puffs of candy flame from the mouth; each one ends as a pink smoke heart."""
    out, big = sheet(size), (size[0] * K, size[1] * K)
    masks = [Image.new("L", big, 0) for _ in FLAME]
    glow = Image.new("L", size, 0)
    smoke = Image.new("RGBA", big, (255, 150, 190, 0))
    shine = Image.new("RGBA", big, (255, 255, 255, 0))
    e, g, any_ = ImageDraw.Draw(smoke), ImageDraw.Draw(shine), False
    for n, s in enumerate(starts):
        t = i - s
        if not 0 <= t <= 36:
            continue
        x0, y0 = spots[min(len(spots) - 1, s + 1)]
        if t < 19:
            any_ = True
            u = t / 18
            grow = min(1, (t + 1.5) / 7) ** .8 * (1 - max(0, (u - .74) / .26) ** 1.6)
            r = ppu * .138 * grow * (1 + .05 * math.sin(t * 1.5))
            x = x0 + ppu * (.03 + .43 * (1 - math.exp(-3.0 * u))) + r * .4
            y = y0 - ppu * .07 * u * u
            long, up = 2.0 - .35 * u, .15 + .75 * u
            X, Y, R = (x + r * .52) * K, (y - r * .40) * K, r * .13 * K        # glossy, like the candy
            g.ellipse([X - R, Y - R * 1.3, X + R, Y + R * 1.3], fill=(255, 255, 255, 235))
            for (scale, _), m in zip(FLAME, masks):
                d = ImageDraw.Draw(m)
                q, ahead = r * scale, r * (1 - scale) * .30
                shapes = [drop(x + ahead * .6, y + ahead * .5, q, long, up, .22, t * .9)]
                if scale == 1:                                  # two little licks beside the big one
                    shapes += [drop(x + r * .22, y - r * .50, r * .56, 2.0, up + .45, .25, t * .9 + 1), drop(x - r * .36, y + r * .34, r * .56, 1.9, up - .30, .25, t * .9 + 3)]
                for pts in shapes:
                    d.polygon([(px * K, py * K) for px, py in pts], fill=255)
                for k in range(3):                              # and a few round embers
                    b = (u * 1.25 - k * .16)
                    if 0 < b < 1:
                        X, Y, R = x0 + ppu * (.10 + .56 * b), y0 + ppu * ((-.13, .11, -.20)[k] * b ** .6 - .05 * b), ppu * .024 * math.sin(math.pi * b) * scale
                        d.ellipse([(X - R) * K, (Y - R) * K, (X + R) * K, (Y + R) * K], fill=255)
            ImageDraw.Draw(glow).ellipse([x - r * 1.5, y - r * 1.3, x + r * 1.4, y + r * 1.3], fill=70)
        if t >= 15:                                             # and then a little heart of smoke rises
            u = (t - 15) / 21
            r = ppu * (.045 + .075 * min(1, u * 2.6) + .012 * math.sin(min(1, u * 2.6) * math.pi)) * K
            a = round(245 * min(1, u * 6) * min(1, (1 - u) * 2.4))
            X, Y = (x0 + ppu * (.47 + .05 * u + .02 * math.sin(u * 7))) * K, (y0 - ppu * (.07 + .38 * u)) * K
            heart(e, X, Y, r * 1.14, (236, 100, 150, a))
            heart(e, X, Y, r, (255, 170, 204, a))
            e.ellipse([X - r * .62, Y - r * .55, X - r * .28, Y - r * .25], fill=(255, 238, 244, a))
    if any_:
        warm = Image.new("RGBA", size, (255, 150, 120, 0))
        warm.putalpha(glow.filter(ImageFilter.GaussianBlur(ppu / 16)))
        out.alpha_composite(warm)
        for (_, c), m in zip(FLAME, masks):                     # blurred and cut again: all corners become round
            m = m.filter(ImageFilter.GaussianBlur(max(1, ppu * .016 * K * min(1, grow + .25)))).point(lambda v: max(0, min(255, (v - 110) * 9)))
            layer = Image.new("RGBA", size, (*c, 0))
            layer.putalpha(m.resize(size, Image.LANCZOS))
            out.alpha_composite(layer)
    out.alpha_composite(shine.convert("RGBa").resize(size, Image.LANCZOS).convert("RGBA"))
    out.alpha_composite(smoke.convert("RGBa").resize(size, Image.LANCZOS).convert("RGBA"))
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
