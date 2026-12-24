"""App 圖示的 3D 算圖：STM 探針停在表面原子上方。
執行：pip install numpy pillow && python3 icons/render.py [輸出資料夾]"""
import os, sys
import numpy as np
from PIL import Image, ImageFilter

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))
N, SS = 512, 3
W = N * SS
v = lambda *a: np.array(a, np.float32)
unit = lambda a: a / np.linalg.norm(a, axis=-1, keepdims=True)
dot = lambda a, b: (a * b).sum(-1, keepdims=True)

# ---- 場景 ----
R = .54
atoms, colors = [], []
for row in range(-3, 8):
    for n in range(-7, 8):
        x, z = n + (row % 2) * .5, row * .866
        atoms.append((x, 0, z))
        t = np.clip((z + 1.8) / 5, 0, 1)                      # 前排青、後排紫
        colors.append(v(.02, .50, .80) * (1 - t) + v(.24, .12, .85) * t)
atoms, colors = np.array(atoms, np.float32), np.array(colors, np.float32)
target = int(np.argmin((atoms ** 2).sum(1)))
colors[target] = v(1., .10, .38)
APEX, K = v(0, .93, 0), np.tan(np.radians(21))                # 圓錐探針
SPARK = v(0, .74, 0)
EYE, LOOK, FOV = v(0, 2.05, -4.7), v(0, .78, 0), 33
KEY = unit(v(-.6, .9, -.65))

def hit(o, d):
    """最近交點：回傳 t、種類（-1 無、0.. 原子、1000 探針）"""
    t = np.full(len(o), 1e9, np.float32); k = np.full(len(o), -1)
    for i, c in enumerate(atoms):
        oc = o - c; b = (oc * d).sum(1); q = b * b - (oc * oc).sum(1) + R * R
        s = -b - np.sqrt(np.maximum(q, 0)); m = (q > 0) & (s > 1e-3) & (s < t)
        t[m] = s[m]; k[m] = i
    oc = o - APEX; k2 = K * K
    a = d[:, 0]**2 + d[:, 2]**2 - k2 * d[:, 1]**2
    b = oc[:, 0]*d[:, 0] + oc[:, 2]*d[:, 2] - k2 * oc[:, 1]*d[:, 1]
    c = oc[:, 0]**2 + oc[:, 2]**2 - k2 * oc[:, 1]**2
    q = np.sqrt(np.maximum(b*b - a*c, 0)); ok = b*b - a*c > 0
    a = np.where(np.abs(a) < 1e-6, 1e-6, a)
    for s in ((-b - q) / a, (-b + q) / a):
        m = ok & (s > 1e-3) & (s < t) & (oc[:, 1] + s * d[:, 1] > 0)
        t[m] = s[m]; k[m] = 1000
    return t, k

def sky(d):
    y = d[:, 1:2]
    c = v(.010, .028, .075) + v(.02, .09, .20) * np.exp(-(y / .35) ** 2)
    c = c + v(.55, .95, 1.2) * np.exp(-((d[:, 0:1] + .75) / .13) ** 2) * (y > -.1)   # 左側柔光箱
    return c + v(.75, .25, 1.1) * np.exp(-((d[:, 0:1] - .85) / .10) ** 2) * (y > -.1)  # 右側紫光

def shade(o, d, depth):
    col = sky(d) if depth else np.tile(v(.008, .022, .06), (len(d), 1))
    t, k = hit(o, d); m = k >= 0
    if not m.any(): return col
    p = o[m] + d[m] * t[m, None]; kk = k[m]; dd = d[m]; tip = kk == 1000
    n = np.empty_like(p); n[~tip] = (p[~tip] - atoms[kk[~tip]]) / R
    q = p[tip] - APEX; n[tip] = unit(np.stack([q[:, 0], -K * K * q[:, 1], q[:, 2]], 1))
    n = np.where(dot(n, dd) > 0, -n, n)
    base = np.empty_like(p); base[~tip] = colors[kk[~tip]]; base[tip] = v(.22, .46, .70)
    sh = hit(p + n * 2e-3, np.tile(KEY, (len(p), 1)))[1]
    lit = ((sh < 0) | (sh == 1000))[:, None]                            # 探針不投影，畫面較乾淨
    L = SPARK - p; r2 = dot(L, L); L = L / np.sqrt(r2)
    ao = np.where(tip[:, None], 1, np.clip(.25 + .75 * (p[:, 1:2] + .3) / .8, .12, 1))
    c = base * ao * (.03 + .42 * lit * np.maximum(dot(n, KEY), 0))
    c += base * ao * v(.55, .3, 1.) * .22 * np.maximum(dot(n, unit(v(.9, .35, .5))), 0)
    c += (base * .6 + .10) * v(1., .22, .48) * np.maximum(dot(n, L), 0) * .30 / (r2 + .06)
    h = unit(KEY - dd); c += lit * .55 * np.maximum(dot(n, h), 0) ** 160
    c[kk == target] += v(.30, .01, .08)
    fres = (1 - np.maximum(-dot(n, dd), 0)) ** 3
    c += fres * ao * np.where(tip[:, None], v(.15, 1.1, 1.4), base * 1.5 + .03)
    if tip.any():                                                       # 探針上的發光環
        y = p[:, 1:2] - APEX[1]
        for y0 in (.38, .80, 1.22):
            c += tip[:, None] * v(.10, 1.5, 1.9) * np.exp(-((y - y0) / .024) ** 2)
    if depth < 2:
        r = dd - 2 * dot(dd, n) * n
        c += shade(p + n * 2e-3, r, depth + 1) * np.where(tip[:, None], .10, .45 * fres)
    fog = np.clip((p[:, 2:3] - .9) / 3.6, 0, 1) if depth == 0 else 0
    col[m] = c * (1 - fog) + v(.012, .035, .09) * fog
    return col

f = unit(LOOK - EYE); right = unit(np.cross(v(0, 1, 0), f)); up = np.cross(f, right)
g = ((np.arange(W, dtype=np.float32) + .5) / W * 2 - 1) * np.tan(np.radians(FOV / 2))
img = np.empty((W, W, 3), np.float32)
for y0 in range(0, W, 128):
    ys = -g[y0:y0 + 128]; X, Y = np.meshgrid(g, ys)
    d = unit(f + X[..., None] * right + Y[..., None] * up).reshape(-1, 3).astype(np.float32)
    img[y0:y0 + 128] = shade(np.tile(EYE, (len(d), 1)), d, 0).reshape(len(ys), W, 3)
img = img.reshape(N, SS, N, SS, 3).mean((1, 3))

# ---- 穿隧電流的光點與整體泛光 ----
def project(p):
    q = p - EYE; s = N / 2 / np.tan(np.radians(FOV / 2)) / (q @ f)
    return N / 2 + (q @ right) * s, N / 2 - (q @ up) * s
sx, sy = project(SPARK); yy, xx = np.mgrid[:N, :N] + .5
r = np.hypot(xx - sx, yy - sy)[..., None]
img += v(1.6, 1.3, 1.5) * np.exp(-(r / 9) ** 2) + v(1., .2, .5) * (.55 * np.exp(-(r / 26) ** 2) + .22 * np.exp(-(r / 75) ** 2))
br = Image.fromarray((np.clip(img - .55, 0, 1) * 255).astype(np.uint8))
for rad, a in ((5, .45), (18, .5)):
    img += a * np.asarray(br.filter(ImageFilter.GaussianBlur(rad)), np.float32) / 255
img = 1 - np.exp(-1.9 * img)
im = Image.fromarray((np.clip(img, 0, 1) ** (1 / 1.35) * 255).astype(np.uint8))
for name, z in (('icon-512', 512), ('icon-maskable-512', 512), ('icon-192', 192), ('apple-touch-icon', 180)):
    im.resize((z, z), Image.LANCZOS).save(os.path.join(OUT, name + '.png'))
