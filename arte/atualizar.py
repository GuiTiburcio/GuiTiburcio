"""Preenche os desenhos com visitas, acessos registrados e números do Pizza.

Uso (roda sozinho no GitHub Actions):  python arte/atualizar.py <pasta de saída>
Só usa a biblioteca padrão do Python. Os registros são as issues com o título
"Log de acessos"; apagar a issue tira o registro. Do visitante entram só o
nome de usuário e a data, nunca o texto que ele escreveu.
"""
import json
import os
import re
import sys
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

from gerar import MONO, TEMAS

PASTA = Path(__file__).resolve().parent
PERFIL, PIZZA, TITULO = "GuiTiburcio/GuiTiburcio", "GuiTiburcio/Pizza", "log de acessos"
CONTADOR = "https://komarev.com/ghpvc/?username=GuiTiburcio"
DESCONTO = 13  # visitas do próprio Gui e de testes, até 02/12/2026; aumente para descontar mais
CUIABA = timezone(timedelta(hours=-4))
VAZIO = {"visitas": 0, "acessos": [], "pizza": {"commits": 0, "prs": 0, "downloads": 0}}


# --- dados ----------------------------------------------------------------
def api(caminho, metodo="GET", corpo=None):
    req = urllib.request.Request(f"https://api.github.com/{caminho}", method=metodo,
                                 data=json.dumps(corpo).encode() if corpo else None,
                                 headers={"Accept": "application/vnd.github+json", "User-Agent": "perfil"})
    if os.environ.get("GITHUB_TOKEN"):
        req.add_header("Authorization", "Bearer " + os.environ["GITHUB_TOKEN"])
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r), r.headers


def paginas(caminho):
    n = 1
    while True:
        itens, _ = api(f"{caminho}{'&' if '?' in caminho else '?'}per_page=100&page={n}")
        yield from itens
        if len(itens) < 100:
            return
        n += 1


def visitas():
    # o serviço só soma quando a imagem é pedida pelo GitHub; ler daqui não aumenta o número
    with urllib.request.urlopen(urllib.request.Request(CONTADOR, headers={"User-Agent": "perfil"}), timeout=30) as r:
        return int(re.findall(r">([\d.,]+)</text>", r.read().decode())[-1].replace(",", "").replace(".", ""))


def registros():
    """Acessos registrados (o mais novo primeiro) e as issues ainda abertas."""
    vistos, lista, abertas = set(), [], []
    for i in paginas(f"repos/{PERFIL}/issues?state=all&sort=created&direction=asc"):
        u = i.get("user") or {}
        if "pull_request" in i or i["title"].strip().lower() != TITULO or u.get("type") != "User":
            continue
        if i["state"] == "open":
            abertas.append(i["number"])
        if re.fullmatch(r"[A-Za-z0-9-]{1,39}", u["login"]) and u["login"] not in vistos:
            vistos.add(u["login"])
            lista.append([u["login"], i["created_at"]])
    return lista[::-1], abertas


def pizza():
    _, cab = api(f"repos/{PIZZA}/commits?per_page=1")
    ultima = re.search(r'[?&]page=(\d+)>; rel="last"', cab.get("Link", ""))
    # a busca do GitHub devolve 0 para outro repositório com a credencial da rotina; a lista não
    prs = sum(1 for p in paginas(f"repos/{PIZZA}/pulls?state=closed") if p["merged_at"])
    return {"commits": int(ultima[1]) if ultima else 1, "prs": prs,
            "downloads": sum(a["download_count"] for r in paginas(f"repos/{PIZZA}/releases") for a in r["assets"])}


# --- desenho --------------------------------------------------------------
def mono(t, x, y, corpo, cor, ancora="start", peso=400):
    return f'<text x="{x}" y="{y}" font-family="{MONO}" font-size="{corpo}" font-weight="{peso}" fill="{cor}" text-anchor="{ancora}">{t}</text>'


def contador(n, t):
    digitos, partes = f"{n:04d}", ""
    for i, d in enumerate(digitos):
        x = 400 + i * 78
        partes += (f'<rect x="{x}" y="12" width="70" height="96" rx="9" fill="{t["placa"]}" stroke="{t["borda"]}" stroke-width="2"/>'
                   + mono(d, x + 35, 84, 68, t["tinta"], "middle", 600)
                   + f'<path d="M{x} 60h70" stroke="{t["fundo"]}" stroke-width="3"/>')
    return partes


def acessos(lista, t):
    if not lista:
        return mono("Nenhum registro ainda.", 400, 208, 27, t["apoio"]) + mono("O primeiro pode ser o seu.", 400, 248, 27, t["apoio"])
    partes = ""
    for i, (login, data) in enumerate(lista[:3]):
        dia = datetime.fromisoformat(data.replace("Z", "+00:00")).astimezone(CUIABA).strftime("%d/%m/%y")
        curto = login if len(login) <= 22 else login[:21] + "…"
        partes += mono(dia, 400, 208 + i * 40, 27, t["apoio"]) + mono("@" + curto, 560, 208 + i * 40, 27, t["tinta"])
    if len(lista) > 3:
        partes += mono(f"e mais {len(lista) - 3}", 400, 208 + 3 * 40, 27, t["apoio"])
    return partes


def numeros(p, t):
    partes = ""
    for x, n, nome in ((660, p["commits"], "commits"), (800, p["prs"], "PRs"), (960, p["downloads"], "downloads")):
        partes += mono(n, x, 124, 46, t["tinta"], "end", 600) + mono(nome, x, 158, 23, t["apoio"], "end")
    return partes


def escrever(saida, d):
    saida = Path(saida)
    saida.mkdir(parents=True, exist_ok=True)
    for tema, t in TEMAS.items():
        for nome, marcas in (("acesso", {"visitas": contador(max(0, d["visitas"] - DESCONTO), t), "acessos": acessos(d["acessos"], t)}),
                             ("clique", {"pizza": numeros(d["pizza"], t)})):
            svg = (PASTA / f"{nome}-{tema}.svg").read_text(encoding="utf-8")
            for marca, novo in marcas.items():
                svg = re.sub(f"(<!--{marca}-->).*?(<!--/{marca}-->)", lambda m: m[1] + novo + m[2], svg, flags=re.S)
            (saida / f"{nome}-{tema}.svg").write_text(svg, encoding="utf-8", newline="\n")


def main(saida):
    arquivo = Path(saida) / "dados.json"
    antes = json.loads(arquivo.read_text(encoding="utf-8")) if arquivo.exists() else VAZIO
    dados, abertas = dict(antes), []
    try:
        dados["visitas"] = max(visitas(), antes["visitas"])
    except Exception as e:  # serviço de terceiros: se cair, fica o último número
        print("contador indisponível:", e)
    dados["acessos"], abertas = registros()
    dados["pizza"] = pizza()
    escrever(saida, dados)
    arquivo.write_text(json.dumps(dados, indent=1), encoding="utf-8", newline="\n")
    print(json.dumps({**dados, "acessos": len(dados["acessos"])}))
    if os.environ.get("FECHAR") == "1":
        for n in abertas:
            api(f"repos/{PERFIL}/issues/{n}/comments", "POST", {"body": "Acesso registrado. Obrigado pela visita!"})
            api(f"repos/{PERFIL}/issues/{n}", "PATCH", {"state": "closed"})


if __name__ == "__main__":
    main(sys.argv[1])
