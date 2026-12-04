#!/usr/bin/env python3
"""Renderiza o ceu, o sol e os planetas em img/ (arte original, procedural).
So precisa rodar quando a arte mudar. Requer numpy e Pillow."""
from pathlib import Path
import numpy as np
from PIL import Image
from gerar import ACHATA, BARRA, BRACOS, GIRO, K, PASSO, R0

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
    elif tipo in ("jade", "violeta"):
        w = fbm(x * 2.5, y * 7, z * 2.5, 6, .6) - .5
        v = fbm((y + w * .13) * 6, y * 0 + 4.5, y * 0 + 1.5, 5, .66) + (fbm(x * 5 + w * 8, y * 20, z * 5, 5) - .5) * .18
        tons = ((22, 74, 70), (58, 128, 108), (150, 196, 164), (90, 156, 130), (196, 224, 196)) if tipo == "jade" else ((58, 38, 92), (104, 72, 148), (188, 156, 208), (130, 96, 172), (222, 200, 232))
        cor = rampa(v, list(zip((.3, .42, .52, .58, .7), tons)))
        atm, forca = ((150, 235, 200) if tipo == "jade" else (200, 165, 255)), .75
    elif tipo == "gelado":
        h = fbm(x * 3, y * 3, z * 3, 7, .6)
        cor = rampa(h, [(.32, (128, 158, 184)), (.5, (192, 212, 226)), (.7, (240, 246, 250))])
        fenda = np.abs(fbm(x * 4 + h * 2, y * 4, z * 4, 6, .6) - .5)
        cor = mistura(cor, (112, 98, 96), passo(.022, .002, fenda) * .8)
        cor = crateras(cor, x, y, z, 40, .02, .1, .16)
        atm, forca = (180, 215, 255), .5
    elif tipo == "vulcanico":
        h = fbm(x * 3.4, y * 3.4, z * 3.4, 7, .62)
        cor = rampa(h, [(.3, (26, 20, 22)), (.52, (62, 48, 46)), (.72, (104, 84, 74))])
        veio = np.abs(fbm(x * 3 + h * 2.5, y * 3 + h, z * 3, 6, .6) - .5)
        quente = passo(.45, .65, fbm(x * 2, y * 2, z * 2, 4))
        cor = mistura(cor, (255, 108, 20), passo(.03, .004, veio) * (.35 + .65 * quente))
        cor = mistura(cor, (255, 214, 110), passo(.008, .001, veio) * quente)
        atm, forca = (210, 96, 60), .5
    elif tipo == "arido":
        h = fbm(x * 2.6, y * 4, z * 2.6, 8, .62)
        cor = rampa(h, [(.32, (98, 76, 54)), (.48, (160, 128, 88)), (.6, (198, 170, 124)), (.74, (224, 204, 168))])
        cor = crateras(cor, x, y, z, 130, .015, .12, .28)
        atm, forca = (224, 200, 160), .35
    else:  # sois
        g = fbm(x * 17, y * 17, z * 17, 5, .65)
        m = fbm(x * 3, y * 3, z * 3, 5)
        cor = rampa(g * .7 + m * .3, [(.34, (214, 90, 12)), (.48, (250, 154, 28)), (.58, (255, 202, 72)), (.68, (255, 240, 170))])
    if tipo in ("sol_azul", "sol_vermelho"):
        brilho = np.clip((cor @ np.array((.3, .55, .15))) / 255, 0, 1)
        tons = ((60, 105, 220), (125, 180, 255), (200, 228, 255), (250, 253, 255)) if tipo == "sol_azul" else ((110, 18, 8), (190, 48, 18), (240, 100, 44), (255, 178, 110))
        cor = rampa(brilho, list(zip((.4, .62, .78, .94), tons)))
    if tipo.startswith("sol"):
        cor = cor * (.72 + .36 * nz ** .6)[..., None] + np.array((0, 10, 60) if tipo == "sol_azul" else (60, 10, 0)) * ((1 - nz) ** 2)[..., None]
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


def galaxia(w=2100, h=1400):
    """Via Lactea vista de cima: barra central, dois bracos principais, dois menores e um esporao.
    O disco sai com transparencia, e o gerar.py pousa os sistemas sobre os mesmos bracos."""
    cx, cy, seno = .5 * w / h, .5, np.sin(np.radians(PASSO))
    x, y = np.meshgrid(np.arange(w) / h, np.arange(h) / h)
    o = x * 0
    dx, dy = x - cx, y - cy
    u, v = dx * np.cos(GIRO) + dy * np.sin(GIRO), (-dx * np.sin(GIRO) + dy * np.cos(GIRO)) / ACHATA
    r = np.maximum(np.sqrt(u ** 2 + v ** 2), .004)
    n1, n2 = fbm(x * 7, y * 7, o + 3, 7, .62), fbm(x * 7, y * 7, o + 21, 7, .62)
    n3, n4 = fbm(x * 3, y * 3, o + 14, 5, .55), fbm(x * 3, y * 3, o + 27, 5, .55)
    fora = passo(.15, .3, r)  # a irregularidade cresce longe do centro
    rn = np.maximum(r * (1 + ((n2 - .5) * .17 + (n4 - .5) * .16) * fora), .004)
    tn = np.arctan2(v, u) + ((n1 - .5) * .48 + (n3 - .5) * .5) * fora
    s = tn - K * np.log(rn) + (n2 - .5) * .9  # constante ao longo de um braco
    fios = .5 + (fbm(np.cos(s) * 4.6, np.sin(s) * 4.6, np.log(rn) * 2.7, 6, .66) - .5) * (.35 + .65 * fora)  # filamentos
    s2 = tn - 1.7 * np.log(rn) + (n1 - .5) * 1.2
    plumas = fbm(np.cos(s2) * 6.5, np.sin(s2) * 6.5, np.log(rn) * 3 + 9, 6, .66)  # ramos que escapam dos bracos
    manchas = .5 + .95 * passo(.32, .68, fbm(x * 9, y * 9, o + 31, 6, .62))
    gran = passo(.3, .76, fbm(x * 22, y * 22, o + 8, 6, .65))
    borda = passo(.75, .48, r)
    bracos, poeira, entorno = np.zeros_like(r), np.zeros_like(r), np.zeros_like(r)
    for fase, ini, fim, forca, larg in BRACOS:
        d = np.angle(np.exp(1j * (tn - fase - K * np.log(rn / R0)))) * rn * seno  # distancia ate o braco
        wid = larg * (.65 + 1.3 * rn)
        trecho = passo(ini * .84, ini * 1.12, rn) * passo(fim, fim * .74, rn) * forca
        bracos += np.exp(-(d / wid) ** 2) * trecho
        entorno += np.exp(-(d / (wid * 2.5)) ** 2) * trecho
        poeira = np.maximum(poeira, np.exp(-((d - wid * 1.02) / (wid * .4)) ** 2) * trecho)  # faixa escura na borda interna
    cor = np.zeros((h, w, 3))
    cor += np.array((96, 100, 142)) * (np.exp(-r / .32) * .7 * (.35 + 1.3 * fios) * borda)[..., None]
    tom = rampa(rn, [(.15, (226, 198, 170)), (.27, (170, 176, 218)), (.44, (116, 154, 236)), (.72, (90, 122, 208))])
    cor += tom * (bracos * manchas * (.32 + .95 * gran) * (.45 + 1.15 * passo(.28, .72, fios)) * (1.05 - r) * borda)[..., None]
    cor += tom * (entorno * passo(.5, .76, plumas) * (.4 + gran) * .42 * fora * borda)[..., None]
    rosa = bracos * passo(.63, .77, fbm(x * 28, y * 28, o + 12, 5)) * passo(.19, .26, r) * borda
    cor += np.array((232, 96, 148)) * (rosa * .8)[..., None]
    escura = poeira * passo(.34, .66, fbm(x * 17 + n1 * 3, y * 17, o + 5, 7, .66))
    veios = passo(.55, .7, fios) * passo(.19, .3, r) * np.exp(-r / .5)
    cor *= (1 - np.clip(escura * .82 + veios * .28, 0, .86))[..., None]
    cor += np.array((40, 22, 14)) * (escura * .55 * borda)[..., None]
    # barra, anel interno e bojo
    bu, bv = u * np.cos(BARRA) + v * np.sin(BARRA), -u * np.sin(BARRA) + v * np.cos(BARRA) + (n1 - .5) * .018
    anel = np.exp(-((np.sqrt((bu / 1.1) ** 2 + (bv / .8) ** 2) - R0 * .96) / .013) ** 2)
    cor += np.array((196, 176, 190)) * (anel * .3 * (.3 + gran))[..., None]
    ao_longo = np.abs(bu) / R0
    barra = np.exp(-(ao_longo / 1.0) ** 5 - (bv / (.047 - .012 * np.minimum(ao_longo, 1))) ** 2)
    cor *= (1 - .45 * barra)[..., None]
    cor += np.array((255, 198, 128)) * (barra * (.98 - .28 * np.minimum(ao_longo, 1)) * (.74 + .5 * gran))[..., None]
    curva = bv - np.sign(bu) * (.006 + .03 * ao_longo ** 2)
    faixa = np.exp(-(curva / .009) ** 2) * passo(.2, .45, ao_longo) * passo(1.12, .78, ao_longo) * passo(.34, .66, fbm(x * 30, y * 30, o + 41, 5, .65))
    cor *= (1 - .46 * faixa)[..., None]
    for lado in (-1, 1):  # nos nas pontas da barra, onde nascem os bracos principais
        no = np.exp(-(((bu - lado * R0 * .99) / .024) ** 2 + (bv / .02) ** 2))
        cor += np.array((236, 214, 232)) * (no * (.25 + .9 * gran))[..., None]
    cor += np.array((212, 160, 112)) * (np.exp(-(r / .12) ** 1.5) * .4)[..., None]
    cor += np.array((255, 226, 182)) * (np.exp(-(r / .05) ** 1.7) * .72)[..., None]
    cor += np.array((255, 246, 228)) * (np.exp(-(r / .019) ** 2) * .85)[..., None]
    # estrelas soltas
    frias = np.array([(170, 195, 255), (255, 255, 255), (255, 232, 200), (255, 204, 160)])
    def soma(uu, vv, b, p):
        px = (cx + uu * np.cos(GIRO) - vv * ACHATA * np.sin(GIRO)) * h
        py = (cy + uu * np.sin(GIRO) + vv * ACHATA * np.cos(GIRO)) * h
        ok = (px >= 1) & (px < w - 1) & (py >= 1) & (py < h - 1)
        np.add.at(cor, (py[ok].astype(int), px[ok].astype(int)), frias[RNG.choice(4, ok.sum(), p=p)] * b[ok][:, None])
    for fase, ini, fim, forca, larg in BRACOS:
        m = int(52000 * forca * (fim - ini))
        rr = ini + (fim - ini) * RNG.beta(1.3, 1.8, m)
        t = fase + K * np.log(rr / R0) + RNG.normal(0, larg * .8, m) * (.65 + 1.3 * rr) / (rr * seno)
        soma(rr * np.cos(t), rr * np.sin(t), (.06 + .74 * RNG.random(m) ** 5) * passo(.75, .5, rr), (.46, .42, .08, .04))
    for m, a, b_, forte in ((15000, .072, .021, .5), (7000, .034, .03, .55)):
        pu, pv = np.clip(RNG.normal(0, a, m), -R0 * 1.05, R0 * 1.05), RNG.normal(0, b_, m)
        soma(pu * np.cos(BARRA) - pv * np.sin(BARRA), pu * np.sin(BARRA) + pv * np.cos(BARRA), .05 + forte * RNG.random(m) ** 4, (.02, .24, .48, .26))
    m = 30000
    rr, t = RNG.gamma(2.1, .13, m), RNG.uniform(0, 6.283, m)
    soma(rr * np.cos(t), rr * np.sin(t), (.03 + .34 * RNG.random(m) ** 4) * passo(.76, .48, rr), (.25, .4, .22, .13))
    cor = np.clip(cor * .97, 0, 255)
    alfa = np.clip(cor.max(-1) / 255 * 1.3, 0, 1)
    rgb = np.clip(cor / np.maximum(alfa, 1 / 255)[..., None], 0, 255)
    Image.fromarray(np.dstack([rgb, alfa * 255]).astype(np.uint8), "RGBA").save(SAIDA / "galaxia.webp", quality=84, method=6)


def vazio(w=2400, h=1500):
    cor = np.zeros((h, w, 3)) + (3, 5, 11)
    x, y = np.meshgrid(np.arange(w) / h, np.arange(h) / h)
    cor += np.array((16, 22, 44)) * passo(.45, .8, fbm(x * 2.5, y * 2.5, x * 0 + 6, 6, .6))[..., None]
    tons = np.array([(170, 195, 255), (255, 255, 255), (255, 232, 200), (255, 204, 160)])
    for n, bmax, exp in ((8000, .45, 3), (500, .85, 2)):
        np.add.at(cor, (RNG.integers(1, h - 1, n), RNG.integers(1, w - 1, n)), tons[RNG.choice(4, n)] * (.05 + bmax * RNG.random(n) ** exp)[:, None])
    Image.fromarray(np.clip(cor, 0, 255).astype(np.uint8)).save(SAIDA / "vazio.jpg", quality=82, optimize=True, progressive=True)


NOVOS = ("gelado", "jade", "violeta", "vulcanico", "arido", "sol_azul", "sol_vermelho")

if __name__ == "__main__":
    SAIDA.mkdir(exist_ok=True)
    ceu()
    for t in ("sol", "rochoso", "nublado", "oceano", "deserto", "gigante", "gelo"):
        esfera(t)
    for t in NOVOS:
        esfera(t)
    galaxia()
    vazio()
