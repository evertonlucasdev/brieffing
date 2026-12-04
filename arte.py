#!/usr/bin/env python3
"""Renderiza o ceu, o sol e os planetas em img/ (arte original, procedural).
So precisa rodar quando a arte mudar. Requer numpy e Pillow."""
from pathlib import Path
import numpy as np
from PIL import Image

SAIDA = Path(__file__).resolve().parent / "img"
RNG = np.random.default_rng(11)
GRADE = RNG.random((64, 64, 64)).astype(np.float32)


def ruido(x, y, z):
    xi, yi, zi = (np.floor(v).astype(np.int32) for v in (x, y, z))
    fx, fy, fz = ((v - i).astype(np.float32) for v, i in ((x, xi), (y, yi), (z, zi)))
    fx, fy, fz = (f * f * (3 - 2 * f) for f in (fx, fy, fz))
    def g(a, b, c):
        return GRADE[(xi + a) & 63, (yi + b) & 63, (zi + c) & 63]
    def mix(a, b, t):
        return a + (b - a) * t
    return mix(mix(mix(g(0, 0, 0), g(1, 0, 0), fx), mix(g(0, 1, 0), g(1, 1, 0), fx), fy),
               mix(mix(g(0, 0, 1), g(1, 0, 1), fx), mix(g(0, 1, 1), g(1, 1, 1), fx), fy), fz)


def fbm(x, y, z, oitavas=6, ganho=.55):
    total, amp, soma, f = 0, 1, 0, 1
    for k in range(oitavas):
        total = total + amp * ruido(x * f + 7.3 * k, y * f + 3.1 * k, z * f + 5.7 * k)
        soma += amp
        amp *= ganho
        f *= 2.03
    return total / soma


def passo(a, b, v):
    t = np.clip((v - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def rampa(v, pontos):
    pos = [p for p, _ in pontos]
    return np.stack([np.interp(v, pos, [c[i] for _, c in pontos]) for i in range(3)], -1)


def mistura(base, cor, t):
    return base + (np.array(cor) - base) * t[..., None]


def crateras(cor, x, y, z, n, rmin, rmax, forca):
    for _ in range(n):
        c = RNG.normal(size=3)
        c /= np.linalg.norm(c)
        r = rmin + (rmax - rmin) * RNG.random() ** 3
        d = np.arccos(np.clip(x * c[0] + y * c[1] + z * c[2], -1, 1)) / r
        fundo = np.where(d < 1, (1 - d ** 2), 0)
        borda = np.exp(-((d - 1) / .16) ** 2)
        lado = np.clip(((x - c[0]) + (y - c[1])) / (r * 1.4), -1, 1)
        cor = cor * (1 + forca * (borda * (.55 - lado * .6) + fundo * (lado * .45 - .22)))[..., None]
    return cor


def esfera(tipo, tam=420):
    s = tam * 2
    eixo = (np.arange(s) + .5) / s * 2 - 1
    px, py = np.meshgrid(eixo, eixo)
    r2 = px ** 2 + py ** 2
    nz = np.sqrt(np.clip(1 - r2, 0, 1))
    inc = .32
    x, y, z = px, py * np.cos(inc) - nz * np.sin(inc), py * np.sin(inc) + nz * np.cos(inc)
    atm, forca = (0, 0, 0), 0
    if tipo == "rochoso":
        h = fbm(x * 3, y * 3, z * 3, 7, .62)
        cor = rampa(h, [(.3, (62, 58, 55)), (.5, (128, 122, 115)), (.72, (188, 180, 170))])
        cor = crateras(cor, x, y, z, 260, .018, .2, .42)
    elif tipo == "nublado":
        w = fbm(x * 2, y * 2, z * 2, 5)
        v = fbm(x * 1.5 + w * 2.4, y * 6 + w * 3, z * 1.5, 7, .6)
        cor = rampa(v, [(.3, (160, 112, 62)), (.46, (205, 165, 105)), (.58, (232, 206, 152)), (.72, (248, 234, 198))])
        atm, forca = (255, 224, 170), .8
    elif tipo == "oceano":
        w = fbm(x * 2.2, y * 2.2, z * 2.2, 4)
        h = fbm(x * 1.9 + w, y * 1.9 + w, z * 1.9 + w, 8, .6)
        mar = rampa(h, [(.3, (5, 18, 48)), (.5, (10, 46, 92)), (.535, (30, 92, 124))])
        det = fbm(x * 7, y * 7, z * 7, 5)
        terra = rampa((h - .535) * 5 + (det - .5) * 1.3, [(-.4, (52, 74, 40)), (.15, (96, 98, 54)), (.5, (148, 122, 80)), (1, (112, 96, 82))])
        cor = np.where((h > .535)[..., None], terra, mar)
        cor = mistura(cor, (232, 238, 244), passo(.74, .86, np.abs(y) + (det - .5) * .35))
        n = fbm(x * 3 + w * 3.5, y * 6.5 + w * 2, z * 3, 7, .62)
        cor = mistura(cor, (246, 248, 252), passo(.5, .72, n) * .94)
        atm, forca = (90, 165, 255), 1.15
    elif tipo == "deserto":
        h = fbm(x * 2.4, y * 2.4, z * 2.4, 8, .62)
        cor = rampa(h, [(.32, (82, 38, 26)), (.45, (136, 64, 37)), (.57, (188, 102, 57)), (.72, (214, 142, 90))])
        cor = crateras(cor, x, y, z, 90, .02, .13, .24)
        cor = mistura(cor, (238, 232, 226), passo(.86, .92, -y + (fbm(x * 9, y * 9, z * 9, 4) - .5) * .2))
        atm, forca = (235, 150, 110), .55
    elif tipo in ("gigante", "gelo"):
        w = fbm(x * 3, y * 8, z * 3, 6, .6) - .5
        lat = y + w * (.16 if tipo == "gigante" else .07)
        v = fbm(lat * 7.5, lat * 0 + 2.5, lat * 0 + 8.5, 5, .68) + (fbm(x * 6 + w * 9, y * 24, z * 6, 5) - .5) * (.24 if tipo == "gigante" else .08)
        if tipo == "gigante":
            cor = rampa(v, [(.3, (110, 72, 54)), (.41, (168, 118, 84)), (.5, (222, 200, 170)), (.57, (190, 148, 112)), (.68, (238, 226, 204))])
            d = np.sqrt(((px - .34) / .2) ** 2 + ((py - .36) / .12) ** 2) + w * .9
            cor = mistura(cor, (166, 76, 52), passo(1.15, .65, d) * .92)
            atm, forca = (225, 200, 170), .45
        else:
            cor = rampa(v, [(.32, (24, 48, 118)), (.5, (44, 88, 170)), (.68, (86, 140, 208))])
            cor = mistura(cor, (214, 232, 250), passo(.66, .8, fbm(x * 3, y * 17, z * 3, 5)) * .7)
            atm, forca = (110, 180, 255), .85
    else:  # sol
        g = fbm(x * 17, y * 17, z * 17, 5, .65)
        m = fbm(x * 3, y * 3, z * 3, 5)
        cor = rampa(g * .7 + m * .3, [(.34, (214, 90, 12)), (.48, (250, 154, 28)), (.58, (255, 202, 72)), (.68, (255, 240, 170))])
    if tipo == "sol":
        cor = cor * (.72 + .36 * nz ** .6)[..., None] + np.array((60, 10, 0)) * ((1 - nz) ** 2)[..., None]
    else:
        cor = cor * (.42 + .62 * nz ** .55)[..., None]
        borda = ((1 - nz) ** 2.6)[..., None] * forca
        cor = cor + (np.array(atm) - cor) * np.clip(borda, 0, 1)
    alfa = np.clip((1 - np.sqrt(r2)) * s / 2, 0, 1) * 255
    img = Image.fromarray(np.dstack([np.clip(cor, 0, 255), alfa]).astype(np.uint8), "RGBA")
    img.resize((tam, tam), Image.LANCZOS).quantize(255, method=Image.FASTOCTREE, dither=Image.FLOYDSTEINBERG).save(SAIDA / f"{tipo}.png", optimize=True)


def ceu(w=2400, h=1500):
    x, y = np.meshgrid(np.arange(w) / h, np.arange(h) / h)
    o = x * 0
    torce = fbm(x * 2, y * 2, o + 1, 5) - .5
    d = (y - (.92 - .52 * x) + torce * .28)
    faixa = np.exp(-(d / .2) ** 2)
    nuvem = fbm(x * 5 + torce * 3, y * 5, o + 4, 8, .62)
    poeira = passo(.47, .68, fbm(x * 7 + torce * 6, y * 9 + torce * 4, o + 9, 8, .64)) * np.exp(-((d - .015) / .11) ** 2)
    cor = np.zeros((h, w, 3)) + (4, 6, 12)
    luz = faixa * passo(.25, .8, nuvem)
    cor += rampa(x / x.max(), [(0, (44, 54, 82)), (.45, (92, 82, 82)), (.7, (112, 90, 74)), (1, (44, 52, 78))]) * (luz * 1.05)[..., None]
    for cx, cy, rr, tom in ((.18, .22, .42, (30, 54, 92)), (1.38, .82, .5, (66, 30, 58)), (1.02, .3, .3, (14, 56, 62))):
        m = np.exp(-(((x - cx) ** 2 + (y - cy) ** 2) / rr ** 2) * 2) * passo(.38, .78, fbm(x * 4 + cx * 9, y * 4, o + cy * 7, 7, .6))
        cor += np.array(tom) * (m * .9)[..., None]
    cor *= (1 - poeira * .72)[..., None]
    cor += (fbm(x * 40, y * 40, o + 2, 3) - .5)[..., None] * 5
    def estrelas(n, bmin, bmax, exp, na_faixa=False):
        xs, ys = RNG.integers(2, w - 2, n), RNG.integers(2, h - 2, n)
        if na_faixa:
            ys = np.clip(((.92 - .52 * xs / h + RNG.normal(0, .13, n)) * h).astype(int), 2, h - 3)
        b = bmin + (bmax - bmin) * RNG.random(n) ** exp
        tons = np.array([(170, 195, 255), (255, 255, 255), (255, 232, 200), (255, 204, 160)])[RNG.choice(4, n, p=(.22, .48, .2, .1))]
        for dx, dy, k in ((0, 0, 1),):
            np.add.at(cor, (ys + dy, xs + dx), tons * (b * k)[:, None])
        return xs, ys, b, tons
    estrelas(9000, .05, .5, 3)
    estrelas(14000, .04, .38, 3, True)
    estrelas(900, .25, .9, 2)
    for xs, ys, b, t in zip(*estrelas(110, .5, 1, 1.5)):
        r = int(5 + 9 * b ** 3)
        x0, x1, y0, y1 = max(xs - r, 0), min(xs + r + 1, w), max(ys - r, 0), min(ys + r + 1, h)
        gx, gy = np.meshgrid(np.arange(x0, x1) - xs, np.arange(y0, y1) - ys)
        q = gx ** 2 + gy ** 2
        cor[y0:y1, x0:x1] += t * ((np.exp(-q / 1.6) + .16 * np.exp(-q / (r * 1.7))) * b)[..., None]
    Image.fromarray(np.clip(cor, 0, 255).astype(np.uint8)).save(SAIDA / "ceu.jpg", quality=84, optimize=True, progressive=True)


if __name__ == "__main__":
    SAIDA.mkdir(exist_ok=True)
    ceu()
    for t in ("sol", "rochoso", "nublado", "oceano", "deserto", "gigante", "gelo"):
        esfera(t)
