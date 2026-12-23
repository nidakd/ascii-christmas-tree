"""ASCII karakterlerden oluşan, etrafında ışık dönen yılbaşı ağacı animasyonu (1080x1920 MP4).

Kullanım:
    python3 yilbasi_agaci.py               # videoyu üretir: yilbasi_agaci.mp4
    python3 yilbasi_agaci.py --kare 13     # 13. saniyeden tek kare (deneme için)

Gerekenler: numpy, pillow, ffmpeg
"""
import argparse
import math
import multiprocessing as mp
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

# ---------------- Ayarlar: istediğini değiştir ----------------
IMZA = "nidakd"                # sol alttaki ve yazının altındaki isim, örn. "nida.codes"
YAZI = "MERRY CHRISTMAS"
YIL = "2026"
SURE, FPS = 18.0, 30
W, H = 1080, 1920
TOP_H = H
OFF = 280                      # ağacı dikeyde ortalamak için kaydırma
CIKTI = "yilbasi_agaci.mp4"
# --------------------------------------------------------------

MENLO = "/System/Library/Fonts/Menlo.ttc"


def font(size):
    try:
        return ImageFont.truetype(MENLO, size)
    except OSError:
        return ImageFont.load_default(size)


def smooth(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


# ---------- 3B sahne ----------
Y_TOP, Y_BOT = 230.0, 845.0    # ağacın tepesi ve alt ucu (ekran koordinatı)
R_MAX = 330.0


TIERS = 8


def cone_radius(u, frac=None):
    """u: 0 tepe, 1 taban. frac: katın içindeki yer (1: kat ucu)."""
    if frac is None:
        frac = (u * TIERS) % 1.0
    return R_MAX * (0.07 + 0.93 * u ** 0.9) * (0.42 + 0.58 * frac ** 0.8)


# Kullanılan bütün karakterler tek dizide; her nokta bir karakter taşır
GLYPHS = "pinefrshucgoldwamyjv*.+:o0@#=|"
SIZES = (12, 15)
SWIRL_TIME = 0.7               # bir karakterin dönerek yerine oturma süresi
SPIN = 0.0                     # ağacın dönüş hızı (0: sabit) (radyan/saniye)


TURNS = 5                      # ağaç oluşurken ucun attığı tur sayısı
GROW_START, GROW_TIME = 1.9, 3.8


def spiral(u, ang):
    """Yukarıdan aşağıya, ağacın etrafında dönen oluşum sırası (0..1)."""
    a = (ang / (2 * math.pi)) % 1.0
    return np.clip((np.round(u * TURNS - a) + a) / TURNS, 0, 1)


def pick(rng, chars, n):
    return np.array([GLYPHS.index(c) for c in chars])[rng.integers(0, len(chars), n)]


def build_scene():
    rng = np.random.default_rng(2026)
    parts = {k: [] for k in ("pos", "col", "gl", "big", "born", "sw", "tw")}

    def add(p, c, chars, born, swirl=0.0, tw=0.0, big=0):
        n = len(p)
        parts["pos"].append(p)
        parts["col"].append(np.broadcast_to(c, (n, 3)).astype(float))
        parts["gl"].append(pick(rng, chars, n))
        parts["big"].append(np.broadcast_to(big, n).astype(int))
        parts["born"].append(np.broadcast_to(born, n).astype(float))
        parts["sw"].append(np.broadcast_to(swirl, n).astype(float))
        parts["tw"].append(np.broadcast_to(tw, n).astype(float))

    # Dallar: her katın ucu sık ve kırağılı, altı boş
    n = 9000
    tier = np.floor(rng.random(n) ** 0.65 * TIERS)
    frac = rng.beta(2.6, 1.15, n)
    u = (tier + frac) / TIERS
    ang = rng.random(n) * 2 * math.pi
    depth = 1 - rng.random(n) ** 2.4 * 0.65
    r = cone_radius(u, frac) * depth
    y = Y_TOP + u * (Y_BOT - Y_TOP) + (depth - 0.75) * 20 + rng.normal(0, 2.5, n)
    p = np.stack([r * np.cos(ang), y, r * np.sin(ang)], 1)
    shades = np.array([[22, 74, 46], [34, 104, 62], [62, 138, 86], [112, 172, 124]])
    c = shades[rng.choice(4, n, p=[0.3, 0.36, 0.24, 0.1])]
    frost = (frac > 0.82) & (depth > 0.86) & (rng.random(n) < 0.3 + 0.35 * u)
    c[frost] = np.array([188, 218, 204])
    add(p, c, "pinefreshspruce", GROW_START + spiral(u, ang) * GROW_TIME + rng.random(n) * 0.08)

    # Altın ve kırmızı şeritler: yukarıdan aşağıya sarılarak açılır
    for colour, chars, turns, phase, start in (
            ((245, 200, 66), "goldwarmglow", 7.0, 0.0, 8.6),
            ((222, 36, 46), "merryjoy", 6.0, 2.6, 8.9)):
        m = 1100
        t = np.linspace(0, 1, m)
        a = t * turns * 2 * math.pi + phase
        u = 0.07 + 0.87 * t
        r = R_MAX * (0.07 + 0.93 * u ** 0.92) * 1.04 + rng.normal(0, 2, m)
        y = Y_TOP + u * (Y_BOT - Y_TOP) + rng.uniform(-6.5, 6.5, m)
        p = np.stack([r * np.cos(a), y, r * np.sin(a)], 1)
        c = np.array(colour) * rng.uniform(0.75, 1.15, (m, 1))
        add(p, c, chars, start + t * 2.2, tw=0.2, big=(rng.random(m) < 0.25))

    # Süs topları: öne bakan yüze yayılır, çoğu mavi
    balls = [(70, 140, 245), (70, 140, 245), (222, 52, 60), (70, 140, 245), (232, 196, 100)]
    for i in range(17):
        u = 0.2 + 0.72 * i / 16
        a = math.pi * (0.18 + 0.64 * ((i * 0.618 + 0.1) % 1.0))
        r = cone_radius(u, 0.9) * 1.04
        centre = np.array([r * math.cos(a), Y_TOP + u * (Y_BOT - Y_TOP), r * math.sin(a) + 6])
        d = rng.normal(0, 1, (75, 3))
        d /= np.linalg.norm(d, axis=1, keepdims=True)
        light = np.clip(0.75 + 0.7 * (-d[:, 1] * 0.6 - d[:, 0] * 0.4), 0.3, 1.6)[:, None]
        add(centre + d * (13 + 7 * u), np.clip(np.array(balls[i % 5]) * light, 0, 255), "o0@",
            9.4 + u * 2.0, tw=0.1)

    # Kar örtüsü (zemin)
    m = 4600
    rr = np.sqrt(rng.random(m)) * 440
    a = rng.random(m) * 2 * math.pi
    y = Y_BOT + 62 + rng.normal(0, 7, m) - 30 * np.exp(-(rr / 190) ** 2)
    p = np.stack([rr * np.cos(a), y, rr * np.sin(a)], 1)
    c = np.array([[176, 186, 228], [150, 140, 200], [240, 242, 250]])[rng.integers(0, 3, m)]
    add(p, c * rng.uniform(0.55, 1.0, (m, 1)), "*.+:", 5.7 + rr / 410 * 0.7, tw=0.2)

    scene = {k: np.concatenate(v) for k, v in parts.items()}

    # Ağacın üzerinde dönen küçük kelimeler
    words = ["glow", "gold", "merry", "warm"]
    m = 90
    u = 0.12 + 0.85 * rng.random(m)
    a = rng.random(m) * 2 * math.pi
    r = cone_radius(u) * 1.08
    scene["labels"] = [(words[i % 4], r[i], a[i], Y_TOP + u[i] * (Y_BOT - Y_TOP),
                        float(GROW_START + spiral(u[i], a[i]) * GROW_TIME) + 0.8) for i in range(m)]
    return scene


def build_atlas():
    """Her karakterin piksel konumları ve parlaklıkları."""
    atlas = []
    for px in SIZES:
        try:
            f = ImageFont.truetype(MENLO, px, index=1)      # kalın Menlo
        except OSError:
            f = ImageFont.load_default(px)
        for ch in GLYPHS:
            im = Image.new("L", (px + 4, px + 6), 0)
            ImageDraw.Draw(im).text((2, 1), ch, font=f, fill=255)
            a = np.asarray(im)
            ys, xs = np.nonzero(a > 70)
            atlas.append((ys - (px + 6) // 2, xs - (px + 4) // 2,
                          np.minimum(a[ys, xs] / 200.0, 1.0)))
    return atlas


def build_star():
    """Tepedeki yıldız: parıltılı noktalardan."""
    rng = np.random.default_rng(7)
    pts = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        r = 68 if i % 2 == 0 else 29
        pts.append((r * math.cos(a) + 80, r * math.sin(a) + 80))
    mask = Image.new("L", (160, 160), 0)
    ImageDraw.Draw(mask).polygon(pts, fill=255)
    ys, xs = np.nonzero(np.array(mask))
    idx = rng.choice(len(xs), 1500, replace=False)
    c = np.array([[255, 236, 170], [228, 190, 90], [255, 255, 235], [180, 150, 80]])[rng.integers(0, 4, 1500)]
    return xs[idx] - 80.0, ys[idx] - 80.0, c.astype(float), rng.random(1500) * 6.28


def build_snow():
    rng = np.random.default_rng(11)
    n = 850
    return dict(x=rng.random(n) * W, y=rng.random(n) * TOP_H, v=rng.uniform(12, 55, n),
                ph=rng.random(n) * 6.28, s=rng.choice([1, 2, 3], n, p=[0.5, 0.38, 0.12]),
                a=rng.uniform(0.25, 0.9, n))


def build_words():
    rng = np.random.default_rng(3)
    words = ["gold", "wish", "snow", "joy", "merry", "star", "light", "glow"]
    n = 95
    return [(words[rng.integers(len(words))], rng.random() * W, rng.random() * TOP_H,
             rng.uniform(6, 22), rng.random() * 6.28) for _ in range(n)]


_CTX = {}


def init():
    _CTX.update(scene=build_scene(), atlas=build_atlas(), star=build_star(),
                snow=build_snow(), words=build_words())


def splat(buf, x, y, c, s):
    """Noktaları s x s kareler olarak tuvale bas (kar ve yıldız için)."""
    xi, yi = x.astype(int), y.astype(int)
    ok = (xi >= 0) & (xi < W - 5) & (yi >= 0) & (yi < TOP_H - 5)
    xi, yi, c, s = xi[ok], yi[ok], c[ok], s[ok]
    for size in np.unique(s):
        m = s == size
        for dx in range(int(size)):
            for dy in range(int(size)):
                buf[yi[m] + dy, xi[m] + dx] = c[m]


def stamp(buf, x, y, c, glyph):
    """Her noktaya kendi ASCII karakterini bas."""
    xi, yi = x.astype(int), y.astype(int)
    ok = (xi >= 10) & (xi < W - 10) & (yi >= 12) & (yi < TOP_H - 12)
    xi, yi, c, glyph = xi[ok], yi[ok], c[ok], glyph[ok]
    for g in np.unique(glyph):
        m = glyph == g
        dy, dx, alpha = _CTX["atlas"][g]
        buf[yi[m][:, None] + dy, xi[m][:, None] + dx] = c[m][:, None, :] * alpha[None, :, None]


def zoom(X, Y, k):
    return W / 2 + (X - W / 2) * k, OFF + 650 + (Y - OFF - 650) * k


ISIMLER = ["ali", "ayşe", "can", "deniz", "ece", "mert", "selin", "zeynep"]   # kendi isimlerini yaz


def draw_names(t):
    """Arka planda sağa sola uçuşup geçen isimler (ağacın arkasında kalır)."""
    img = Image.new("RGB", (W, TOP_H), (0, 0, 0))
    d = ImageDraw.Draw(img)
    lanes = [70, 190, 310, 110, 230, 150, 270, 345]           # hepsi yıldızın üstünde       # her isme ayrı satır
    colours = [(245, 220, 150), (232, 228, 215), (240, 200, 140), (215, 225, 180)]
    span = W + 320
    for i, name in enumerate(ISIMLER):
        direction = 1 if i % 2 == 0 else -1
        speed = 32 + 7 * (i % 4)
        x = (170 + i * 397 + direction * speed * t) % span - 160
        y = lanes[i % len(lanes)] + 8 * math.sin(t * 0.6 + i * 1.7)
        f = font(30 + 3 * (i % 3))
        alpha = 0.42 + 0.08 * math.sin(t * 0.9 + i * 2.1)     # hafifçe nefes alan saydamlık
        d.text((x, y), name, font=f, anchor="mm",
               fill=tuple(int(v * alpha) for v in colours[i % 4]))
    return np.array(img, np.float32)


def draw_gifts(buf, t):
    """Ağacın önünde, aynı hizada duran düzenli hediye paketleri."""
    # (merkez x, genişlik, yükseklik, gövde, kurdele, belirme anı)
    boxes = [(-258, 108, 90, (205, 204, 214), (214, 38, 50), 6.3),
             (-92, 132, 126, (192, 30, 42), (245, 202, 90), 6.6),
             (84, 132, 108, (30, 122, 74), (220, 46, 52), 6.9),
             (254, 108, 126, (44, 76, 178), (232, 200, 100), 7.2)]
    step, depth, floor = 9, 22, OFF + 1030
    body_glyph, ribbon_glyph = GLYPHS.index("#"), GLYPHS.index("@")
    for cx, w, h, body, ribbon, born in boxes:
        k = float(smooth((t - born) / 0.6))
        if k <= 0:
            continue
        left, bottom = W / 2 + cx - w / 2, floor + (1 - k) * 30
        top = bottom - h
        pts, cols, glyphs = [], [], []

        def put(x, y, is_ribbon, shade):
            pts.append((x, y))
            cols.append(np.clip(np.array(ribbon if is_ribbon else body) * shade * k, 0, 255))
            glyphs.append(ribbon_glyph if is_ribbon else body_glyph)

        nx, ny, nd = w // step, h // step, depth // 7
        mid_x, mid_y = (nx - 1) / 2, (ny - 1) / 2
        for ix in range(nx):                                   # ön yüz
            for iy in range(ny):
                put(left + ix * step + 4, top + iy * step + 5,
                    abs(ix - mid_x) <= 1 or abs(iy - mid_y) <= 0.5, 0.95)
        for j in range(1, nd + 1):                             # üst ve sağ yüz
            off = j * 7
            for ix in range(nx):
                put(left + ix * step + 4 + off, top - off + 2, abs(ix - mid_x) <= 1, 1.2)
            for iy in range(ny):
                put(left + w + off - 2, top + iy * step + 5 - off, abs(iy - mid_y) <= 0.5, 0.55)
        knot_x, knot_y = W / 2 + cx + 10, top - depth / 2 - 2
        for a in np.linspace(0, 2 * math.pi, 22, endpoint=False):     # fiyonk
            for side in (-1, 1):
                put(knot_x + side * (20 + 18 * math.cos(a)), knot_y - 14 + 11 * math.sin(a) - side * 0, True, 1.15)
        put(knot_x, knot_y - 6, True, 1.3)

        xy = np.array(pts)
        X, Y = zoom(xy[:, 0], xy[:, 1], _CTX["zoom"])
        # arkadaki dallar kutunun içinden görünmesin
        cover = Image.new("L", (W, TOP_H), 0)
        corners = [(left, bottom), (left, top), (left + depth, top - depth), (left + w + depth, top - depth),
                   (left + w + depth, bottom - depth), (left + w, bottom)]
        ImageDraw.Draw(cover).polygon([zoom(x, y, _CTX["zoom"]) for x, y in corners], fill=255)
        buf[np.asarray(cover) > 0] *= 1 - 0.92 * k
        stamp(buf, X, Y, np.array(cols), np.array(glyphs))


def project(x, y, z):
    persp = 1500 / (1500 - z * 0.8)
    return zoom(W / 2 + x * persp, OFF + 600 + (y - 600) * persp + z * 0.13, _CTX.get("zoom", 1.0))


def render(t):
    _CTX["zoom"] = 1.08 - 0.12 * float(smooth((t - 14.8) / 2.4))
    sc = _CTX["scene"]
    pos, born = sc["pos"], sc["born"]
    buf = draw_names(t)

    # kar
    sn = _CTX["snow"]
    sx = sn["x"] + 14 * np.sin(t * 0.8 + sn["ph"])
    sy = (sn["y"] + sn["v"] * t) % TOP_H
    splat(buf, sx, sy, 235 * sn["a"][:, None] * np.ones(3), sn["s"])

    # ağaç: her karakter eksenin etrafında dönerek yerine oturur
    age = t - born
    vis = np.nonzero(age > 0)[0]
    left = 1 - smooth(age[vis] / SWIRL_TIME)         # 1: yeni çıktı, 0: yerinde
    swirl = np.where(sc["sw"][vis] > 0, left, 0)
    px, py, pz = pos[vis].T
    a = t * SPIN - swirl * sc["sw"][vis]
    grow = 1 + swirl * 0.45
    ca, sa = np.cos(a), np.sin(a)
    x = (px * ca - pz * sa) * grow
    z = (px * sa + pz * ca) * grow
    X, Y = project(x, py - swirl * 55, z)
    shade = 0.6 + 0.4 * np.clip((z + R_MAX) / (2 * R_MAX), 0, 1)
    blink = 1 + sc["tw"][vis] * np.sin(t * 5 + born[vis] * 17)
    head = np.clip(1 - age[vis] / 0.5, 0, 1)         # yeni gelen uç parlar
    c = sc["col"][vis] * (shade * blink)[:, None] + head[:, None] * np.array([150, 130, 60])
    wave = Y_TOP + (t - 11.6) / 1.6 * (Y_BOT - Y_TOP)
    c = c + (95 * np.exp(-((py - wave) / 60) ** 2))[:, None]
    c = np.clip(c * smooth(age[vis] / 0.25)[:, None], 0, 255)
    glyph = sc["gl"][vis] + sc["big"][vis] * len(GLYPHS)
    order = np.argsort(z)
    for part in np.array_split(order, 8):            # arkadan öne 8 katman
        stamp(buf, X[part], Y[part], c[part], glyph[part])

    draw_gifts(buf, t)

    # oluşan ucu izleyen, ağacın etrafında dönen ışık kuyruğu
    f = (t - GROW_START) / GROW_TIME
    if f > 0:
        k = np.arange(620)
        u = f - k * 0.0003                           # kuyruk: yarım turdan biraz fazla
        keep = (u > 0.01) & (u <= 1)
        k, u = k[keep], u[keep]
        a = u * TURNS * 2 * math.pi + t * SPIN
        r = R_MAX * (0.06 + 0.94 * u ** 0.92) * 1.2 + 24    # süslerin dışından döner
        X, Y = project(r * np.cos(a), Y_TOP + u * (Y_BOT - Y_TOP) + 7 * np.sin(k * 1.7) * (1 - k / 700), r * np.sin(a))
        behind = np.where(np.sin(a) < 0, 0.3, 1.0)   # ağacın arkasındayken sönük
        fade = ((1 - k / 620) ** 0.7 * behind)[:, None]
        lit = fade[:, 0] > 0.3                       # soluk kısımları hiç çizme
        stamp(buf, X[lit], Y[lit], (np.array([255, 226, 130]) * fade)[lit],
              (np.array([GLYPHS.index(ch) for ch in "*+o."])[k % 4] + len(GLYPHS) * (k < 260))[lit])

    # yıldız: beyaz merkez, altın kenar
    stx, sty, stc, sph = _CTX["star"]
    glint = 0.85 + 0.35 * np.sin(t * 6 + sph)
    centre = np.clip(1 - np.hypot(stx, sty) / 48, 0, 1)[:, None]
    colour = np.array([215, 172, 72]) * (1 - centre) + np.array([255, 255, 245]) * centre
    facet = np.where(np.sin(5 * (np.arctan2(sty, stx) + math.pi / 2)) > 0, 1.15, 0.68)
    colour = np.clip(colour * (glint * facet)[:, None], 0, 255)
    X, Y = zoom(W / 2 + stx * 1.08, OFF + Y_TOP - 45 + sty * 1.08, _CTX["zoom"])
    splat(buf, X, Y, colour * 0.45, np.full(len(stx), 3))
    letters = np.array([GLYPHS.index(ch) for ch in "*+o."])
    stamp(buf, X[::3], Y[::3], colour[::3], letters[np.arange(len(stx[::3])) % 4])

    # ışıma (bloom)
    img = Image.fromarray(np.clip(buf, 0, 255).astype(np.uint8))
    bright = Image.fromarray(np.clip((buf - 90) * 1.4, 0, 255).astype(np.uint8))
    glow = np.asarray(bright.resize((W // 4, TOP_H // 4)).filter(ImageFilter.GaussianBlur(5))
                      .resize((W, TOP_H), Image.BILINEAR), np.float32)
    img = Image.fromarray(np.clip(np.asarray(img, np.float32) + glow * 0.8, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(img)

    # başlangıç: yıldızın çevresinde dağılıp toplanan altın kelimeler
    if t < 1.9:
        rng = np.random.default_rng(5)
        f = font(15)
        spread = math.sin(min(t / 1.8, 1) * math.pi) ** 0.6
        fade = float(smooth((1.9 - t) / 0.7))
        for i in range(90):
            a, rad = rng.random() * 6.28, rng.uniform(25, 150)
            k = fade * rng.uniform(0.4, 1.0)
            d.text((W / 2 + math.cos(a + t) * rad * spread,
                    OFF + Y_TOP - 45 + math.sin(a + t) * rad * 0.7 * spread),
                   ("gold", "light", "glow", "star")[i % 4], font=f, anchor="mm",
                   fill=(int(245 * k), int(220 * k), int(130 * k)))

    # ışığın ucundaki altın kelimeler (ağacın etrafında döner)
    f = (t - GROW_START) / GROW_TIME
    if f > 0:
        ft = font(17)
        for i in range(16):
            u = f - i * 0.011
            if 0.02 < u <= 1:
                a = u * TURNS * 2 * math.pi
                r = R_MAX * (0.06 + 0.94 * u ** 0.92) * 1.2 + 24 + 14 * math.sin(i * 2.3)
                if math.sin(a) > -0.2:
                    X, Y = project(r * math.cos(a), Y_TOP + u * (Y_BOT - Y_TOP) + 11 * math.sin(i * 4.1),
                                   r * math.sin(a))
                    k = 1 - i / 18
                    d.text((X, Y), ("light", "gold")[i % 2], font=ft, anchor="mm",
                           fill=(int(250 * k), int(225 * k), int(130 * k)))

    # ağacın üzerindeki kelimeler (süslemeyle birlikte belirir)
    f = font(16)
    for word, r, a0, y, b in sc["labels"]:
        z = r * math.sin(a0)
        k = float(smooth((t - 8.8 - (y - Y_TOP) / (Y_BOT - Y_TOP) * 2.2) / 0.6))
        if k > 0 and z > 0:
            k *= float(smooth(z / 70)) * (0.75 + 0.25 * math.sin(t * 3 + a0 * 7))
            X, Y = project(r * math.cos(a0), y, z)
            d.text((X, Y), word, font=f, anchor="mm",
                   fill=(int(240 * k), int(228 * k), int(160 * k)))

    # uçuşan küçük kelimeler
    f = font(14)
    for word, wx, wy, v, ph in _CTX["words"]:
        k = 0.5 + 0.5 * math.sin(t * 1.4 + ph)
        g = int(40 + 80 * k)
        d.text((wx, (wy + v * t) % TOP_H), word, font=f, fill=(g, int(g * 0.9), int(g * 0.6)))

    # kapanış yazısı
    k = float(smooth((t - 14.8) / 1.5))
    if k > 0:
        gold = tuple(int(v * k) for v in (232, 200, 128))
        big, gap, y = font(42), 16, OFF + 1105
        total = sum(big.getlength(ch) + gap for ch in YAZI) - gap
        cx = (W - total) / 2
        for ch in YAZI:
            d.text((cx, y), ch, font=big, fill=gold)
            cx += big.getlength(ch) + gap
        half, ly = 320 * k, y + 72
        d.line([(W / 2 - half, ly), (W / 2 + half, ly)], fill=tuple(v * 2 // 3 for v in gold), width=2)
        d.polygon([(W / 2, ly - 11), (W / 2 + 4, ly), (W / 2, ly + 11), (W / 2 - 4, ly)], fill=gold)
        d.line([(W / 2 - 14, ly), (W / 2 + 14, ly)], fill=(255, 240, 200), width=2)
        d.text((W / 2, ly + 36), YIL, font=font(22), fill=tuple(int(v * k) for v in (150, 150, 160)), anchor="mm")

    if IMZA:
        d.text((W / 2, H - 150), IMZA, font=font(28), fill=(150, 150, 160), anchor="mm")
    return img


def render_bytes(i):
    return render(i / FPS).tobytes()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--kare", type=float, help="tek kare: saniye")
    args = ap.parse_args()

    if args.kare is not None:
        init()
        render(args.kare).save("kare.png")
        print("kare.png yazıldı")
        return

    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-c:v", "libx264", "-crf", "20", "-preset", "medium", "-pix_fmt", "yuv420p",
           "-movflags", "+faststart", CIKTI]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    total = int(SURE * FPS)
    with mp.Pool(max(1, mp.cpu_count() - 2), initializer=init) as pool:
        for i, data in enumerate(pool.imap(render_bytes, range(total), chunksize=2)):
            proc.stdin.write(data)
            if (i + 1) % 60 == 0:
                print(f"{i + 1}/{total} kare", flush=True)
    proc.stdin.close()
    if proc.wait() != 0:
        raise SystemExit("ffmpeg hata verdi")
    print("Hazır:", CIKTI)


if __name__ == "__main__":
    main()
