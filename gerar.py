#!/usr/bin/env python3
"""Gera o diario publico a partir de dados/AAAA-MM-DD.json.
Se algum dado violar as regras de privacidade, nada e escrito."""
import json, math, random, re, sys
from datetime import date, timedelta
from html import escape
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
GRUPO = "Automações internas"  # so aceita status
PROJETOS = {"AlarMed", "Engenharia de Dados", "Engenharia de Software", "Filosofia",
            "Painel SCE", "Automação de respostas", "Página interna", "BRAINIAC e NUJEF",
            "Agência digital", "Glossário Sergipano de Libras", GRUPO}
STATUS = {"em andamento", "em finalização", "parado há 14+ dias", "pausado", "concluído"}
PROIBIDO = {
    "horario": r"\b\d{1,2}\s*:\s*\d{2}\b|\b\d{1,2}\s*h(\d{2})?\b",
    "e-mail": r"\S+@\S+",
    "link": r"https?:|www\.|\.(com|br|ai|io)\b",
    "arquivo": r"\.(docx?|xlsx?|pptx?|pdf|txt|zip|py|js|gs|csv|json|html|md)\b|\w+_\w+",
    "numero longo ou documento": r"\d{5,}|\d{3}\.\d{3}",
    "pessoa": r"\b(gestora?|professora?|prof\.|orientadora?|chefe|sr\.|sra\.)",
    "detalhe de processos": r"\bprocessos?\b",
}
SEMANA = ["seg", "ter", "qua", "qui", "sex", "sáb", "dom"]
MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho",
         "agosto", "setembro", "outubro", "novembro", "dezembro"]


def texto(valor):
    for regra, padrao in PROIBIDO.items():
        if re.search(padrao, valor, re.I):
            raise ValueError(f"bloqueado ({regra}): {valor!r}")
    return valor


def campos(item, esperados):
    if set(item) - esperados:
        raise ValueError(f"campo não permitido: {set(item) - esperados}")


def projeto(nome):
    if nome not in PROJETOS:
        raise ValueError(f"projeto fora da lista pública: {nome!r}")


def carregar(arquivo):
    d = json.loads(arquivo.read_text(encoding="utf-8"))
    campos(d, {"data", "destaque", "prazos", "top3", "projetos"})
    if date.fromisoformat(d["data"]).isoformat() != arquivo.stem:
        raise ValueError(f"data diferente do nome: {arquivo.name}")
    texto(d["destaque"])
    for lista, chaves in (("prazos", {"data", "projeto", "acao"}),
                          ("top3", {"projeto", "acao", "prazo"}),
                          ("projetos", {"nome", "status", "acao"})):
        for item in d[lista]:
            campos(item, chaves)
            nome = item.get("projeto", item.get("nome"))
            projeto(nome)
            if nome == GRUPO and (lista != "projetos" or item.get("acao")):
                raise ValueError(f"{GRUPO}: só status")
            if "acao" in item:
                texto(item["acao"])
            for chave in ("data", "prazo"):
                if item.get(chave):
                    date.fromisoformat(item[chave])
            if "status" in item and item["status"] not in STATUS:
                raise ValueError(f"status inválido: {item['status']!r}")
    return d


def curta(iso):
    x = date.fromisoformat(iso)
    return f"{SEMANA[x.weekday()]} {x:%d/%m}"


def longa(iso):
    x = date.fromisoformat(iso)
    return f"{x.day} de {MESES[x.month - 1]} de {x.year}"


CSS = """:root{color-scheme:dark;--bg:#120f30;--card:rgba(30,26,68,.78);--ink:#f6f3ff;--mute:#c3bde0;--rule:rgba(255,255,255,.14);--green:#2fd08a;--warn:#ff9d5c;--gold:#ffd166}
*{box-sizing:border-box;min-width:0}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.5 system-ui,sans-serif}
main{max-width:1280px;margin:0 auto;padding:16px 16px 56px}nav{display:flex;gap:18px;flex-wrap:wrap;margin-bottom:12px}a{color:var(--green)}a:focus-visible{outline:2px solid var(--gold);outline-offset:3px}
h1{font-size:clamp(26px,3vw,34px);margin:0;line-height:1.15}h2{font-size:19px;margin:0 0 10px}
.topo{display:grid;grid-template-columns:minmax(0,1fr) 320px;gap:14px}
.ceu{border-radius:16px;overflow:hidden;display:flex;flex-direction:column;background:radial-gradient(ellipse 55% 65% at 4% 52%,#ff7e62 0,rgba(233,58,122,.75) 35%,transparent 75%),radial-gradient(ellipse 52% 58% at 52% 50%,rgba(18,165,164,.95) 0,rgba(22,108,142,.6) 55%,transparent 85%),linear-gradient(165deg,#241a5c,#3b2068 45%,#17285a)}
.ceu h1{padding:18px 22px 0}.ceu svg{display:block;width:100%;height:auto;margin:auto 0}.ceu .cel,.legenda{display:none}
.painel{background:var(--card);border:1px solid var(--rule);border-radius:16px;padding:18px;display:flex;flex-direction:column;gap:14px}
.data{margin:0;color:var(--mute)}.destaque{margin:0;font-size:18px;line-height:1.35;font-weight:600;border-left:4px solid var(--gold);padding-left:12px}
ul,ol{list-style:none;margin:0;padding:0}.top li{display:grid;grid-template-columns:minmax(0,1fr) 36px;gap:10px;align-items:center;border:1px solid var(--rule);border-radius:10px;padding:10px 12px;margin-bottom:8px;background:rgba(255,255,255,.05)}
.top svg{width:36px;height:36px}span{display:block;color:var(--mute);font-size:14px}.painel>a{margin-top:auto}
.baixo{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.6fr);gap:14px;margin-top:14px;align-items:start}
.bloco{background:var(--card);border:1px solid var(--rule);border-radius:16px;padding:18px}
.lista li{padding:10px 0;border-top:1px solid var(--rule)}.grade{columns:2;column-gap:24px}.grade li{break-inside:avoid}
span.w{color:var(--warn);font-weight:600}.arq{max-width:760px}
@media(max-width:960px){.topo,.baixo{grid-template-columns:minmax(0,1fr)}.ceu .pc{display:none}.ceu .cel{display:block;max-width:520px;margin:0 auto}
.legenda{display:block;padding:0 16px 16px}.legenda li{display:grid;grid-template-columns:22px 28px minmax(0,1fr);gap:10px;align-items:center;background:rgba(18,15,48,.72);border-radius:10px;padding:8px 10px;margin-top:6px}.legenda svg{width:28px;height:28px}.legenda span{color:#e4e0f7}.legenda span.w{color:var(--warn)}}
@media(max-width:620px){.grade{columns:1}}"""

# planeta fixo por projeto: (planeta, raio, angulo preferido em graus; 0 = direita, 90 = baixo)
PLANETAS = {"Painel SCE": ("mercurio", 17, 38), "Engenharia de Dados": ("venus", 28, 180),
            "Filosofia": ("terra", 30, 350), "AlarMed": ("marte", 25, 238),
            "Automação de respostas": ("jupiter", 46, 55), "Agência digital": ("netuno", 29, 180)}
CORES = {"mercurio": ("#d6d2cc", "#7d7874"), "venus": ("#fff1c4", "#c99f5c"), "terra": ("#6cc4ff", "#1c4fa8"),
         "marte": ("#f08a5d", "#8f3220"), "jupiter": ("#f3dfc3", "#a9744f"), "netuno": ("#5f8fe8", "#1d2f7a")}


def planeta(nome, x, y, r, uid, luz=(30, 30)):
    claro, escuro = CORES[nome]
    def el(dx, dy, rx, ry, cor, op=1):
        return f'<ellipse cx="{x + dx * r:.1f}" cy="{y + dy * r:.1f}" rx="{rx * r:.1f}" ry="{ry * r:.1f}" fill="{cor}" opacity="{op}"/>'
    if nome == "mercurio":
        d = "".join(el(a, b, s, s, "#6d6864", .75) for a, b, s in ((-.35, -.3, .22), (.3, .15, .28), (-.15, .45, .15), (.35, -.45, .12), (-.55, .15, .1)))
    elif nome == "venus":
        d = "".join(el(a, b, w, h, c, .65) for a, b, w, h, c in ((0, -.55, .9, .12, "#fffbe8"), (-.2, -.15, 1.1, .1, "#d9ae68"), (.2, .2, 1, .13, "#fff6d6"), (-.1, .58, .85, .1, "#d3a35e")))
    elif nome == "terra":
        d = "".join(el(a, b, w, h, "#4fae62") for a, b, w, h in ((-.4, -.28, .34, .26), (-.18, .16, .18, .34), (.46, -.05, .3, .42), (.2, .62, .26, .14)))
        d += "".join(el(a, b, w, h, "#fff", .75) for a, b, w, h in ((.05, -.62, .55, .09), (-.35, .45, .5, .08), (.35, .28, .4, .06), (0, .92, .5, .12)))
    elif nome == "marte":
        d = "".join(el(a, b, w, h, "#7a2c1d", .6) for a, b, w, h in ((-.2, .05, .45, .16), (.35, .3, .3, .22), (-.35, .45, .2, .1))) + el(0, -.9, .4, .14, "#fff4ec")
    elif nome == "jupiter":
        d = "".join(el(0, b, 1.2, h, c, .85) for b, h, c in ((-.7, .09, "#b98a68"), (-.38, .11, "#c4733f"), (-.05, .07, "#fff3df"), (.22, .13, "#a8603a"), (.62, .1, "#c99b76")))
        d += el(.34, .42, .26, .15, "#c0432c")
    else:
        d = "".join(el(a, b, w, h, c, .55) for a, b, w, h, c in ((0, -.3, 1.1, .09, "#8fb4ff"), (.15, .3, 1, .12, "#2b44a0"), (-.3, .05, .22, .1, "#12205c")))
    lx, ly = luz
    return (f'<defs><clipPath id="c{uid}"><circle cx="{x:.1f}" cy="{y:.1f}" r="{r}"/></clipPath>'
            f'<radialGradient id="g{uid}" cx="{lx}%" cy="{ly}%" r="75%"><stop offset="0" stop-color="{claro}"/><stop offset="1" stop-color="{escuro}"/></radialGradient>'
            f'<radialGradient id="s{uid}" cx="{lx}%" cy="{ly}%" r="85%"><stop offset=".45" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#05031a" stop-opacity=".8"/></radialGradient></defs>'
            f'<g clip-path="url(#c{uid})"><circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="url(#g{uid})"/>{d}<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="url(#s{uid})"/></g>')


def icone(nome, uid):
    chave = PLANETAS[nome][0]
    return f'<svg viewBox="0 0 40 40" aria-hidden="true">{planeta(chave, 20, 20, 18, uid)}</svg>'


def orbitas(d):
    """Agrupa os projetos com planeta em aneis, do mais proximo do prazo ao pausado."""
    prox = {}
    for p in sorted(d["prazos"], key=lambda p: p["data"]):
        if p["data"] >= d["data"]:
            prox.setdefault(p["projeto"], p["data"])
    com, sem, pausa = {}, [], []
    for p in d["projetos"]:
        nome, status = p["nome"], p["status"]
        if nome not in PLANETAS or status == "concluído":
            continue
        parado = status.startswith("parado")
        if status == "pausado":
            pausa.append((nome, "pausado", "pausa"))
        elif nome in prox:
            quando = "hoje" if prox[nome] == d["data"] else curta(prox[nome])
            com.setdefault(prox[nome], []).append((nome, quando, "parado" if parado else "ok"))
        else:
            sem.append((nome, status, "parado" if parado else "ok"))
    aneis = [("prazo", com[k]) for k in sorted(com)]
    if sem:
        aneis.append(("sem", sem))
    if pausa:
        aneis.append(("pausa", pausa))
    return aneis


def cruza(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def radar(d, celular):
    w, h = (400, 430) if celular else (940, 700)
    cx, cy = w / 2, 205 if celular else 338
    rmin, rmax = ((70, 70), (178, 188)) if celular else ((132, 90), (428, 292))
    sol = 32 if celular else 52
    aneis = orbitas(d)
    n = max(len(aneis), 4)
    raios = [tuple(rmin[e] + (rmax[e] - rmin[e]) * i / (n - 1) for e in (0, 1)) for i in range(n)]
    pre = "m" if celular else "d"
    s = []
    rnd = random.Random(d["data"])
    for _ in range(70 if celular else 150):
        s.append(f'<circle cx="{rnd.uniform(0, w):.0f}" cy="{rnd.uniform(0, h * .86):.0f}" r="{rnd.choice((.7, .9, 1.1, 1.7))}" fill="#fff" opacity="{rnd.uniform(.3, .9):.2f}"/>')
    b = h - 700
    if not celular:
        s.append(f'<path fill="#1b0f3d" opacity=".92" d="M0 {662+b}L60 {650+b}L96 {655+b}Q112 {640+b} 108 {600+b}Q96 {590+b} 104 {578+b}Q122 {568+b} 128 {584+b}Q130 {598+b} 118 {602+b}Q122 {642+b} 146 {662+b}L250 {676+b}L322 {648+b}L345 {600+b}L358 {652+b}L430 {678+b}L560 {668+b}L650 {686+b}L760 {664+b}L840 {672+b}L940 {640+b}V700H0Z"/>')
    else:
        s.append(f'<path fill="#1b0f3d" opacity=".9" d="M0 {h-18}L50 {h-30}L90 {h-14}L120 {h-42}L132 {h-12}L220 {h-6}L300 {h-20}L400 {h-8}V{h}H0Z"/>')
    for i, (tipo, itens) in enumerate(aneis):
        rx, ry = raios[i]
        laranja = any(x[2] == "parado" for x in itens) and tipo == "sem"
        extra = ' stroke="#ff9d5c" stroke-width="2" stroke-dasharray="7 7"' if laranja else f' stroke="#fff" stroke-width="1.4" opacity="{.22 if tipo == "pausa" else .5}"' + (' stroke-dasharray="3 7"' if tipo == "sem" else "")
        s.append(f'<ellipse cx="{cx}" cy="{cy}" rx="{rx:.0f}" ry="{ry:.0f}" fill="none"{extra}/>')
    s.append(f'<defs><radialGradient id="{pre}sol"><stop offset="0" stop-color="#fff6c9"/><stop offset=".65" stop-color="#ffc63d"/><stop offset="1" stop-color="#ff8a24"/></radialGradient>'
             f'<radialGradient id="{pre}halo"><stop offset=".4" stop-color="#ffbe3d" stop-opacity=".75"/><stop offset="1" stop-color="#ffbe3d" stop-opacity="0"/></radialGradient></defs>'
             f'<circle cx="{cx}" cy="{cy}" r="{sol * 1.75}" fill="url(#{pre}halo)"/><circle cx="{cx}" cy="{cy}" r="{sol}" fill="url(#{pre}sol)"/>'
             f'<g text-anchor="middle" fill="#3a1d00" font-weight="700"><text x="{cx}" y="{cy}" font-size="{15 if celular else 22}">HOJE</text><text x="{cx}" y="{cy + (14 if celular else 20)}" font-size="{11 if celular else 14}">{d["data"][8:]}/{d["data"][5:7]}</text></g>')
    ocupado = [(cx - sol - 8, cy - sol - 8, cx + sol + 8, cy + sol + 8)]
    corpos, rotulos, ordem = [], [], []
    num = 0
    for i, (tipo, itens) in enumerate(aneis):
        rx, ry = raios[i]
        for nome, quando, estado in itens:
            num += 1
            chave, r, pref = PLANETAS[nome]
            r = round(r * .55) if celular else r
            lw = max(len(nome) * 10.2, len(quando) * 8.6) + 26
            opcoes = []
            for passo in range(0, 181, 6):
                for ang in ((pref + passo, pref - passo) if passo else (pref,)):
                    x, y = cx + rx * math.cos(math.radians(ang)), cy + ry * math.sin(math.radians(ang))
                    corpo = (x - r - 4, y - r - 4, x + r + 4, y + r + 4)
                    if celular:
                        opcoes.append((x, y, [corpo], None))
                        continue
                    for topo in (y + r + 7, y - r - 59):
                        caixa = (x - lw / 2, topo, x + lw / 2, topo + 52)
                        opcoes.append((x, y, [corpo, caixa], caixa))
            def custo(o):
                total = 0
                for c in o[2]:
                    total += sum(cruza(c, q) for q in ocupado)
                    total += 3 * (c[0] < 4 or c[1] < 4 or c[2] > w - 4 or c[3] > h - 4)
                return total
            x, y, caixas, caixa = min(opcoes, key=custo)
            ocupado += caixas
            dx, dy = cx - x, cy - y
            dist = math.hypot(dx, dy) or 1
            luz = (round(50 + 30 * dx / dist), round(50 + 30 * dy / dist))
            apagado = ' opacity=".5"' if estado == "pausa" else ""
            g = planeta(chave, x, y, r, f"{pre}{num}", luz)
            if estado == "parado":
                g += f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r + 4}" fill="none" stroke="#ff9d5c" stroke-width="2"/>'
            corpos.append(f"<g{apagado}>{g}</g>")
            if celular:
                corpos.append(f'<circle cx="{x + r:.1f}" cy="{y - r:.1f}" r="9" fill="#120f30" stroke="#fff"/><text x="{x + r:.1f}" y="{y - r + 4:.1f}" text-anchor="middle" font-size="12" font-weight="700" fill="#fff">{num}</text>')
            else:
                cor = "#ffb783" if estado == "parado" else "#e4e0f7"
                rotulos.append(f'<rect x="{caixa[0]:.1f}" y="{caixa[1]:.1f}" width="{lw:.0f}" height="52" rx="8" fill="#140f33" opacity=".86"/>'
                               f'<g text-anchor="middle"><text x="{x:.1f}" y="{caixa[1] + 22:.1f}" font-size="17" font-weight="700" fill="#fff">{escape(nome)}</text>'
                               f'<text x="{x:.1f}" y="{caixa[1] + 42:.1f}" font-size="15" fill="{cor}">{escape(quando)}</text></g>')
            ordem.append((num, nome, quando, estado))
    resumo = "; ".join(f"{nome}, {quando}" for _, nome, quando, _ in ordem)
    svg = (f'<svg class="{"cel" if celular else "pc"}" viewBox="0 0 {w} {h}" role="img" aria-label="{escape("Radar de prazos, do mais próximo ao mais distante: " + resumo)}">'
           + "".join(s + corpos + rotulos) + "</svg>")
    return svg, ordem


def pagina(titulo, corpo):
    return f"""<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex"><title>{escape(titulo)}</title><style>{CSS}</style></head>
<body><main>
{corpo}
</main></body></html>
"""


def brief(d, nav, arquivo):
    grande, _ = radar(d, False)
    pequeno, ordem = radar(d, True)
    legenda = "".join(f'<li><strong>{n}</strong>{icone(nome, f"l{n}")}<div><strong>{escape(nome)}</strong><span{" class=w" if estado == "parado" else ""}>{escape(quando)}</span></div></li>'
                      for n, nome, quando, estado in ordem)
    top = "".join(f'<li><div><strong>{n}. {escape(t["projeto"])}</strong><span>{(curta(t["prazo"]) + " · ") if t.get("prazo") else ""}{escape(t["acao"])}</span></div>'
                  + (icone(t["projeto"], f"t{n}") if t["projeto"] in PLANETAS else "") + "</li>"
                  for n, t in enumerate(d["top3"], 1))
    prazos = "".join(f'<li><strong>{curta(p["data"])} · {escape(p["projeto"])}</strong><span>{escape(p["acao"])}</span></li>'
                     for p in sorted(d["prazos"], key=lambda p: p["data"])) or "<li>Nenhum prazo.</li>"
    todos = "".join(f'<li><strong>{escape(p["nome"])}</strong><span{" class=w" if p["status"].startswith("parado") else ""}>{p["status"]}</span>'
                    + (f'<span>Próxima ação: {escape(p["acao"])}</span>' if p.get("acao") else "") + "</li>"
                    for p in d["projetos"])
    return pagina(f'Brief de {longa(d["data"])}', f"""{nav}
<div class="topo"><section class="ceu"><h1>Radar de prazos</h1>{grande}{pequeno}<ol class="legenda">{legenda}</ol></section>
<aside class="painel"><p class="data">{longa(d["data"])}</p><p class="destaque">{escape(d["destaque"])}</p>
<h2>Top 3 do dia</h2><ol class="top">{top}</ol><a href="{arquivo}">Arquivo de dias</a></aside></div>
<div class="baixo"><section class="bloco"><h2>Prazos em 7 dias</h2><ul class="lista">{prazos}</ul></section>
<section class="bloco"><h2>Projetos</h2><ul class="lista grade">{todos}</ul></section></div>""")


def main():
    # valida tudo antes de escrever qualquer pagina
    dias = [carregar(a) for a in sorted((RAIZ / "dados").glob("*.json"), reverse=True)]
    if not dias:
        sys.exit("nenhum dado em dados/")
    (RAIZ / "dias").mkdir(exist_ok=True)
    for d in dias:
        nav = '<nav><a href="../index.html">Hoje</a></nav>'
        (RAIZ / "dias" / f'{d["data"]}.html').write_text(brief(d, nav, "../arquivo.html"), encoding="utf-8")
    (RAIZ / "index.html").write_text(brief(dias[0], "", "arquivo.html"), encoding="utf-8")
    links = "".join(f'<li><a href="dias/{d["data"]}.html">{longa(d["data"])}</a><span>{escape(d["destaque"])}</span></li>' for d in dias)
    (RAIZ / "arquivo.html").write_text(pagina("Arquivo", f'<nav><a href="index.html">Hoje</a></nav><section class="bloco arq"><h1>Arquivo</h1><ul class="lista">{links}</ul></section>'), encoding="utf-8")
    print(f"ok: {len(dias)} dia(s)")


if __name__ == "__main__":
    main()
