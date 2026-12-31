"""Lollipop's moves: a list of poses for each clip, 24 a second. Every move starts and ends in the idle pose."""
import math
from lollipop_rig import REST
S, C, TAU = math.sin, math.cos, math.tau

UP = .33                 # Lollipop hovers this high above the shelf
BASE = {**REST, "lift": UP, "wing": 14}
FLY = dict(yaw=54, pitch=38, lift=.36, head=(-31, 0, 0), left=(.17, -.27, .24), right=(-.17, -.27, .24), footl=(.12, .02, -.02, 50, 0, 8), footr=(-.12, .02, -.02, 50, 0, -8), tail=(.22, .10, -.02), arch=.02, sweep=42, mouth="open")
FLOOR = dict(lift=.075, footl=(.15, -.25, .0, -30, 0, 18), footr=(-.15, -.25, .0, -30, 0, -18), left=(.10, -.25, .14), right=(-.10, -.25, .14), tail=(-.04, -.10, -.10), wing=0, fold=.75, sweep=30, squash=.97)
CURL = dict(yaw=0, curl=1, lift=.045, fold=1, sweep=-34, wing=0, ears=-28, head=(-6, 11, 16), left=(.40, -.30, .01, 0, 0, 35), right=(.05, -.30, .01, 0, 0, 0), footl=(-.20, .16, .03), footr=(-.33, -.13, .01, 0, 0, 25), tail=(0, 0, 0), squash=1, arch=0)


def ease(t):
    t = max(0, min(1, t))
    return t * t * (3 - 2 * t)


def full(p):
    out = {**BASE, **p}
    for k, s in (("footl", 12), ("footr", -12), ("left", 12), ("right", -12)):
        if len(out[k]) == 3:
            out[k] = (*out[k], 0, 0, s)
    return out


def blend(a, b, t, soft=True):
    a, b, out = full(a), full(b), {}
    k_ = ease(t) if soft else t
    for k in a:
        if isinstance(a[k], str):
            out[k] = a[k] if t < .5 else b[k]
        elif isinstance(a[k], tuple):
            out[k] = tuple(x + (y - x) * k_ for x, y in zip(a[k], b[k]))
        else:
            out[k] = a[k] + (b[k] - a[k]) * k_
    return out


def plus(p, **d):
    p = full(p)
    for k, v in d.items():
        p[k] = tuple(x + y for x, y in zip(p[k], (*v, 0, 0, 0))) if isinstance(v, tuple) else v if isinstance(v, str) else p[k] + v
    return p


def air(p, i, lively=1.0):
    """Hovering, laid over any pose: the wings beat twice a second, the body follows them, legs and tail come later."""
    a, f = TAU * i / 48, TAU * i / 12
    return plus(p, wing=24 * S(f) * lively, sweep=7 * C(f), bob=.030 * S(a) - .007 * C(f), roll=1.4 * S(a + .9), head=(1.6 * S(a - .7), 0, 1.5 * S(a)), ears=5 * S(a - 1) + 2 * S(f),
                left=(0, 0, .012 * S(a - .8)), right=(0, 0, .012 * S(a - 1.1)), footl=(0, .014 * S(a - 1), .008 * S(a - 1.2), 7 * S(a - 1)), footr=(0, .014 * S(a - 1.7), .008 * S(a - 2), 7 * S(a - 1.7)),
                tail=(.045 * S(a - 1.2), 0, .035 * S(a - 1.8)))


def path(*keys):
    """Poses along keys (pose, pictures to get there), each eased."""
    out = []
    for (a, _), (b, n) in zip(keys, keys[1:]):
        out += [blend(a, b, (i + 1) / n) for i in range(n)]
    return out


def flown(poses):
    """The same poses in the air; it begins and ends in step with idle."""
    n = len(poses)
    beat = round(n / 48) * 48 or 48
    return [air(p, i * beat / n if n > 40 else i * 48 / n) for i, p in enumerate(poses)]


def clips():
    out = {}
    idle = [air({}, i) for i in range(48)]
    for i in (29, 30, 31, 32):
        idle[i]["eyes"] = "closed"
    out["idle"] = idle
    rest = {}

    # Turning ends as the mirror image of idle, because from there on the pictures are shown mirrored.
    a = idle[0]
    flip = lambda q: (-q[0], *q[1:4], -q[4], -q[5])
    other = {**a, "yaw": -a["yaw"], "roll": -a["roll"], "other": 1, "head": (a["head"][0], -a["head"][1], -a["head"][2]), "tail": (-a["tail"][0], *a["tail"][1:]),
             "left": flip(a["right"]), "right": flip(a["left"]), "footl": flip(a["footr"]), "footr": flip(a["footl"])}
    out["turn"] = [plus(blend(a, other, i / 13), wing=18 * S(TAU * i / 13), lift=.02 * S(math.pi * i / 13)) for i in range(14)]

    # Flying: a small wind-up, then away, belly down.
    def cruise(i):
        a, f = TAU * i / 24, TAU * i / 8
        return plus(FLY, wing=8 + 32 * S(f), sweep=8 * C(f), bob=.022 * S(a) - .010 * C(f), roll=3 * S(a + 1), head=(2 * S(a - 1), 0, 0), ears=-8 + 5 * S(f), footl=(0, .015 * S(a), 0, 8 * S(a)), footr=(0, .015 * S(a + 2), 0, 8 * S(a + 2)), tail=(.05 * S(a), 0, .05 * S(a - 1)))
    back = dict(pitch=-9, lift=UP - .05, yaw=36, wing=36, head=(6, 0, 0))
    out["takeoff"] = [blend(idle[0], back, i / 7) for i in range(8)] + [blend(back, cruise(i + 8), (i + 1) / 16) for i in range(16)]
    out["fly"] = [cruise(i) for i in range(24)]
    brake = dict(pitch=-14, lift=UP + .03, yaw=38, wing=40, head=(8, 0, 0), footl=(.13, -.19, .03, 5, 0, 12), footr=(-.13, -.19, .03, 5, 0, -12))
    out["touchdown"] = [blend(cruise(i), brake, i / 11) for i in range(12)] + [blend(brake, idle[0], (i + 1) / 13) for i in range(12)]

    # Bubbles: a deep breath, a long soft blow, three times.
    breath = dict(yaw=40, pitch=-6, head=(-10, 0, 0), squash=1.035, eyes="open", left=(.20, -.20, .34), right=(-.20, -.20, .34))
    blow = dict(yaw=44, pitch=4, head=(3, 0, 0), squash=.985, mouth="blow", eyes="open", left=(.13, -.27, .36), right=(-.13, -.27, .36))
    glad = dict(yaw=30, head=(-8, 6, 0), eyes="happy", mouth="open", left=(.23, -.20, .40), right=(-.23, -.20, .40))
    keys = [(rest, 0), (breath, 11), (blow, 7), (plus(blow, head=(2, 0, 0)), 20), (breath, 9), (blow, 7), (plus(blow, head=(2, 0, 0)), 20), (breath, 9), (blow, 7), (plus(blow, head=(2, 0, 0)), 18), (glad, 10), (plus(glad, head=(0, -12, 0)), 14), (rest, 12)]
    out["bubbles"] = flown(path(*keys))

    # Fire: a quick breath, a small puff that pushes Lollipop back.
    load = dict(yaw=42, pitch=-9, head=(-13, 0, 0), squash=1.04, eyes="closed", left=(.22, -.16, .30), right=(-.22, -.16, .30), footl=(.125, -.10, .02), footr=(-.125, -.10, .02))
    puff = dict(yaw=48, pitch=9, head=(7, 0, 0), squash=.96, mouth="open", left=(.21, -.10, .25), right=(-.21, -.10, .25), x=-.035, footl=(.13, -.02, .0, 40, 0, 10), footr=(-.13, -.02, .0, 40, 0, -10))
    hold = plus(puff, x=.02, pitch=-4)
    proud = dict(yaw=26, head=(-6, 0, 0), eyes="happy", mouth="smile", left=(.15, -.20, .20), right=(-.15, -.20, .20), squash=1.02)
    keys = [(rest, 0), (load, 11), (puff, 4), (hold, 12), (load, 9), (puff, 4), (hold, 12), (load, 9), (puff, 4), (hold, 16), (proud, 9), (plus(proud, head=(3, -5, 0)), 14), (rest, 12)]
    out["fire"] = flown(path(*keys))

    # Backflip: down, up, around once, and a happy finish.
    low = dict(yaw=58, lift=UP - .10, squash=.93, pitch=8, head=(8, 0, 0), left=(.20, -.14, .20), right=(-.20, -.14, .20), wing=40, footl=(.13, -.10, .07), footr=(-.13, -.10, .07))
    tuck = dict(yaw=66, lift=UP + .12, head=(10, 0, 0), left=(.14, -.25, .24), right=(-.14, -.25, .24), footl=(.12, -.22, .08, -20, 0, 10), footr=(-.12, -.22, .08, -20, 0, -10), wing=-10, fold=.25, tail=(.20, -.05, .10), mouth="open", eyes="happy")
    flip = [air(blend(rest, low, i / 10), i * .6) for i in range(11)]
    for i in range(26):
        t = (i + 1) / 26
        p = blend(low, tuck, t * 3) if t < 1 / 3 else blend(tuck, brake_ := {**glad, "yaw": 58, "lift": UP + .03}, (t - .70) / .30) if t > .70 else full(tuck)
        spin = 1 - (1 - t) ** 1.7 if t > .5 else None
        k = t ** 1.5 * (1 - t) + (1 - (1 - t) ** 1.6) * t
        p["pitch"] = blend(low, tuck, t * 3)["pitch"] * (1 - t) - 360 * k
        p["lift"] = UP - .10 * (1 - ease(t * 2)) + .16 * S(math.pi * min(1, t * 1.02)) + .03 * ease(t)
        flip.append(p)
    end = {**glad, "yaw": 58, "lift": UP + .03}
    for p in path((end, 0), (plus(end, lift=-.06, squash=-.03), 6), (glad, 9), (plus(glad, head=(0, -10, 0)), 9), (rest, 11)):
        flip.append(p)
    n = len(flip)
    for i in range(37, n):
        flip[i] = air(flip[i], 48 * (i - 37 + 1) / (n - 37), min(1, (i - 36) / 8))
    out["backflip"] = flip

    # Crystals: arms up, they appear one by one, circle around, and go out again.
    call = dict(yaw=20, pitch=-3, head=(-10, 0, 0), left=(.27, -.17, .47, -40, 0, 12), right=(-.27, -.17, .47, -40, 0, -12), mouth="open")
    gaze = dict(yaw=14, head=(-7, 0, 22), left=(.25, -.21, .40, -30, 0, 12), right=(-.25, -.21, .40, -30, 0, -12), mouth="smile")
    gaze2 = {**gaze, "head": (-4, 0, -26), "mouth": "open"}
    joy = {**gaze, "head": (-9, 6, 0), "eyes": "happy", "mouth": "open"}
    keys = [(rest, 0), (dict(yaw=24, head=(9, 0, 0), left=(.09, -.27, .30), right=(-.09, -.27, .30), eyes="closed"), 11), (call, 9), (gaze, 24), (plus(gaze, head=(0, 0, 4)), 14), (gaze2, 18), (plus(gaze2, head=(0, 0, -3)), 12), (joy, 12), (plus(joy, head=(0, -12, 0)), 22), (rest, 22)]
    gems = path(*keys)
    n = len(gems)
    for i, p in enumerate(gems):
        p["gems"] = max(0, min((i - 13) / 26, (n - 6 - i) / 24, 1))
        p["gemturn"] = 40 + 2.6 * i
        p["gemwide"] = .55 + .45 * ease((i - 12) / 30)
    out["crystals"] = flown(gems)

    # Sleep like a cat: down to the shelf, a yawn, once around on the spot, and curl up.
    sit = {**FLOOR, "yaw": 24}
    yawn = {**sit, "head": (-16, 0, 0), "eyes": "closed", "mouth": "open", "squash": 1.03, "ears": -14}
    land = [blend(p, air(p, i * 2 + 2), 1 - (i + 1) / 18) for i, p in enumerate(path((rest, 0), (dict(lift=.12, footl=(.13, -.20, -.02), footr=(-.13, -.20, -.02), wing=30), 11), (sit, 7)))]
    down = [idle[0]] + land + path((sit, 0), (yawn, 9), (plus(yawn, head=(-2, 3, 0)), 7), ({**sit, "eyes": "closed"}, 8))
    crawl = {**sit, "lift": .06, "footl": (.14, -.16, -.01), "footr": (-.14, -.16, -.01), "head": (12, 0, 0), "left": (.11, -.24, .06), "right": (-.11, -.24, .06)}
    n = 34
    for i in range(n):
        t = (i + 1) / n
        p = blend(sit, crawl, min(1, t * 4))
        step = S(TAU * t * 3)
        p.update(yaw=24 + 336 * (t * .35 + ease(t) * .65), lift=.055 + .022 * abs(step), roll=3 * step, eyes="open" if .25 < t < .7 else "closed")
        down.append(p)
    low = {**crawl, "yaw": 0, "eyes": "closed"}
    curl = {**CURL, "eyes": "closed"}

    def snore(i):
        a = TAU * i / 72
        return plus(curl, squash=.022 * S(a), head=(1.2 * S(a - .5), 0, 0), neck=(0, 0, .006 * S(a - .4)), ears=2.5 * S(a - 1))
    down[-1]["yaw"] = 0
    down += path((low, 0), (snore(0), 26))
    for p in down[-26:]:
        p["eyes"] = "closed"
    out["lie_down"], out["sleep"] = down, [snore(i) for i in range(72)]
    for i, k in ((40, 14), (43, 12), (46, 6)):                           # one ear flicks in its sleep
        out["sleep"][i]["ears"] += k
    # Awake: up, a long stretch, and off the shelf again.
    stretch = {**sit, "yaw": 12, "head": (-20, 0, 0), "eyes": "closed", "mouth": "open", "squash": 1.05, "left": (.25, -.16, .46), "right": (-.25, -.16, .46), "fold": 0, "wing": 34, "sweep": 10}
    up = path((snore(0), 0), (snore(0), 4), ({**sit, "yaw": 6, "eyes": "closed"}, 20), (stretch, 11), (plus(stretch, head=(-2, 3, 0), wing=6), 9), ({**sit, "yaw": 20, "fold": .3}, 8), ({**sit, "lift": .058, "squash": .93, "fold": 0, "wing": 45}, 6))
    for p in up[:24]:
        p["eyes"] = "closed"
    top = path((up[-1], 0), (rest, 18))
    out["wake"] = up + [blend(p, air(p, 48 * (i + 1) / 18), (i + 1) / 18) for i, p in enumerate(top)]
    return {k: [full(p) for p in v] for k, v in out.items()}


if __name__ == "__main__":
    print({k: len(v) for k, v in clips().items()}, sum(len(v) for v in clips().values()))
