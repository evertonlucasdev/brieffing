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
@media(max-width:620px){.grade{columns:1}}
:root{--bg:#04060c;--mute:rgba(255,255,255,.78);--rule:rgba(255,255,255,.2)}
body{font-family:-apple-system,BlinkMacSystemFont,"SF Pro Text",system-ui,sans-serif}
.fundo{position:fixed;inset:0;z-index:-1;background:#04060c url(@img/ceu.jpg) center/cover no-repeat}
.ceu{background:none;border-radius:0;overflow:visible}
.painel,.bloco,.legenda li{background:linear-gradient(145deg,rgba(255,255,255,.13),rgba(255,255,255,.04) 55%,rgba(255,255,255,.08)),rgba(0,0,0,.14);-webkit-backdrop-filter:blur(26px) saturate(150%);backdrop-filter:blur(26px) saturate(150%);border:1px solid rgba(255,255,255,.22);box-shadow:inset 0 1px 0 rgba(255,255,255,.28),0 12px 36px rgba(8,4,30,.25)}
.painel,.bloco{border-radius:26px;padding:22px}.legenda li{border-radius:16px}.legenda span{color:var(--mute)}.legenda span.w,span.w{color:#ffb783}
.top li{background:rgba(255,255,255,.08);border-color:rgba(255,255,255,.18);border-radius:16px}
a{color:#fff;text-underline-offset:4px}"""

# cada area e um sistema solar; cada projeto tem um corpo fixo: (arte, raio, angulo preferido)
AREAS = {
    "faculdade": {"nome": "Faculdade", "sol": "sol", "halo": "#ffb347", "borda": "#6b2600",
                  "projetos": ("AlarMed", "Engenharia de Dados", "Engenharia de Software", "Filosofia")},
    "estagio": {"nome": "Estágio", "sol": "sol_azul", "halo": "#6fb0ff", "borda": "#0b2a66",
                "projetos": ("Painel SCE", "Automação de respostas", "Página interna", GRUPO, "BRAINIAC e NUJEF")},
    "pessoal": {"nome": "Pessoal", "sol": "sol_vermelho", "halo": "#ff6a3d", "borda": "#4a0d02",
                "projetos": ("Agência digital", "Glossário Sergipano de Libras")},
}
PLANETAS = {"AlarMed": ("deserto", 25, 238), "Engenharia de Dados": ("nublado", 28, 180), "Filosofia": ("oceano", 30, 350),
            "Engenharia de Software": ("gelado", 22, 60), "Painel SCE": ("rochoso", 19, 38), "Automação de respostas": ("gigante", 44, 55),
            "Página interna": ("jade", 31, 200), GRUPO: ("vulcanico", 22, 320), "BRAINIAC e NUJEF": ("violeta", 34, 140),
            "Agência digital": ("gelo", 30, 200), "Glossário Sergipano de Libras": ("arido", 23, 20)}


def planeta(nome, x, y, r, uid, angulo=225):
    """angulo = direcao da luz em graus (0 = direita, 90 = baixo)."""
    return (f'<defs><linearGradient id="s{uid}" gradientUnits="userSpaceOnUse" x1="{x + r:.1f}" y1="{y:.1f}" x2="{x - r:.1f}" y2="{y:.1f}" gradientTransform="rotate({angulo:.0f} {x:.1f} {y:.1f})">'
            '<stop offset="0" stop-color="#000" stop-opacity="0"/><stop offset=".42" stop-color="#01020a" stop-opacity=".08"/>'
            '<stop offset=".68" stop-color="#01020a" stop-opacity=".72"/><stop offset="1" stop-color="#01020a" stop-opacity=".95"/></linearGradient></defs>'
            f'<image href="@img/{nome}.png" x="{x - r:.1f}" y="{y - r:.1f}" width="{2 * r}" height="{2 * r}"/>'
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r - .3:.1f}" fill="url(#s{uid})"/>')


def icone(nome, uid):
    chave = PLANETAS[nome][0]
    return f'<svg viewBox="0 0 40 40" aria-hidden="true">{planeta(chave, 20, 20, 18, uid)}</svg>'


def orbitas(d, area):
    """Agrupa os projetos com planeta em aneis, do mais proximo do prazo ao pausado."""
    prox = {}
    for p in sorted(d["prazos"], key=lambda p: p["data"]):
        if p["data"] >= d["data"]:
            prox.setdefault(p["projeto"], p["data"])
    com, sem, pausa = {}, [], []
    for p in d["projetos"]:
        nome, status = p["nome"], p["status"]
        if nome not in AREAS[area]["projetos"] or status == "concluído":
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


def radar(d, celular, area):
    w, h = (400, 430) if celular else (940, 700)
    cx, cy = w / 2, 205 if celular else 338
    rmin, rmax = ((70, 70), (178, 188)) if celular else ((132, 90), (428, 292))
    sol = 32 if celular else 52
    aneis = orbitas(d, area)
    a = AREAS[area]
    # os aneis ocupam todo o espaco disponivel do sistema
    fracoes = [i / (len(aneis) - 1) for i in range(len(aneis))] if len(aneis) > 1 else [.5]
    raios = [tuple(rmin[e] + (rmax[e] - rmin[e]) * f for e in (0, 1)) for f in fracoes]
    pre = "m" if celular else "d"
    s = []
    for i, (tipo, itens) in enumerate(aneis):
        rx, ry = raios[i]
        laranja = any(x[2] == "parado" for x in itens) and tipo == "sem"
        extra = ' stroke="#ff9d5c" stroke-width="1.2" opacity=".75" stroke-dasharray="5 7"' if laranja else f' stroke="#fff" stroke-width="1" opacity="{.14 if tipo == "pausa" else .3}"' + (' stroke-dasharray="3 7"' if tipo == "sem" else "")
        s.append(f'<ellipse cx="{cx}" cy="{cy}" rx="{rx:.0f}" ry="{ry:.0f}" fill="none"{extra}/>')
    s.append(f'<defs><radialGradient id="{pre}halo"><stop offset=".48" stop-color="{a["halo"]}" stop-opacity=".8"/><stop offset=".66" stop-color="{a["halo"]}" stop-opacity=".24"/><stop offset="1" stop-color="{a["halo"]}" stop-opacity="0"/></radialGradient></defs>'
             f'<circle cx="{cx}" cy="{cy}" r="{sol * 2.1}" fill="url(#{pre}halo)"/><image href="@img/{a["sol"]}.png" x="{cx - sol}" y="{cy - sol}" width="{2 * sol}" height="{2 * sol}"/>'
             f'<g text-anchor="middle" fill="#fff" font-weight="700" stroke="{a["borda"]}" stroke-width="3" paint-order="stroke"><text x="{cx}" y="{cy}" font-size="{15 if celular else 22}">HOJE</text><text x="{cx}" y="{cy + (14 if celular else 20)}" font-size="{11 if celular else 14}">{d["data"][8:]}/{d["data"][5:7]}</text></g>')
    ocupado = [(cx - sol - 8, cy - sol - 8, cx + sol + 8, cy + sol + 8)]
    corpos, rotulos, ordem = [], [], []
    num = 0
    for i, (tipo, itens) in enumerate(aneis):
        rx, ry = raios[i]
        for nome, quando, estado in itens:
            num += 1
            chave, r, pref = PLANETAS[nome]
            r = round(r * .66) if celular else round(r * 1.22)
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
            luz = math.degrees(math.atan2(dy, dx))
            apagado = ' opacity=".62"' if estado == "pausa" else ""
            g = planeta(chave, x, y, r, f"{pre}{num}", luz)
            if estado == "parado":
                g += f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r + 4}" fill="none" stroke="#ff9d5c" stroke-width="2"/>'
            corpos.append(f"<g{apagado}>{g}</g>")
            if celular:
                corpos.append(f'<circle cx="{x + r:.1f}" cy="{y - r:.1f}" r="9" fill="#120f30" stroke="#fff"/><text x="{x + r:.1f}" y="{y - r + 4:.1f}" text-anchor="middle" font-size="12" font-weight="700" fill="#fff">{num}</text>')
            else:
                cor = "#ffb783" if estado == "parado" else "#e4e0f7"
                rotulos.append(f'<rect x="{caixa[0]:.1f}" y="{caixa[1]:.1f}" width="{lw:.0f}" height="52" rx="14" fill="#000" fill-opacity=".34" stroke="#fff" stroke-opacity=".28"/>'
                               f'<g text-anchor="middle"><text x="{x:.1f}" y="{caixa[1] + 22:.1f}" font-size="17" font-weight="700" fill="#fff">{escape(nome)}</text>'
                               f'<text x="{x:.1f}" y="{caixa[1] + 42:.1f}" font-size="15" fill="{cor}">{escape(quando)}</text></g>')
            ordem.append((num, nome, quando, estado))
    resumo = "; ".join(f"{nome}, {quando}" for _, nome, quando, _ in ordem)
    svg = (f'<svg class="{"cel" if celular else "pc"}" viewBox="0 0 {w} {h}" role="img" aria-label="{escape("Radar de prazos, do mais próximo ao mais distante: " + resumo)}">'
           + "".join(s + corpos + rotulos) + "</svg>")
    return svg, ordem


def fundo():
    return '<div class="fundo" aria-hidden="true"></div>'


def pagina(titulo, corpo, classe="sistema"):
    return f"""<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex"><title>{escape(titulo)}</title><style>{CSS}{VOO_CSS}</style></head>
<body class="{classe}">{fundo()}<main>
{corpo}
</main><script>{VOO_JS}</script></body></html>
"""


VOO_CSS = """
body{overflow-x:clip}main{transition:transform .62s cubic-bezier(.55,0,.85,.45),opacity .62s ease-in}.fundo{transition:transform .7s ease-in}
body.sistema main{animation:chega .8s cubic-bezier(.15,.7,.2,1);transform-origin:50% 45vh}body.galaxia main{animation:recua .8s cubic-bezier(.15,.7,.2,1);transform-origin:50% 45vh}
@keyframes chega{from{transform:scale(.3);opacity:0}}@keyframes recua{from{transform:scale(1.7);opacity:0}}
body main.mergulho{transform:scale(7);opacity:0}body main.afasta{transform:scale(.35);opacity:0}.voando .fundo{transform:scale(1.35)}.voando.volta .fundo{transform:scale(1)}
.galaxia .fundo{background-image:url(@img/vazio.jpg)}
.mapa{position:relative;display:flex;align-items:center;min-height:700px}.mapa h1{position:absolute;top:0;left:0;padding:18px 22px;z-index:1}
.mapa svg.disco{display:block;width:114%;max-width:none;height:auto;margin:0 -7%;overflow:visible}.mapa svg.disco.alto{display:none}.galaxia .painel{position:relative;z-index:1}
.astro{cursor:pointer;outline:none}.astro .placa rect{stroke-opacity:.28;transition:stroke-opacity .25s}.astro:hover .placa rect,.astro:focus-visible .placa rect{stroke-opacity:1}
.astro .corpos{transition:filter .35s}.astro:hover .corpos,.astro:focus-visible .corpos{filter:brightness(1.35) saturate(1.15)}
.urgente .aura{animation:pulso 2.4s ease-in-out infinite}.urgente .placa rect{stroke-opacity:.7}@keyframes pulso{50%{opacity:.4}}
.apagado .corpos{opacity:.86}
.top a{display:block;text-decoration:none}.volta-link{display:inline-block;padding:8px 16px;border-radius:99px;border:1px solid rgba(255,255,255,.24);background:rgba(0,0,0,.35);text-decoration:none}
.um{margin-top:14px}
@media(max-width:1100px){.galaxia .topo{grid-template-columns:minmax(0,1fr)}.mapa{min-height:0;padding-top:62px}.mapa svg.disco{width:100%;margin:0}}
@media(max-width:700px){.mapa svg.disco.largo{display:none}.mapa svg.disco.alto{display:block;width:calc(100% + 32px);margin:0 -16px}}
@media(prefers-reduced-motion:reduce){body main,.urgente .aura{animation:none!important}main,.fundo{transition:none}}"""

VOO_JS = """(()=>{const calmo=matchMedia("(prefers-reduced-motion: reduce)"),m=document.querySelector("main");
addEventListener("click",e=>{const a=e.target.closest("a[data-voo]");if(!a||calmo.matches||e.button||e.metaKey||e.ctrlKey||e.shiftKey||e.altKey)return;e.preventDefault();
const h=a.getAttribute("href"),entra=a.dataset.voo==="entrar";m.style.animation="none";const alvo=[...document.querySelectorAll("a.astro")].find(x=>x.getAttribute("href")===h&&x.getBoundingClientRect().width);const b=m.getBoundingClientRect(),r=((alvo&&alvo.querySelector(".estrela"))||a).getBoundingClientRect();
m.style.transformOrigin=entra?(r.left+r.width/2-b.left)+"px "+(r.top+r.height/2-b.top)+"px":"50% "+(innerHeight/2-b.top)+"px";
m.offsetWidth;m.classList.add(entra?"mergulho":"afasta");document.body.classList.add("voando");if(!entra)document.body.classList.add("volta");
setTimeout(()=>{location.href=new URL(h,location.href).href},600)});
addEventListener("pageshow",e=>{if(!e.persisted)return;m.classList.remove("mergulho","afasta");m.removeAttribute("style");document.body.classList.remove("voando","volta")})})();"""


def area_de(nome):
    return next(k for k, a in AREAS.items() if nome in a["projetos"])


def prazos_de(d, area):
    return sorted((p for p in d["prazos"] if p["projeto"] in AREAS[area]["projetos"] and p["data"] >= d["data"]), key=lambda p: p["data"])


# formato da galaxia (Via Lactea vista de cima, uma espiral barrada); o arte.py usa os mesmos valores
GIRO, ACHATA = -.3, .64     # inclinacao do disco
BARRA, R0 = -.36, .17       # angulo e meio comprimento da barra central
PASSO = 13                  # abertura dos bracos, em graus
K = 1 / math.tan(math.radians(PASSO))
# (angulo onde o braco nasce, raio inicial, raio final, forca, largura)
BRACOS = ((BARRA, R0, .76, 1.2, .031),                      # Escudo-Centauro
          (BARRA + math.pi, R0, .76, 1.2, .031),            # Perseu
          (BARRA + math.pi / 2, .21, .68, .42, .017),       # Sagitario-Carina
          (BARRA + 3 * math.pi / 2, .21, .65, .36, .016),   # Norma
          (BARRA + 2.4, .35, .52, .55, .012))               # esporao de Orion
TAMANHO, PLANETA = .72, .78  # escala dos sistemas na galaxia: orbitas e sol, planetas
# area: (raio no braco, qual braco, deslocamento da placa no computador, no celular)
POUSO = {"faculdade": (.48, 0, (-190, -200), (48, -285)),
         "estagio": (.41, 1, (40, 215), (50, 270)),
         "pessoal": (.53, 1, (300, 70), (-48, -225))}


def no_braco(r, i):
    """Ponto da imagem 2100x1400 sobre o braco i."""
    t = BRACOS[i][0] + K * math.log(r / R0)
    u, v = r * math.cos(t), r * math.sin(t) * ACHATA
    return (.75 + u * math.cos(GIRO) - v * math.sin(GIRO)) * 1400, (.5 + u * math.sin(GIRO) + v * math.cos(GIRO)) * 1400


def no_plano(x, y, raio, ang, giro):
    a, b = raio * math.cos(ang), raio * ACHATA * math.sin(ang)
    return x + a * math.cos(giro) - b * math.sin(giro), y + a * math.sin(giro) + b * math.cos(giro)


def na_galaxia(d, area, destino, quando, conta, classe, alto):
    a, aneis = AREAS[area], orbitas(d, area)
    raio_braco, k, desloc, desloc_alto = POUSO[area]
    x, y = no_braco(raio_braco, k)
    giro, escala, pre = GIRO, 1.0, f"{'v' if alto else 'h'}-{area}"
    if alto:  # no celular a galaxia fica em pe (girada 90 graus)
        x, y, giro, escala, desloc = 1400 - y, x, GIRO + math.pi / 2, 1.3, desloc_alto
    graus = math.degrees(giro)
    raios = [(62 + i * 92 / (len(aneis) - 1) if len(aneis) > 1 else 108) * escala * TAMANHO for i in range(len(aneis))]
    fora = raios[-1] if raios else 90 * escala * TAMANHO
    sorte = random.Random(area)  # sempre as mesmas estrelas vizinhas
    graos = ""
    for _ in range(140):
        gx, gy = no_plano(x, y, abs(sorte.gauss(0, fora * .8)), sorte.uniform(0, 6.283), giro)
        graos += f'<circle cx="{gx:.0f}" cy="{gy:.0f}" r="{sorte.choice((1, 1.4, 1.8, 2.5))}" fill="{sorte.choice((a["halo"], "#ffffff", "#cfdcff"))}" opacity="{sorte.uniform(.2, .85):.2f}"/>'
    orbitas_svg, atras, frente, num = "", "", "", 0
    for i, (tipo, itens) in enumerate(aneis):
        r_ = raios[i]
        ry = r_ * ACHATA
        for varre, forte in ((0, .66), (1, .28)):  # metade da frente mais visivel que a de tras
            orbitas_svg += f'<path class="orbita" d="M{x - r_:.1f} {y:.1f}A{r_:.1f} {ry:.1f} 0 0 {varre} {x + r_:.1f} {y:.1f}" transform="rotate({graus:.1f} {x:.1f} {y:.1f})" fill="none" stroke="#dfe8ff" stroke-width="1.5" opacity="{forte}"/>'
        for nome, _, estado in itens:
            arte, tam, _ = PLANETAS[nome]
            ang = math.radians(35 + num * 137)
            num += 1
            px, py = no_plano(x, y, r_, ang, giro)
            tam = tam * .5 * escala * PLANETA * (1 + .18 * math.sin(ang))  # perspectiva
            g = planeta(arte, px, py, round(tam, 1), f"{pre}-{num}", math.degrees(math.atan2(y - py, x - px)))
            if estado == "parado":
                g += f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{tam + 4:.1f}" fill="none" stroke="#ff9d5c" stroke-width="2.5"/>'
            if math.sin(ang) < 0:
                atras += g
            else:
                frente += g
    sol = 34 * escala * TAMANHO
    estrela = (f'<circle class="aura" cx="{x:.1f}" cy="{y:.1f}" r="{sol * 3:.0f}" fill="url(#h-{pre})"/>'
               f'<image class="estrela" href="@img/{a["sol"]}.png" x="{x - sol:.1f}" y="{y - sol:.1f}" width="{2 * sol:.1f}" height="{2 * sol:.1f}"/>')
    # placa ligada a estrela por um fio
    f1, f2 = (52, 41) if alto else (40, 31)
    largura = max(len(a["nome"]) * f1 * .62, len(quando) * f2 * .56, len(conta) * f2 * .56) + 48
    altura = f1 + 2 * f2 * 1.3 + 36
    lx, ly = x + desloc[0], y + desloc[1]
    esq = min(max(lx - largura / 2, 12), (1400 if alto else 2100) - largura - 12)
    topo = ly - altura / 2
    ax, ay = min(max(x, esq + 20), esq + largura - 20), min(max(y, topo), topo + altura)
    dist = math.hypot(ax - x, ay - y) or 1
    meio = esq + largura / 2
    placa = (f'<line x1="{x + (ax - x) / dist * sol * 1.35:.0f}" y1="{y + (ay - y) / dist * sol * 1.35:.0f}" x2="{ax:.0f}" y2="{ay:.0f}" stroke="#fff" stroke-width="2" opacity=".5"/>'
             f'<g class="placa"><rect x="{esq:.0f}" y="{topo:.0f}" width="{largura:.0f}" height="{altura:.0f}" rx="26" fill="#02040c" fill-opacity=".58" stroke="#fff" stroke-width="2"/>'
             f'<g text-anchor="middle" font-size="{f2}" fill="#e6e9f5"><text x="{meio:.0f}" y="{topo + f1 + 12:.0f}" font-size="{f1}" font-weight="700" fill="#fff">{a["nome"]}</text>'
             f'<text x="{meio:.0f}" y="{topo + f1 + 16 + f2 * 1.15:.0f}">{quando}</text><text x="{meio:.0f}" y="{topo + f1 + 16 + f2 * 2.45:.0f}">{conta}</text></g></g>')
    return (f'<a class="astro{classe}" data-area="{area}" href="{destino}" data-voo="entrar" aria-label="{escape(a["nome"] + ", " + quando + ", " + conta)}">'
            f'<defs><radialGradient id="h-{pre}"><stop offset=".1" stop-color="{a["halo"]}" stop-opacity=".85"/><stop offset=".4" stop-color="{a["halo"]}" stop-opacity=".28"/><stop offset="1" stop-color="{a["halo"]}" stop-opacity="0"/></radialGradient>'
            f'<radialGradient id="e-{pre}"><stop offset="0" stop-color="#02040c" stop-opacity=".68"/><stop offset=".55" stop-color="#02040c" stop-opacity=".5"/><stop offset="1" stop-color="#02040c" stop-opacity="0"/></radialGradient></defs>'
            f'<ellipse cx="{x:.0f}" cy="{y:.0f}" rx="{fora * 1.65:.0f}" ry="{fora * 1.12:.0f}" transform="rotate({graus:.1f} {x:.0f} {y:.0f})" fill="url(#e-{pre})" pointer-events="none"/>'
            f'<ellipse cx="{x:.0f}" cy="{y:.0f}" rx="{max(fora * 1.35, 105 * escala):.0f}" ry="{max(fora * .95, 80 * escala):.0f}" transform="rotate({graus:.1f} {x:.0f} {y:.0f})" fill="transparent"/>'
            f'<g class="corpos">{graos}{orbitas_svg}{atras}{estrela}{frente}</g>{placa}</a>')


def mapa(d, sistemas, alto):
    proximos = {k: prazos_de(d, k) for k in AREAS}
    urgente = min((p[0]["data"] for p in proximos.values() if p), default=None)
    astros = ""
    for k, a in AREAS.items():
        meus = [p for p in d["projetos"] if p["nome"] in a["projetos"] and p["status"] != "concluído"]
        parados = sum(p["status"].startswith("parado") for p in meus)
        p = proximos[k]
        if p:
            quando = "prazo hoje" if p[0]["data"] == d["data"] else "próximo: " + curta(p[0]["data"])
        else:
            quando = "pausado" if meus and all(x["status"] == "pausado" for x in meus) else "sem prazo próximo"
        conta = f'{len(meus)} {"projeto" if len(meus) == 1 else "projetos"}' + (f' · {parados} {"parado" if parados == 1 else "parados"}' if parados else "")
        classe = " urgente" if p and p[0]["data"] == urgente else (" apagado" if quando == "pausado" else "")
        astros += na_galaxia(d, k, f"{sistemas}{k}.html", quando, conta, classe, alto)
    caixa, vira = ("0 130 1400 1850", ' transform="translate(1400 0) rotate(90)"') if alto else ("0 0 2100 1400", "")
    return (f'<svg class="disco {"alto" if alto else "largo"}" viewBox="{caixa}" role="group" aria-label="Galáxia com os sistemas">'
            f'<image class="via" href="@img/galaxia.webp" width="2100" height="1400"{vira}/>{astros}</svg>')


def item_prazo(p):
    return f'<li><strong>{curta(p["data"])} · {escape(p["projeto"])}</strong><span>{escape(p["acao"])}</span></li>'


def item_top(n, t, destino=None):
    miolo = f'<strong>{n}. {escape(t["projeto"])}</strong><span>{(curta(t["prazo"]) + " · ") if t.get("prazo") else ""}{escape(t["acao"])}</span>'
    if destino:
        miolo = f'<a href="{destino}" data-voo="entrar">{miolo}</a>'
    return f'<li><div>{miolo}</div>{icone(t["projeto"], f"t{n}")}</li>'


def galaxia(d, sistemas, arquivo, nav=""):
    top = "".join(item_top(n, t, f'{sistemas}{area_de(t["projeto"])}.html') for n, t in enumerate(d["top3"], 1))
    prazos = "".join(item_prazo(p) for p in sorted(d["prazos"], key=lambda p: p["data"])) or "<li>Nenhum prazo.</li>"
    return pagina(f'Brief de {longa(d["data"])}', f"""{nav}
<div class="topo"><section class="mapa" aria-label="Sistemas"><h1>Galáxia de projetos</h1>{mapa(d, sistemas, False)}{mapa(d, sistemas, True)}</section>
<aside class="painel"><p class="data">{longa(d["data"])}</p><p class="destaque">{escape(d["destaque"])}</p>
<h2>Top 3 do dia</h2><ol class="top">{top}</ol><a href="{arquivo}">Arquivo de dias</a></aside></div>
<section class="bloco um"><h2>Prazos em 7 dias</h2><ul class="lista grade">{prazos}</ul></section>""", "galaxia")


def sistema(d, area, volta, arquivo):
    a = AREAS[area]
    grande, _ = radar(d, False, area)
    pequeno, ordem = radar(d, True, area)
    legenda = "".join(f'<li><strong>{n}</strong>{icone(nome, f"l{n}")}<div><strong>{escape(nome)}</strong><span{" class=w" if estado == "parado" else ""}>{escape(quando)}</span></div></li>'
                      for n, nome, quando, estado in ordem)
    prazos = "".join(item_prazo(p) for p in prazos_de(d, area)) or "<li>Nenhum prazo em 7 dias.</li>"
    top = "".join(item_top(n, t) for n, t in enumerate(d["top3"], 1) if t["projeto"] in a["projetos"])
    top = f'<h2>No Top 3 do dia</h2><ol class="top">{top}</ol>' if top else ""
    todos = "".join(f'<li><strong>{escape(p["nome"])}</strong><span{" class=w" if p["status"].startswith("parado") else ""}>{p["status"]}</span>'
                    + (f'<span>Próxima ação: {escape(p["acao"])}</span>' if p.get("acao") else "") + "</li>"
                    for p in d["projetos"] if p["nome"] in a["projetos"])
    return pagina(f'{a["nome"]} · {longa(d["data"])}', f"""<nav><a class="volta-link" href="{volta}" data-voo="sair">← Galáxia</a></nav>
<div class="topo"><section class="ceu"><h1>Sistema {a["nome"]}</h1>{grande}{pequeno}<ol class="legenda">{legenda}</ol></section>
<aside class="painel"><p class="data">{longa(d["data"])}</p><h2>Prazos em 7 dias</h2><ul class="lista">{prazos}</ul>{top}<a href="{arquivo}">Arquivo de dias</a></aside></div>
<section class="bloco um"><h2>Projetos</h2><ul class="lista grade">{todos}</ul></section>""")


def gravar(caminho, html):
    destino = RAIZ / caminho
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(html.replace("@img/", "../" * caminho.count("/") + "img/"), encoding="utf-8")


def main():
    # valida tudo antes de escrever qualquer pagina
    dias = [carregar(a) for a in sorted((RAIZ / "dados").glob("*.json"), reverse=True)]
    if not dias:
        sys.exit("nenhum dado em dados/")
    for d in dias:
        dia = d["data"]
        gravar(f"dias/{dia}.html", galaxia(d, f"{dia}/", "../arquivo.html", '<nav><a href="../index.html">Hoje</a></nav>'))
        for k in AREAS:
            gravar(f"dias/{dia}/{k}.html", sistema(d, k, f"../{dia}.html", "../../arquivo.html"))
    gravar("index.html", galaxia(dias[0], "sistemas/", "arquivo.html"))
    for k in AREAS:
        gravar(f"sistemas/{k}.html", sistema(dias[0], k, "../index.html", "../arquivo.html"))
    links = "".join(f'<li><a href="dias/{d["data"]}.html">{longa(d["data"])}</a><span>{escape(d["destaque"])}</span></li>' for d in dias)
    gravar("arquivo.html", pagina("Arquivo", f'<nav><a href="index.html">Hoje</a></nav><section class="bloco arq"><h1>Arquivo</h1><ul class="lista">{links}</ul></section>', "arquivo"))
    print(f"ok: {len(dias)} dia(s)")


if __name__ == "__main__":
    main()
