"""Lollipop: a small candy dragon, built from simple shapes. No model file needed, only bpy.

Lollipop faces -Y; the root is turned to look to the right of the picture. Heights are in units: about 1 tall.
The body and tail are one skin around a spine, so the dragon can hover upright and also curl up like a cat ("curl").
"""
import math
import bpy
from mathutils import Matrix, Vector

BERRY, ROSE, CREAM = (.93, .115, .20), (.70, .035, .15), (1.0, .80, .56)
MINT, TEAL, BLUSH = (.13, .78, .62), (.02, .36, .36), (1.0, .17, .20)
SUGAR = [(1, .72, .05), (.13, .78, .62), (.98, .95, .9), (.35, .25, .95), (.10, .55, 1.0)]
GEMS = [(1.0, .06, .30), (.03, .38, 1.0), (1.0, .58, .02), (.04, .75, .28), (.42, .10, 1.0), (.02, .78, .85)]

# The spine from neck to the tip of the tail: x, y, z, half width, half depth, and which way the belly looks.
UPRIGHT = [(0, .00, .50, .085, .085, 0, -1, 0), (0, .005, .40, .135, .125, 0, -1, 0), (0, -.01, .27, .180, .170, 0, -1, -.1), (0, .02, .145, .172, .165, 0, -1, -.5), (-.02, .125, .085, .115, .110, 0, -.5, -1),
           (-.08, .24, .065, .072, .070, 0, -.1, -1), (-.17, .33, .075, .052, .050, 0, 0, -1), (-.28, .36, .115, .039, .038, 0, 0, -1), (-.38, .34, .185, .030, .030, 0, 0, -1), (-.44, .30, .27, .024, .024, -.5, 0, -1)]
CURLED = [(.12, .02, .19, .100, .10, -.2, -.3, -1), (.07, .15, .20, .145, .14, -.1, -.4, -1), (-.12, .20, .215, .185, .18, 0, -.4, -1), (-.32, .12, .19, .180, .175, .4, -.2, -1), (-.43, -.03, .135, .125, .12, .4, 0, -1),
          (-.42, -.18, .085, .078, .075, .3, .2, -1), (-.34, -.29, .062, .056, .054, 0, .3, -1), (-.25, -.36, .052, .042, .042, 0, .3, -1), (-.17, -.40, .055, .032, .032, 0, .3, -1), (-.10, -.42, .08, .025, .025, 0, .3, -1)]

REST = dict(yaw=28, pitch=0, roll=0, twist=0, x=0, lift=0, bob=0, squash=1.0, curl=0, arch=0, other=0, tail=(0, 0, 0), head=(0, 0, 0), neck=(0, 0, 0), eyes="open", mouth="smile",
            left=(.20, -.23, .30), right=(-.20, -.23, .30), footl=(.125, -.13, .01, 20, 0, 12), footr=(-.125, -.13, .01, 20, 0, -12),
            wing=10, sweep=20, fold=0, ears=0, gems=0, gemturn=0, gemwide=1.0)


def mat(name, color, rough=.5, glow=0, coat=0, attr=False, sheen=.2):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n = m.node_tree.nodes
    b = n["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Coat Weight"].default_value = coat
    b.inputs["Sheen Weight"].default_value = 0 if coat else sheen
    if glow:
        b.inputs["Emission Color"].default_value = (*color, 1)
        b.inputs["Emission Strength"].default_value = glow
    if attr:
        a = n.new("ShaderNodeVertexColor")
        a.layer_name = "Col"
        m.node_tree.links.new(a.outputs[0], b.inputs["Base Color"])
    return m


def soft(t):
    t = max(0, min(1, t))
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    t = soft(t)
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def unit(az, el):
    a, e = math.radians(az), math.radians(el)
    return Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))


SNOUT = unit(0, -21)


def skull(p):
    """From a direction to the spot on the head: a round baby head with a short soft snout and full cheeks."""
    q = Vector((p.x * .305, p.y * .262, p.z * .262))
    k = math.exp(-((p.x / .50) ** 2 + ((p - SNOUT).z / .30) ** 2)) * soft(-p.y * 1.4)
    q += Vector((0, -.082, -.012)) * k
    q.x *= 1 + .10 * math.exp(-((p.z + .38) / .34) ** 2)
    return q + Vector((0, -.02, .215))


class Lollipop:
    RINGS, AROUND = 120, 56

    def __init__(self, size=(700, 700), wide=1.75, samples=24):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.scene = bpy.context.scene
        self.root = self.empty("root")
        self.neck = self.empty("neck", self.root)
        self.m = dict(skin=mat("skin", BERRY, .48, attr=True), paw=mat("paw", BERRY, .48), mint=mat("mint", MINT, .4), teal=mat("teal", TEAL, .45), web=mat("web", MINT, .5, attr=True),
                      night=mat("night", (.018, .010, .045), .1, coat=1), white=mat("white", (1, 1, 1), .3, .6), iris=mat("iris", (.24, .07, .62), .12, .22, coat=1), glint=mat("glint", (.62, .30, 1), .2, .35, coat=1),
                      line=mat("line", (.16, .008, .035), .6), tongue=mat("tongue", (1, .28, .34), .5), claw=mat("claw", CREAM, .3, coat=.5), candy=mat("candy", (1, 1, 1), .14, attr=True, coat=1), horn=mat("horn", CREAM, .28, attr=True, coat=.6))
        self.build()
        self.light(size, wide, samples)

    # -- parts --
    def add(self, name, data, parent, material, at=(0, 0, 0), scale=(1, 1, 1), rot=(0, 0, 0)):
        o = bpy.data.objects.new(name, data)
        self.scene.collection.objects.link(o)
        o.parent, o.location, o.scale, o.rotation_euler = parent, at, scale, rot
        if material:
            data.materials.append(material)
        return o

    def empty(self, name, parent=None, at=(0, 0, 0)):
        o = bpy.data.objects.new(name, None)
        self.scene.collection.objects.link(o)
        o.parent, o.location, o.rotation_mode = parent, at, "XYZ"
        return o

    def mesh(self, name, verts, faces, parent, material, colors=None, **k):
        me = bpy.data.meshes.new(name)
        me.from_pydata(verts, [], faces)
        me.shade_smooth()
        if colors:
            c = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
            for i, q in enumerate(colors):
                c.data[i].color = (*q, 1)
        return self.add(name, me, parent, material, **k)

    def ball(self, name, parent, material, at=(0, 0, 0), scale=1, rot=(0, 0, 0), shape=None, paint=None, u=64, v=40):
        scale = (scale,) * 3 if isinstance(scale, (int, float)) else scale
        way = [Vector((math.sin(b) * math.cos(a), math.sin(b) * math.sin(a), math.cos(b))) for b in (math.pi * j / v for j in range(v + 1)) for a in (math.tau * i / u for i in range(u))]
        faces = [(j * u + i, (j + 1) * u + i, (j + 1) * u + (i + 1) % u, j * u + (i + 1) % u) for j in range(v) for i in range(u)]
        return self.mesh(name, [shape(p) if shape else p for p in way], faces, parent, material, [paint(p) for p in way] if paint else None, at=at, scale=scale, rot=rot)

    def tube(self, name, parent, material, radius):
        cu = bpy.data.curves.new(name, "CURVE")
        cu.dimensions, cu.bevel_depth, cu.bevel_resolution, cu.use_fill_caps, cu.resolution_u = "3D", radius, 8, True, 24
        return self.add(name, cu, parent, material)

    @staticmethod
    def bend(o, points, radii=None):
        cu = o.data
        cu.splines.clear()
        s = cu.splines.new("BEZIER")
        s.bezier_points.add(len(points) - 1)
        for i, (b, p) in enumerate(zip(s.bezier_points, points)):
            b.co, b.handle_left_type, b.handle_right_type = p, "AUTO", "AUTO"
            b.radius = radii[i] if radii else 1

    def face(self, az, el, out=0.0):
        """A spot on the head, and the turn that makes a flat thing lie on it."""
        p, e = skull(unit(az, el)), 2
        n = (skull(unit(az + e, el)) - skull(unit(az - e, el))).cross(skull(unit(az, el + e)) - skull(unit(az, el - e))).normalized()
        return p + n * out, n.to_track_quat("Z", "Y").to_euler(), n

    # -- a web between fingers, for wings and ears --
    ROWS, COLS = 12, 12

    def web(self, name, fingers, arm, dip, parent, colors, bone, s):
        n = (len(fingers) - 1) * self.COLS + 1
        faces = [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(self.ROWS) for i in range(n - 1)]
        paint = [mix(*colors, j / self.ROWS * 1.1) for j in range(self.ROWS + 1) for _ in range(n)]
        o = self.mesh(name, [(0, 0, 0)] * (n * (self.ROWS + 1)), faces, parent, self.m["web"], paint)
        mod = o.modifiers.new("thick", "SOLIDIFY")
        mod.thickness, mod.offset = .010, 0
        o["dip"], o["s"] = dip, s
        bones = [self.tube(name + "bone", parent, self.m[bone], .013 if arm else .009) for _ in range(len(fingers) if arm else len(fingers))]
        self.spread(o, bones, fingers, arm)
        return o, bones

    def spread(self, o, bones, fingers, arm):
        """fingers: (angle, length); arm: where the wrist is. All in the x-z plane, belly of the web along y."""
        s, c, w = o["s"], self.COLS, Vector((arm[0], 0, arm[1])) if arm else Vector((0, 0, 0))
        n, co = (len(fingers) - 1) * c + 1, []
        for j in range(self.ROWS + 1):
            r = j / self.ROWS
            for i in range(n):
                k = min(i // c, len(fingers) - 2)
                t = i / c - k
                (a0, l0), (a1, l1) = fingers[k], fingers[k + 1]
                a, bulge = math.radians(a0 + (a1 - a0) * t), 4 * t * (1 - t)
                q = w + Vector((math.cos(a), 0, math.sin(a))) * (l0 + (l1 - l0) * t) * (1 - o["dip"] * bulge ** .8) * r
                q.y = .028 * bulge * r * min(1, abs(a1 - a0) / 30)
                co += [s * q.x, q.y, q.z]
        o.data.vertices.foreach_set("co", co)
        o.data.update()
        for b, (a, l) in zip(bones, fingers):
            tip = w + Vector((math.cos(math.radians(a)), 0, math.sin(math.radians(a)))) * l * 1.02
            mid = (w + tip) / 2 + Vector((0, -.012, .012))
            self.bend(b, [Vector((s * q.x, q.y, q.z)) for q in (w, mid, tip)], [1.25, .95, .35])

    def build(self):
        root, neck, m = self.root, self.neck, self.m
        # Body and tail, with a cream belly that runs out along the tail.
        n, a = self.AROUND, self.RINGS
        faces = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(a - 1) for i in range(n)]
        colors = []
        for j in range(a):
            u = j / (a - 1)
            for i in range(n):
                front = math.cos(math.tau * i / n)              # 1 on the belly, -1 on the back
                c = mix(BERRY, ROSE, -front * .55 + .1)
                edge = .42 + .5 * soft((u - .38) / .35)
                colors.append(mix(c, CREAM, (front - edge) / .10))
        self.body = self.mesh("body", [(0, 0, 0)] * (n * a), faces, root, m["skin"], colors)
        self.thigh = {s: self.ball("thigh", root, m["paw"], scale=(.082, .105, .105)) for s in (-1, 1)}

        def coat(p):
            c = mix(BERRY, ROSE, (p.y + .25) / 1.5)
            for s in (-1, 1):
                d = (p - unit(s * 50, -16)).length
                c = mix(c, BLUSH, .75 * (1 - d / .30))
            q = p - SNOUT
            return mix(c, CREAM, .92 * (1 - soft((math.hypot(q.x / .52, (q.z + .04) / .30) - .72) / .40))) if p.y < 0 else c
        self.ball("head", neck, m["skin"], shape=skull, paint=coat, u=160, v=120)
        # Gumdrops down the head and back.
        def drop(p):
            k = (1 - p.z) / 2
            return Vector((p.x * (.35 + .65 * k ** .6), p.y * (.35 + .65 * k ** .6), p.z))
        for el, r in ((68, .044), (92, .056), (118, .052), (144, .042)):
            p, _, d = self.face(0, min(el, 89.9)) if el < 90 else self.face(180, 180 - el)
            self.ball("crest", neck, m["mint"], p + d * r * .55, (r * .62, r * .95, r * 1.25), d.to_track_quat("Z", "Y").to_euler(), drop, u=32, v=24)
        self.spikes = [(u, r, self.ball("spike", root, m["mint"], scale=(r * .6, r * .95, r * 1.2), shape=drop, u=32, v=24)) for u, r in ((.10, .036), (.19, .046), (.28, .048), (.37, .042), (.46, .034), (.55, .026), (.64, .020))]
        # Candy-twist horns.
        for s in (-1, 1):
            base, _, d = self.face(s * 62, 52)
            pts = [base - d * .02, base + Vector((s * .045, .01, .075)), base + Vector((s * .055, .02, .15)), base + Vector((s * .025, .01, .215))]
            verts, cols, N, R = [], [], 24, 40
            for j in range(R + 1):
                t = j / R
                b = [(1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t ** 3]
                q = sum((p * k for p, k in zip(pts, b)), Vector())
                r = .048 * (1 - t) ** .55 + .003
                for i in range(N):
                    g = math.tau * i / N
                    groove = math.sin(g * 2 * s + t * 17)
                    rr = r * (1 + .07 * groove)
                    verts.append(q + Vector((math.cos(g) * rr, math.sin(g) * rr, 0)))
                    cols.append(mix(CREAM, (1, .42, .50), groove * 2.2 + .3))
            self.mesh("horn", verts, [(j * N + i, j * N + (i + 1) % N, (j + 1) * N + (i + 1) % N, (j + 1) * N + i) for j in range(R) for i in range(N)], neck, m["horn"], cols)
        # Fin ears.
        self.ears = {}
        for s in (-1, 1):
            e = self.ears[s] = self.empty("ear", neck, self.face(s * 88, 8, -.02)[0])
            self.web("ear", [(62, .13), (28, .20), (-6, .185), (-42, .11)], None, .20, e, (MINT, (.55, .95, .80)), "teal", s)
        # Sprinkles on the forehead and cheeks.
        for i, (az, el) in enumerate(((-9, 47), (8, 55), (13, 38), (-20, 58), (24, 53), (-2, 34), (-62, 12), (64, 16), (-68, -4), (70, 0))):
            p, turn, d = self.face(az, el, .001)
            self.ball("sprinkle", neck, mat("sugar", SUGAR[i % 5], .25, coat=.6), p, (.0085, .019, .0075), (d.to_track_quat("Z", "Y") @ Matrix.Rotation(i * 1.9, 3, "Z").to_quaternion()).to_euler(), u=20, v=12)
        # Eyes, open and shut.
        self.eyes = {"open": [], "closed": [], "happy": []}
        for s in (-1, 1):
            p, r, _ = self.face(s * 31, 6, -.004)
            e = self.empty("eye", neck, p)
            e.rotation_euler = r
            self.eyes["open"] += [self.ball("eye", e, m["night"], (0, 0, 0), (.077, .096, .027), u=48, v=24), self.ball("iris", e, m["iris"], (0, -.020, .0075), (.060, .062, .0225), u=40, v=20),
                                  self.ball("glint", e, m["glint"], (0, -.045, .0125), (.034, .024, .0145), u=32, v=16), self.ball("pupil", e, m["night"], (0, -.004, .0135), (.030, .036, .017), u=32, v=16),
                                  self.ball("shine", e, m["white"], (-.022, .038, .0225), (.022, .025, .008), u=24, v=12), self.ball("shine2", e, m["white"], (.024, -.022, .0255), (.010, .011, .005), u=16, v=8)]
            lash = self.tube("lash", neck, m["line"], .010)
            self.bend(lash, [self.face(s * a, el, .006)[0] for a, el in ((19, 18), (27, 26), (36, 26.5), (44, 20.5), (53, 22.5))], [.25, .7, 1.0, 1.1, .25])
            self.eyes["open"].append(lash)
            for kind, bow in (("closed", -1), ("happy", 1)):
                t = self.tube(kind, neck, m["line"], .011)
                self.bend(t, [self.face(s * 31 + k * 14, 6 + bow * 8 * (1 - k * k) - bow * 2, .004)[0] for k in (-1, -.5, 0, .5, 1)], [.5, 1, 1.15, 1, .5])
                self.eyes[kind].append(t)
            self.ball("nostril", neck, m["line"], self.face(s * 7, -13, 0)[0], (.0095, .006, .007), u=20, v=12)
        self.mouths = {}
        t = self.tube("smile", neck, m["line"], .0075)
        self.bend(t, [self.face(k * 19, -26 - 9 * (1 - k * k), .002)[0] for k in (-1, -.5, 0, .5, 1)], [.6, 1, 1, 1, .6])
        self.mouths["smile"] = [t]
        p, r, _ = self.face(0, -31, -.002)
        self.lips = e = self.empty("mouth", neck, p)
        e.rotation_euler = r
        def lips(name, material, wide, top, low, out):          # painted onto the snout, so it follows its curve
            N, R, verts = 24, 8, []
            for j in range(R + 1):
                for i in range(N + 1):
                    k = 2 * i / N - 1
                    verts.append(self.face(k * wide, top(k) + (low(k) - top(k)) * j / R, out)[0])
            return self.mesh(name, verts, [(j * (N + 1) + i, (j + 1) * (N + 1) + i, (j + 1) * (N + 1) + i + 1, j * (N + 1) + i + 1) for j in range(R) for i in range(N)], neck, material)
        upper = lambda k: -23 - 6 * (1 - k * k)
        lower = lambda k: upper(k) - 19 * math.sqrt(max(0, 1 - k * k))
        self.mouths["open"] = [lips("grin", m["line"], 18, upper, lower, .003), lips("tongue", m["tongue"], 10.5, lambda k: -40 + 3 * k * k - 0 * k, lambda k: max(lower(k * .58) + 1.2, -40 + 3 * k * k - 7.5 * math.sqrt(max(0, 1 - k * k))), .005)]
        self.mouths["blow"] = [self.ball("lip", e, m["tongue"], (0, .012, -.002), (.036, .036, .016), u=32, v=16), self.ball("hole", e, m["line"], (0, .012, .006), (.024, .024, .014), u=32, v=16)]
        # Arms and legs.
        self.limbs, self.paws = {}, {}
        for side in ("left", "right", "footl", "footr"):
            leg = side.startswith("foot")
            self.limbs[side] = self.tube(side, root, m["paw"], .058 if leg else .046)
            e = self.paws[side] = self.empty(side, root)
            self.ball("paw", e, m["paw"], (0, -.015 if leg else 0, 0), (.066, .088, .050) if leg else (.054, .056, .050), u=40, v=24)
            for k in (-1, 0, 1):
                self.ball("claw", e, m["claw"], (k * (.036 if leg else .030), (-.090 if leg else -.048) + abs(k) * .012, -.012), (.014, .022, .014), u=16, v=12)
        # Wings.
        self.wings = {}
        for s in (-1, 1):
            e = self.empty("wing", root)
            self.wings[s] = (e, *self.web("wing", self.FINGERS, self.WRIST, .26, e, ((.10, .66, .58), (.50, .97, .78)), "teal", s), self.tube("arm", e, m["teal"], .018))
        # The lollipop at the end of the tail: a pink and cream swirl.
        def swirl(p):
            r, a = math.hypot(p.x, p.y), math.atan2(p.y, p.x)
            k = math.sin(3 * a + 10.5 * r)
            return mix((1.0, .93, .80), mix((1, .10, .26), (.08, .70, .62), (math.sin(1.5 * a + 5.25 * r) * 0)), k * 2.4 + .5)
        self.candy = self.ball("candy", root, m["candy"], scale=(.118, .118, .040), paint=swirl, u=180, v=120)
        # Crystals that float around, each with its own colour.
        self.gems = []
        for i, c in enumerate(GEMS):
            ring = lambda r, z: [(r * math.cos(math.tau * k / 6), r * math.sin(math.tau * k / 6), z) for k in range(6)]
            verts = [(0, 0, -1)] + ring(.46, -.30) + ring(.46, .38) + [(0, 0, 1)]
            faces = [(0, 1 + (k + 1) % 6, 1 + k) for k in range(6)] + [(1 + k, 1 + (k + 1) % 6, 7 + (k + 1) % 6, 7 + k) for k in range(6)] + [(7 + k, 7 + (k + 1) % 6, 13) for k in range(6)]
            g = self.mesh("gem", verts, faces, None, mat("gem", c, .08, .30, coat=1))
            g.data.shade_flat()
            self.gems.append(g)

    WRIST = (.13, .17)
    FINGERS = [(56, .40), (24, .50), (-10, .44), (-50, .30), (-127.4, .214)]
    SHUT = [(-52, .30), (-68, .37), (-84, .37), (-98, .27), (-126, .10)]

    def light(self, size, wide, samples):
        s = self.scene
        cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
        s.collection.objects.link(cam)
        s.camera = cam
        cam.data.type, cam.data.ortho_scale = "ORTHO", wide
        cam.location, cam.rotation_euler = (0, -6, .62 + 6 * math.tan(math.radians(4))), (math.radians(86), 0, 0)
        for rot, power, color, soft_ in (((50, 0, -35), 3.0, (1, .97, .92), .5), ((65, 0, 60), 1.1, (.75, .85, 1), .8), ((-60, 0, 200), 2.2, (.8, .9, 1), .4)):
            o = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
            o.data.energy, o.data.color, o.data.angle = power * .82, color, soft_
            o.rotation_euler = [math.radians(a) for a in rot]
            s.collection.objects.link(o)
        w = s.world = bpy.data.worlds.new("w")
        w.use_nodes = True
        w.node_tree.nodes["Background"].inputs[0].default_value = (.62, .68, .80, 1)
        w.node_tree.nodes["Background"].inputs[1].default_value = .75
        s.render.engine = "CYCLES"
        s.cycles.samples, s.cycles.use_denoising = samples, True
        s.cycles.max_bounces = 4
        s.render.film_transparent = True
        s.render.resolution_x, s.render.resolution_y = size
        s.render.image_settings.color_mode = "RGBA"
        s.view_settings.view_transform = "Standard"
        s.render.use_persistent_data = True

    # -- posing --
    def skin(self, p):
        """Lay the skin around the spine; keeps the spine's frames for all that is attached to it."""
        pts = []
        for k, (a, b) in enumerate(zip(UPRIGHT, CURLED)):
            q = [x + (y - x) * p["curl"] for x, y in zip(a, b)]
            q[0], q[5] = q[0] * (1 - 2 * p["other"]), q[5] * (1 - 2 * p["other"])   # the tail swings to the other side
            w = max(0, (k - 3.5) / 5.5) ** 1.3
            q[0] += p["tail"][0] * w; q[1] += p["tail"][1] * w; q[2] += p["tail"][2] * w
            q[1] += p["arch"] * (1 - abs(k - 2) / 2 if k < 4 else 0)
            pts.append(q)
        pts = [[2 * a - b for a, b in zip(pts[0], pts[1])]] + pts + [[2 * a - b for a, b in zip(pts[-1], pts[-2])]]
        last, self.frames, co, n = len(pts) - 3, [], [], self.AROUND

        def at(u):
            k = min(int(u * last), last - 1)
            t = u * last - k
            c = (-.5 * t + t * t - .5 * t ** 3, 1 - 2.5 * t * t + 1.5 * t ** 3, .5 * t + 2 * t * t - 1.5 * t ** 3, -.5 * t * t + .5 * t ** 3)
            return [sum(w * q[d] for w, q in zip(c, pts[k:k + 4])) for d in range(8)]
        self.at = at
        for j in range(self.RINGS):
            u = j / (self.RINGS - 1)
            q, a, b = at(u), at(max(0, u - .02)), at(min(1, u + .02))
            c, t = Vector(q[:3]), (Vector(b[:3]) - Vector(a[:3])).normalized()
            v = Vector(q[5:])
            v = (v - t * v.dot(t)).normalized()
            s = v.cross(t)                                      # towards the dragon's left
            cap = math.sqrt(max(0, 1 - max(0, 1 - u / .03) ** 2)) * math.sqrt(max(0, 1 - max(0, 1 - (1 - u) / .015) ** 2))
            self.frames.append((c, t, v, s, q[3], q[4]))
            for i in range(n):
                g = math.tau * i / n
                w = c + (v * math.cos(g) * q[4] + s * math.sin(g) * q[3]) * cap
                co += w[:]
        self.body.data.vertices.foreach_set("co", co)
        self.body.data.update()

    def frame(self, u):
        return self.frames[round(u * (self.RINGS - 1))]

    def pose(self, **changes):
        p = {**REST, **changes}
        rad = math.radians
        turn = Matrix.Rotation(rad(p["roll"]), 4, "Y") @ Matrix.Rotation(rad(p["yaw"]), 4, "Z") @ Matrix.Rotation(rad(p["pitch"]), 4, "X") @ Matrix.Rotation(rad(p["twist"]), 4, "Z")
        mid, q = Vector((0, 0, .45)), p["squash"]
        foot = 1 - soft((abs(p["roll"]) + abs(p["pitch"])) / 40)    # breathing keeps the feet still; turning goes around the middle
        self.root.matrix_world = Matrix.Translation(Vector((p["x"], 0, p["lift"] + p["bob"])) + mid * (1 + (q - 1) * foot)) @ turn @ Matrix.Diagonal((q ** -.5, q ** -.5, q, 1)) @ Matrix.Translation(-mid)
        self.skin(p)
        k = p["curl"]
        c = Vector(self.at(0)[:3])
        c = c.lerp(c + Vector((.10, -.17, -.155)), k)            # curled up, the head lies on the paws
        self.neck.location = c + Vector((0, 0, -.015)) + Vector(p["neck"])
        self.neck.rotation_euler = [rad(a) for a in p["head"]]
        for sets, now in ((self.eyes, p["eyes"]), (self.mouths, p["mouth"])):
            for kind, parts in sets.items():
                for o in parts:
                    o.hide_render = kind != now
        for side, s in (("left", 1), ("right", -1), ("footl", 1), ("footr", -1)):
            leg = side.startswith("foot")
            c, t, v, o, w, d = self.frame(.31 if leg else .115)
            hip = c + o * s * w * (.70 if leg else .78) + v * d * (.10 if leg else .25)
            paw = Vector(p[side][:3])
            if leg:
                th = self.thigh[s]
                th.location = hip + (paw - hip).normalized() * .035
                th.rotation_euler = Matrix((o, -v, -t)).transposed().to_euler()
            knee = (hip + paw) / 2 + (v * .035 + o * s * .02 if leg else o * s * .035 - v * .005 + t * .015)
            self.bend(self.limbs[side], [hip, knee, paw], [1.25, 1.08, .92] if leg else [1.2, 1.0, .9])
            self.paws[side].location = paw
            r = p[side][3:] or (0, 0, s * 12)
            self.paws[side].rotation_euler = [rad(a) for a in r]
        for u, r, o in self.spikes:
            c, t, v, s, w, d = self.frame(u)
            o.location = c - v * (d + r * .45)
            o.rotation_euler = Matrix((s, -t, -v)).transposed().to_euler()
        c, t, v, o, w, d = self.frame(.165 + .05 * p["curl"])
        base = Matrix((o, -v, -t)).transposed()
        f = p["fold"]
        for s, (e, web, bones, arm) in self.wings.items():
            e.location = c - v * d * (.82 + .10 * p["curl"]) + o * s * w * (.35 + .33 * p["curl"])
            e.rotation_euler = (base @ Matrix.Rotation(rad(s * p["sweep"]), 3, "Z") @ Matrix.Rotation(rad(-s * p["wing"]), 3, "Y")).to_euler()
            wrist = [a + (b - a) * f for a, b in zip(self.WRIST, (.085, .05))]
            self.spread(web, bones, [tuple(x + (y - x) * f for x, y in zip(a, b)) for a, b in zip(self.FINGERS, self.SHUT)], wrist)
            self.bend(arm, [(0, 0, 0), (s * wrist[0] * .35, -.01, wrist[1] * .75), (s * wrist[0], 0, wrist[1])], [1.3, 1, .9])
        for s, e in self.ears.items():
            e.rotation_euler = (0, rad(-s * p["ears"]), rad(s * 28))
        # The candy shows its swirl to the viewer, whichever way the tail goes.
        c, t = self.frames[-1][:2]
        world = self.root.matrix_world.to_3x3().normalized()
        look = world.inverted() @ Vector((.22, -1, .18))
        look = (look - t * look.dot(t) * .8).normalized()
        across = t.cross(look).normalized()
        self.candy.matrix_local = Matrix.Translation(c + t * .095) @ Matrix((across, look.cross(across), look)).transposed().to_4x4() @ Matrix.Diagonal((.118, .118, .040, 1))
        self.spots = []
        for i, g in enumerate(self.gems):
            size = max(0, min(1, p["gems"] * 1.6 - i * .12))    # they come one after the other
            a = math.tau * (i / len(self.gems)) + rad(p["gemturn"])
            g.hide_render = size < .02
            r = p["gemwide"]
            at = Vector((p["x"] + (.72 * r * math.cos(a)), .56 * r * math.sin(a), p["lift"] + p["bob"] * .4 + .43 + .21 * math.sin(a) + .05 * math.sin(a * 2 + i * 2.1)))
            g.location, g.scale = at, [max(size, .001) * k for k in (.105, .105, .140)]
            g.rotation_euler = (.25 * math.sin(a + i), .30 * math.cos(a * 2 + i), a * 2 + i)
            self.spots.append((at, size))
        bpy.context.view_layer.update()
        return p

    def where(self, point, parent=None):
        """The pixel of a spot on the dragon, or in the world with parent=False."""
        from bpy_extras.object_utils import world_to_camera_view
        at = Vector(point) if parent is False else (parent or self.root).matrix_world @ Vector(point)
        c = world_to_camera_view(self.scene, self.scene.camera, at)
        r = self.scene.render
        return c.x * r.resolution_x, (1 - c.y) * r.resolution_y

    def render(self, path):
        self.scene.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
