"""Draws Sir Osric, the site's pixel skull knight, into public/skull-knight.png.

Every part is a polygon shaded with an ordered (Bayer) dither, so the whole
sheet can be redrawn from this file:  python3 scripts/generate-skull-knight.py
"""
import math
import sys
from contextlib import contextmanager
from PIL import Image, ImageChops, ImageDraw

W = H = 56
CX, GROUND = 28, 54
BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]

INK = (9, 9, 13)
BONE = [(128, 114, 98), (184, 170, 146), (226, 216, 192), (248, 242, 226)]
STEEL = [(17, 19, 26), (32, 35, 46), (54, 60, 76), (98, 108, 132)]
DARK = [(14, 15, 21), (26, 28, 37), (44, 48, 62)]
CAPE = [(13, 14, 21), (24, 27, 39), (42, 48, 68), (70, 80, 108)]
SASH = [(46, 10, 18), (84, 18, 28), (128, 30, 38)]
HORN = [(40, 37, 40), (70, 65, 68), (116, 108, 108)]
BLADE = [(92, 102, 122), (150, 162, 182), (214, 224, 238)]
BRASS = [(104, 78, 44), (168, 130, 70)]
SOUL = [(18, 116, 128), (48, 200, 200), (176, 255, 244)]


class Canvas:
    def __init__(self, dx=0, dy=0, rot=0, sx=1.0, sy=1.0, pivot=(CX, GROUND)):
        self.im = Image.new("RGBA", (W, H))
        self.t = (dx, dy, math.radians(rot), sx, sy, pivot)
        self.local = (0, 0, 0)

    @contextmanager
    def at(self, x, y, rot=0):
        """Draw in coordinates centred on (x, y) and tilted by rot degrees."""
        self.local = (x, y, math.radians(rot))
        yield
        self.local = (0, 0, 0)

    def p(self, x, y):
        lx, ly, a = self.local
        x, y = lx + x * math.cos(a) - y * math.sin(a), ly + x * math.sin(a) + y * math.cos(a)
        dx, dy, r, sx, sy, (px, py) = self.t
        x, y = (x - px) * sx, (y - py) * sy
        return (px + dx + x * math.cos(r) - y * math.sin(r),
                py + dy + x * math.sin(r) + y * math.cos(r))

    def poly(self, pts, ramp, outline=True, light=(-0.5, -0.85)):
        pts = [self.p(*q) for q in pts]
        mask = Image.new("L", (W, H))
        ImageDraw.Draw(mask).polygon(pts, fill=255, outline=255)
        if outline:
            # plus-shaped dilation keeps the outline one pixel thick
            ring = mask
            for ox, oy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                ring = ImageChops.lighter(ring, ImageChops.offset(mask, ox, oy))
            self.im.paste(INK + (255,), (0, 0), ring)
        xs, ys = [q[0] for q in pts], [q[1] for q in pts]
        cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
        rx, ry = max(1, (max(xs) - min(xs)) / 2), max(1, (max(ys) - min(ys)) / 2)
        m, out = mask.load(), self.im.load()
        for y in range(H):
            for x in range(W):
                if m[x, y]:
                    v = ((x - cx) / rx * light[0] + (y - cy) / ry * light[1]) * 0.5 + 0.5
                    v = max(0, min(0.999, v)) * (len(ramp) - 1)
                    i = int(v)
                    i += (v - i) > (BAYER[y % 4][x % 4] + 0.5) / 16
                    out[x, y] = ramp[min(i, len(ramp) - 1)] + (255,)

    def oval(self, x, y, rx, ry, ramp, **kw):
        self.poly([(x + math.cos(i / 32 * math.tau) * rx, y + math.sin(i / 32 * math.tau) * ry)
                   for i in range(32)], ramp, **kw)

    def limb(self, a, b, w, ramp):
        (ax, ay), (bx, by) = a, b
        d = math.hypot(bx - ax, by - ay) or 1
        nx, ny = -(by - ay) / d * w / 2, (bx - ax) / d * w / 2
        self.poly([(ax + nx, ay + ny), (bx + nx, by + ny), (bx - nx, by - ny), (ax - nx, ay - ny)], ramp)

    def dot(self, x, y, c, w=1, h=1):
        x, y = self.p(x, y)
        x, y = round(x), round(y)
        ImageDraw.Draw(self.im).rectangle([x, y, x + w - 1, y + h - 1], fill=c + (255,))

    def line(self, pts, c):
        ImageDraw.Draw(self.im).line([self.p(*q) for q in pts], fill=c + (255,))


def plume(c, phase, power, lean=0):
    """Soul-fire burning out of the split in the helm; power 0 is out."""
    if power <= 0:
        return
    for k, ramp in ((1, SOUL[:2]), (.55, SOUL[1:])):
        h, w = 7 * power * k, 4.6 * k * (.6 + .4 * power)
        s = math.sin(phase * math.tau) * 1.6
        t = math.cos(phase * math.tau) * 1.2
        c.poly([(-w, -10), (-w * .9 + s * .4 - lean * .4, -11 - h * .55), (-w * .3 - lean * .5, -11 - h * .35),
                (s - lean, -11 - h), (w * .4 - lean * .4, -11 - h * .4), (w * .8 + t * .4 - lean * .5, -11 - h * .65),
                (w, -10)], ramp, outline=False, light=(0, -1))


def sockets(c, xs, y, mood, look=0):
    for ex, s in xs:
        c.oval(ex, y, 2.5, 2.5, [INK, INK], outline=False)
        if mood == "open":
            # the brow slants down to the nose, leaving only a hard glint
            c.dot(ex - 1 + look, y + 1, SOUL[2], 2, 1)
            c.dot(ex - 1 + look + (s > 0), y, SOUL[1])
            continue
        if mood == "shut":
            c.dot(ex - 1, y + 1, SOUL[0], 2, 1)
        elif mood == "joy":
            c.dot(ex - 2, y, SOUL[1], 1, 1)
            c.dot(ex - 1, y - 1, SOUL[2], 2, 1)
            c.dot(ex + 1, y, SOUL[1], 1, 1)
        elif mood == "sad":
            c.dot(ex - 1, y + 1, SOUL[1], 2, 1)
        elif mood == "wide":
            c.dot(ex - 1, y - 1, SOUL[1], 3, 3)
            c.dot(ex, y, SOUL[2])


def skull(c, x, y, mood="open", tilt=0, phase=0.0, power=1.0, jaw=0.0, look=0, tears=-1):
    with c.at(x, y, tilt):
        plume(c, phase, power)
        # left horn whole, right horn snapped
        c.poly([(-8, -5), (-13, -6), (-15.5, -10), (-15, -14), (-12.5, -10.5), (-7, -9)], HORN)
        c.poly([(8, -5), (12, -6), (13, -8.5), (11.5, -9), (7, -9)], HORN)
        c.poly([(-4.5, 5), (4.5, 5), (4, 9.5 + jaw), (-4, 9.5 + jaw)], BONE[:3])
        if jaw > 1:
            c.dot(-3, 7, INK, 6, round(jaw))
        c.poly([(-9, -3), (9, -3), (9, 2), (7, 5.5), (4.5, 7), (-4.5, 7), (-7, 5.5), (-9, 2)], BONE)
        for tx in (-3, -1, 1, 3):
            c.dot(tx, 6, BONE[0], 1, 2)
        c.dot(-.5, 3.5, INK, 1, 2)
        dome = [(math.cos(a) * 10, -3 + math.sin(a) * 8) for a in (math.pi * (1 + i / 12) for i in range(13))]
        c.poly(dome + [(9.5, -1.5), (3, -2), (0, 1), (-3, -2), (-9.5, -1.5)], STEEL)
        c.line([(-9, -2), (-3, -2.5), (0, .5), (3, -2.5), (9, -2)], BRASS[1])
        c.line([(3, -10), (5, -7.5), (4, -5.5)], INK)
        sockets(c, ((-4.3, -1), (4.3, 1)), 1.8, mood, look)
        if tears >= 0:
            for s in (-1, 1):
                c.dot(s * 5, 4 + tears % 4, SOUL[1], 1, 2)
                c.dot(s * 5, 4, SOUL[2])


def skull_side(c, x, y, phase, power=1.0):
    with c.at(x, y):
        plume(c, phase, power, lean=7)
        c.poly([(1, 4), (7.5, 5), (7, 9.5), (2, 9)], BONE[:3])
        c.poly([(-7, -3), (9, -3), (9, 2), (10, 4.5), (8.5, 7), (2, 7), (0, 4.5), (-6, 3)], BONE)
        for tx in (4, 6, 8):
            c.dot(tx, 6, BONE[0], 1, 2)
        c.dot(9, 3, INK, 1, 2)
        dome = [(-.5 + math.cos(a) * 10, -3 + math.sin(a) * 8) for a in (math.pi * (1 + i / 12) for i in range(13))]
        c.poly(dome + [(9.5, -1), (5, -2), (-4, -1.5), (-7, 3), (-10, 1)], STEEL)
        c.line([(9, -1.5), (5, -2.5), (-4, -2)], BRASS[1])
        c.poly([(-1, -5), (-5, -7), (-7, -11), (-5.5, -14), (-4, -10), (2, -8)], HORN)
        sockets(c, ((5.2, 1),), 1.5, "open", 1)


def sword(c, x, y, rot, length=20):
    """Notched broadsword gripped at (x, y); rot 0 points straight down."""
    with c.at(x, y, rot):
        n = length
        c.poly([(-1.8, 3), (1.8, 3), (1.8, n * .45), (1, n * .5), (1.8, n * .56), (1.8, n - 2), (0, n + 1), (-1.8, n - 2)],
               BLADE, light=(-.9, -.4))
        c.line([(0, 4), (0, n - 4)], BLADE[0])
        c.limb((0, -3), (0, 2), 1.4, HORN[:2])
        c.poly([(-4.5, 1.5), (4.5, 1.5), (4.5, 2.8), (-4.5, 2.8)], BRASS)
        c.dot(-1, -4, BRASS[1], 2, 2)


def cape(c, spread, sway, b):
    lift, w = spread * 15, 13 + spread * 11
    hem = []
    for i in range(9):
        u = i / 4 - 1
        hem.append((CX + u * w + sway, (52 if i % 2 == 0 else 48) - lift * abs(u) ** .7 + (i % 3)))
    c.poly([(CX + 7, 29 + b)] + hem[::-1] + [(CX - 7, 29 + b)], CAPE, light=(-.4, -.9))


def shroud(c, b, sway, hem=52):
    """Cape drawn shut over the armour, so only the skull and pauldrons show."""
    for s in (-1, 1):
        c.poly([(CX - s, 31 + b), (CX + s * 8, 30 + b), (CX + s * 11.5, 36 + b), (CX + s * 13 + sway, hem),
                (CX + s * 10 + sway, hem - 3), (CX + s * 7 + sway, hem + 1), (CX + s * 4 + sway, hem - 2),
                (CX - s + sway * .5, hem + 1)], CAPE, light=(-.5, -.8))
        c.line([(CX + s * 5, 37 + b), (CX + s * 7 + sway, hem - 4)], CAPE[0])
    c.poly([(CX - 2, 31 + b), (CX + 2, 31 + b), (CX, 34 + b)], SOUL[:2], outline=True)


def torso(c, b):
    c.poly([(CX - 6, 30 + b), (CX + 6, 30 + b), (CX + 5, 39 + b), (CX + 6, 45 + b), (CX - 6, 45 + b), (CX - 5, 39 + b)], STEEL)
    c.line([(CX + 1, 32 + b), (CX + 3, 34 + b), (CX + 1, 36 + b), (CX + 2, 38 + b)], SOUL[1])
    c.poly([(CX - 5, 40 + b), (CX + 5, 40 + b), (CX + 5, 41 + b), (CX - 5, 41 + b)], BRASS, outline=False)
    c.poly([(CX - 2, 42 + b), (CX + 2, 42 + b), (CX + 2, 47 + b), (CX, 49 + b), (CX - 2, 47 + b)], SASH)


def front(mood="open", bob=0.0, sway=0.0, hands=((-2, 36), (2, 36)), feet=((-4, 0), (4, 0)), spread=0.0, phase=0.0,
          power=1.0, jaw=0.0, look=0, tears=-1, blade=None, head=(0, 0, 0), seated=False, over=False, closed=False, **tf):
    c, b = Canvas(**tf), bob
    cape(c, spread, sway, b)
    if blade and not over:
        sword(c, *blade)
    if not seated:
        for fx, fy in feet:
            c.limb((CX + fx * .8, 43 + b), (CX + fx, 49 + fy), 3.4, DARK)
            c.poly([(CX + fx - 3, 49 + fy), (CX + fx + 2, 49 + fy), (CX + fx + 3, 53 + fy), (CX + fx - 3, 53 + fy)], STEEL[:3])
    torso(c, b)
    if seated:
        for s in (-1, 1):
            c.limb((CX + s * 3, 48), (CX + s * 8, 50), 4, DARK)
            c.oval(CX + s * 9.5, 50.5, 3, 2.7, STEEL[:3])
    if blade and over:
        sword(c, *blade)
    if closed:
        shroud(c, b, sway)
    for (hx, hy), s in zip(hands, (-1, 1)):
        if closed:
            c.oval(CX + s * 8, 31.5 + b, 3.6, 3, STEEL)
            continue
        c.limb((CX + s * 7, 33 + b), (CX + hx, hy + b), 3, DARK)
        c.oval(CX + hx, hy + b, 1.9, 1.9, STEEL[1:])
        c.oval(CX + s * 8, 31.5 + b, 3.6, 3, STEEL)
    skull(c, CX + head[0], 20 + b + head[1], mood, head[2], phase, power, jaw, look, tears)
    return c.im


def walk(i):
    a = i / 8 * math.tau
    swing, b = math.sin(a), -abs(math.cos(a)) * 1.4
    c = Canvas(rot=2)
    f = math.sin(a + 1) * 1.5
    c.poly([(CX + 3, 29 + b), (CX - 5, 30 + b), (CX - 14 + f, 43 + b), (CX - 15 + f, 49 + b), (CX - 11 + f, 46 + b),
            (CX - 8 + f, 51 + b), (CX - 5, 46 + b), (CX - 2, 50 + b), (CX + 2, 45 + b)], CAPE, light=(-.4, -.9))
    # the sword drags behind him, its tip scraping the floor
    sword(c, CX - 4, 39 + b * .5, 52, 19)
    for s in (-1, 1):
        fy, fx = -max(0, math.cos(a) * s) * 3, CX + swing * s * 6
        c.limb((CX, 43 + b), (fx, 49 + fy), 3.6, DARK if s == 1 else DARK[:2])
        c.poly([(fx - 2, 49 + fy), (fx + 2, 49 + fy), (fx + 4, 51.5 + fy), (fx + 4, 53 + fy), (fx - 2, 53 + fy)],
               STEEL[:3] if s == 1 else STEEL[:2])
    c.poly([(CX - 4, 30 + b), (CX + 5, 30 + b), (CX + 6, 36 + b), (CX + 5, 45 + b), (CX - 5, 45 + b)], STEEL)
    c.poly([(CX - 4, 40 + b), (CX + 5, 40 + b), (CX + 5, 41 + b), (CX - 4, 41 + b)], BRASS, outline=False)
    c.limb((CX, 33 + b), (CX - 4, 39 + b * .5), 3, DARK)
    c.oval(CX - 4, 39 + b * .5, 1.9, 1.9, STEEL[1:])
    c.oval(CX + 1, 32 + b, 3.8, 3.2, STEEL)
    skull_side(c, CX + 2, 20 + b, i / 8)
    return c.im


def heap():
    """Landing too hard shakes him into a pile of parts."""
    c = Canvas()
    sword(c, CX + 17, 32, 8, 20)
    c.poly([(CX - 18, 53), (CX - 13, 46), (CX, 43), (CX + 12, 46), (CX + 17, 53)], CAPE)
    c.limb((CX - 17, 51), (CX - 10, 47), 2, BONE)
    c.limb((CX + 5, 51), (CX + 13, 50), 2, BONE)
    c.oval(CX + 8, 47, 4, 3.2, STEEL)
    c.oval(CX - 12, 51, 3, 2.4, STEEL[:3])
    skull(c, CX - 2, 43, "shut", -14, 0, .25)
    return c.im


def light(i):
    """Dithered pool of soul-light, drawn under the pet."""
    im = Image.new("RGBA", (W, H))
    px, r = im.load(), [1, .78, .56, .36][i]
    for y in range(H):
        for x in range(W):
            d = math.hypot((x - CX) / (26 * r), (y - 49) / (6 * r))
            if d < 1 and (1 - d) * .95 > (BAYER[y % 4][x % 4] + .5) / 16:
                px[x, y] = SOUL[1] + (255,)
    return im


REST = dict(closed=True)
PLANTED = dict(blade=(CX + 17, 33, 0, 20))
UP = ((-13, 23), (13, 23))


def cheer(b, phase, jaw, spread=0.0, feet=((-4, 0), (4, 0)), **kw):
    return front("joy", b, 0, hands=((-12, 30), (14, 26)), blade=(CX + 14, 26 + b, 188, 19), spread=spread,
                 feet=feet, phase=phase, jaw=jaw, power=1.1, **kw)


ROWS = [
    [front(m, b, b * .8, phase=i / 6, **REST) for i, (m, b) in
     enumerate([("open", 0), ("open", .5), ("shut", 1), ("open", 1), ("open", .5), ("open", 0)])],
    [walk(i) for i in range(8)],
    [front("wide", 0, s * 2, hands=((-12, 37 - s * 2), (12, 37 + s * 2)), feet=((-4 + s, -1 - (s > 0)), (4 + s, -1 - (s < 0))),
           phase=i / 4, jaw=2, spread=.15, rot=s * 4, pivot=(CX, 12)) for i, s in enumerate((-1, 0, 1, 0))],
    [front("wide", 0, 0, hands=UP, spread=.9, feet=((-6, -3), (6, -2)), jaw=3, power=1.1),
     front("wide", 0, 0, hands=((-14, 27), (14, 27)), spread=.6, feet=((-6, -2), (6, -3)), jaw=3, phase=.5, power=1.1),
     heap(),
     front("shut", 4, 0, seated=True, hands=((-9, 20), (9, 20)), head=(3, 1, 18), power=.4, **PLANTED),
     front("open", 0, 0, **REST)],
    [front(m, 4 + b, 0, seated=True, hands=((-7, 42), (7, 42)), phase=i / 6, look=lk, **PLANTED) for i, (m, b, lk) in
     enumerate([("open", 0, 0), ("open", .4, 1), ("open", .8, 1), ("shut", .8, 0), ("open", .4, -1), ("open", 0, -1)])],
    [front("out", 4 + b, 0, seated=True, hands=((-7, 42), (7, 42)), phase=i / 6, power=.28, head=(-2, 3 + b, -14), closed=True, **PLANTED)
     for i, b in enumerate([0, .4, .8, 1, .8, .4])],
    # lifts his own skull like a hat
    [front("open", 0, 0, hands=((-10, 22), (9, 42)), phase=0, **PLANTED),
     front("joy", 0, 0, hands=((-10, 20), (9, 42)), head=(-1, -3, -8), phase=.25, power=.6, **PLANTED),
     front("joy", 0, 0, hands=((-11, 19), (9, 42)), head=(-2, -4, -14), phase=.5, power=.5, jaw=1.5, **PLANTED),
     front("joy", 0, 0, hands=((-10, 21), (9, 42)), head=(-1, -2, -6), phase=.75, power=.75, **PLANTED)],
    [cheer(1, 0, 0), cheer(0, .2, 2.5), cheer(-1.5, .4, 0, .4, ((-5, -4), (5, -3))), cheer(-1.5, .6, 2.5, .5, ((-4, -3), (6, -5))),
     cheer(0, .8, 0, .2), cheer(1, 0, 2.5)],
    [front("sad", 4 + (i % 4 > 1) * .5, 0, seated=True, hands=((-5, 43), (5, 43)), tears=i, power=.4, phase=i / 8,
           head=(0, 2, 5)) for i in range(8)],
    [light(i) for i in range(4)],
]

sheet = Image.new("RGBA", (W * 8, H * len(ROWS)))
for r, row in enumerate(ROWS):
    for k, frame in enumerate(row):
        sheet.paste(frame, (k * W, r * H))
out = sys.argv[1] if len(sys.argv) > 1 else "public/skull-knight.png"
sheet.save(out, optimize=True)
print(out, sheet.size)
