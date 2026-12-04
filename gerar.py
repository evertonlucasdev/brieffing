#!/usr/bin/env python3
"""Gera o diario publico a partir de dados/AAAA-MM-DD.json.
Se algum dado violar as regras de privacidade, nada e escrito."""
import json, re, sys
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


CSS = """:root{color-scheme:light dark;--bg:#fff;--ink:#0b0b10;--mute:#5b6168;--rule:#e3e6e8;--green:#00a862;--mist:#eafaf2;--warn:#d9480f}
@media(prefers-color-scheme:dark){:root{--bg:#07130d;--ink:#e9f3ee;--mute:#9fb2a8;--rule:#1f3229;--green:#2fd08a;--mist:#0e2419;--warn:#ff8a4c}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 system-ui,sans-serif}
main{max-width:860px;margin:0 auto;padding:32px 18px 56px}nav{display:flex;gap:18px;flex-wrap:wrap}a{color:var(--green)}
h1{font-size:clamp(28px,5vw,44px);line-height:1.1;margin:6px 0 28px}h2{font-size:20px;margin:36px 0 10px}
.m{color:var(--mute);margin:24px 0 0}.week{display:grid;grid-template-columns:repeat(7,minmax(0,1fr));gap:6px}
.day{border:1px solid var(--rule);border-radius:8px;padding:8px;min-height:104px;font-size:13px;overflow-wrap:anywhere}
.day.now{border:2px solid var(--green)}.day b{display:block;font-size:14px}.ev{background:var(--mist);border-radius:5px;padding:4px 6px;margin-top:6px}
ul,ol{list-style:none;margin:0;padding:0;border-top:1px solid var(--rule)}li{padding:12px 0;border-bottom:1px solid var(--rule)}
li span{color:var(--mute);display:block;font-size:15px}.w{color:var(--warn)}
@media(max-width:640px){.week{grid-template-columns:1fr}.day{min-height:0}}"""


def pagina(titulo, corpo):
    return f"""<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex"><title>{escape(titulo)}</title><style>{CSS}</style></head>
<body><main>
{corpo}
</main></body></html>
"""


def brief(d, nav):
    hoje = date.fromisoformat(d["data"])
    faixa = ""
    for i in range(7):
        dia = (hoje + timedelta(i)).isoformat()
        itens = "".join(f'<div class="ev">{escape(p["projeto"])}</div>' for p in d["prazos"] if p["data"] == dia)
        faixa += f'<div class="day{" now" if i == 0 else ""}"><b>{curta(dia)}</b>{itens}</div>'
    prazos = "".join(f'<li><strong>{curta(p["data"])} · {escape(p["projeto"])}</strong><span>{escape(p["acao"])}</span></li>'
                     for p in sorted(d["prazos"], key=lambda p: p["data"])) or "<li>Nenhum prazo.</li>"
    top = "".join(f'<li><strong>{n}. {escape(t["projeto"])}{" · " + curta(t["prazo"]) if t.get("prazo") else ""}</strong><span>{escape(t["acao"])}</span></li>'
                  for n, t in enumerate(d["top3"], 1))
    todos = "".join(f'<li><strong>{escape(p["nome"])}</strong><span{" class=w" if p["status"].startswith("parado") else ""}>{p["status"]}</span>'
                    + (f'<span>Próxima ação: {escape(p["acao"])}</span>' if p.get("acao") else "") + "</li>"
                    for p in d["projetos"])
    return pagina(f'Brief de {longa(d["data"])}', f"""{nav}
<p class="m">{longa(d["data"])}</p><h1>{escape(d["destaque"])}</h1>
<h2>A semana</h2><div class="week">{faixa}</div>
<h2>Prazos em 7 dias</h2><ul>{prazos}</ul>
<h2>Top 3 do dia</h2><ol>{top}</ol>
<h2>Projetos</h2><ul>{todos}</ul>""")


def main():
    # valida tudo antes de escrever qualquer pagina
    dias = [carregar(a) for a in sorted((RAIZ / "dados").glob("*.json"), reverse=True)]
    if not dias:
        sys.exit("nenhum dado em dados/")
    (RAIZ / "dias").mkdir(exist_ok=True)
    for d in dias:
        nav = '<nav><a href="../index.html">Hoje</a><a href="../arquivo.html">Arquivo</a></nav>'
        (RAIZ / "dias" / f'{d["data"]}.html').write_text(brief(d, nav), encoding="utf-8")
    (RAIZ / "index.html").write_text(brief(dias[0], '<nav><a href="arquivo.html">Arquivo de dias</a></nav>'), encoding="utf-8")
    links = "".join(f'<li><a href="dias/{d["data"]}.html">{longa(d["data"])}</a><span>{escape(d["destaque"])}</span></li>' for d in dias)
    (RAIZ / "arquivo.html").write_text(pagina("Arquivo", f'<nav><a href="index.html">Hoje</a></nav><h1>Arquivo</h1><ul>{links}</ul>'), encoding="utf-8")
    print(f"ok: {len(dias)} dia(s)")


if __name__ == "__main__":
    main()
