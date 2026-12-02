"""Gera o desenho do perfil: um par trançado que vai do conector ao clique.

Uso, no Windows com PowerShell 7:  python arte/gerar.py
Os textos viram traço para aparecerem iguais em qualquer computador.
Para mudar o conteúdo, edite LEMA, QUEM, BIO, CAMADAS, PROJETOS e FIM e rode de novo.
As visitas, o log de acessos e os números do Pizza entram depois, por atualizar.py.
"""
import json
import math
import os
import subprocess
import tempfile
from pathlib import Path

PASTA = Path(__file__).resolve().parent
FORTE, LEVE = "Segoe UI Variable Display Semib", "Segoe UI Variable Text"
TEMAS = {"escuro": dict(tinta="#F0F6FC", apoio="#9DA7B3", fio="#F0883E", branco="#FFF1E5", fundo="#0D1117", placa="#161B22", borda="#3D444D"),
         "claro": dict(tinta="#1F2328", apoio="#59636E", fio="#C4560B", branco="#FFFFFF", fundo="#FFFFFF", placa="#F6F8FA", borda="#D1D9E0")}

LEMA = "Problema que se repete é um programa querendo nascer."
QUEM = "Do outro lado da tecnologia"
BIO = ["Tem o Gui, de Cuiabá. Cuido de infraestrutura e redes,",
       "desenvolvo software e transformo gargalo em automação.",
       "Se você der risada no meio da conversa, melhor ainda."]

CAMADAS = [
    ("Rede", ["MikroTik, UniFi, VLAN, WireGuard,", "firewall, failover e telefonia IP"]),
    ("Servidor", ["Linux, Proxmox, Docker, Active Directory"]),
    ("Segurança", ["Segmentação e menor privilégio", "Em estudo: Wazuh e TryHackMe"]),
    ("DevOps", ["Git, GitHub Actions, CodeQL,", "testes automatizados e Vercel"]),
    ("Windows", ["PowerShell, Win32 e diagnóstico"]),
    ("Programa", ["C#, .NET 10, WPF, NativeAOT, Direct2D"]),
    ("Web", ["TypeScript, JavaScript, React, Next.js,", "NestJS, GSAP, PostgreSQL e Supabase"]),
]

# nome, pergunta que ele responde, situação, linhas de código por linguagem (contadas em 02/12/2026)
PROJETOS = [
    ("Roots", "“Por que meu computador está lento?”", "Diagnóstico do PC", {"C#": 36260, "XAML": 5776, "Scripts": 342}),
    ("Enlace", "“O que eu dou de presente?”", "Casamento com Pix, protótipo", {"TypeScript": 6311, "SQL": 656, "CSS": 596, "JavaScript": 106}),
    ("Site de agência", "“Vocês têm site?”", "Em construção", {"JavaScript": 1569, "CSS": 900, "HTML": 586}),
    ("Prospecção", "“Quem eu procuro hoje?”", "Contatos de uma agência", {"HTML": 1946, "TypeScript": 131, "SQL": 35}),
]
FIM = ("Pizza", "“Como eu mudo o formato disto?”", "Segure Ctrl, arraste e clique no formato.", "Código aberto, em prévia")

L, X, PASSO, AMP = 1000, 64, 36, 8.5  # largura, posição do cabo, meia volta da trança, abertura

CONTORNO = r"""
param($entrada, $saida)
Add-Type -AssemblyName System.Drawing
$ic = [Globalization.CultureInfo]::InvariantCulture
$itens = Get-Content $entrada -Raw -Encoding utf8 | ConvertFrom-Json
$fmt = [Drawing.StringFormat]::GenericTypographic
$res = foreach ($t in $itens) {
  $f = [Drawing.FontFamily]::new($t.fonte)
  if ($f.Name -ne $t.fonte) { throw "Fonte ausente: $($t.fonte)" }
  $alt = $f.GetCellAscent(0) * $t.corpo / $f.GetEmHeight(0)
  $g = [Drawing.Drawing2D.GraphicsPath]::new()
  $g.AddString($t.texto, $f, 0, [float]$t.corpo, [Drawing.PointF]::new(0, -$alt), $fmt)
  $b = $g.GetBounds()
  if ($t.ancora -eq 'letra') {
    # posição da letra dentro da frase: o fim dela é o fim do trecho que termina nela
    $q = [Drawing.Drawing2D.GraphicsPath]::new()
    $q.AddString($t.trecho, $f, 0, [float]$t.corpo, [Drawing.PointF]::new(0, -$alt), $fmt)
    $r = $q.GetBounds()
  }
  $dx = switch ($t.ancora) { 'letra' { $t.x + $r.Width - $b.X - $b.Width } 'fim' { $t.x - $b.X - $b.Width } 'meio' { $t.x - $b.X - $b.Width / 2 } default { $t.x - $b.X } }
  $p = $g.PathPoints; $k = $g.PathTypes; $sb = [Text.StringBuilder]::new()
  $n = { param($q) ($q.X + $dx).ToString('0.#', $ic) + ' ' + ($q.Y + $t.y).ToString('0.#', $ic) }
  for ($i = 0; $i -lt $p.Length; $i++) {
    switch ($k[$i] -band 7) {
      0 { [void]$sb.Append('M' + (& $n $p[$i])) }
      1 { [void]$sb.Append('L' + (& $n $p[$i])) }
      3 { [void]$sb.Append('C' + (& $n $p[$i]) + ' ' + (& $n $p[$i+1]) + ' ' + (& $n $p[$i+2])); $i += 2 }
    }
    if ($k[$i] -band 128) { [void]$sb.Append('Z') }
  }
  $sb.ToString()
}
ConvertTo-Json @($res) -Compress | Set-Content $saida -Encoding utf8
"""
_textos = []


def texto(t, x, y, corpo, cor, fonte=LEVE, ancora="inicio", trecho=""):
    _textos.append(dict(texto=t, x=x, y=y, corpo=corpo, fonte=fonte, ancora=ancora, trecho=trecho))
    return f'<path fill="{cor}" d="@@{len(_textos) - 1}@@"/>'


def gravar(arquivos):
    with tempfile.TemporaryDirectory() as tmp:
        ent, sai, ps = (os.path.join(tmp, n) for n in ("e.json", "s.json", "c.ps1"))
        Path(ent).write_text(json.dumps(_textos), encoding="utf-8")
        Path(ps).write_text(CONTORNO, encoding="utf-8-sig")
        subprocess.run(["pwsh", "-NoProfile", "-File", ps, ent, sai], check=True)
        tracos = json.loads(Path(sai).read_text(encoding="utf-8-sig"))
    for nome, svg in arquivos.items():
        for i in reversed(range(len(tracos))):
            svg = svg.replace(f"@@{i}@@", tracos[i])
        (PASTA / nome).write_text(svg, encoding="utf-8", newline="\n")
        print(nome, len(svg) // 1024, "KB")


# --- cabo -----------------------------------------------------------------
def linha(pontos):
    return "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in pontos)


def trancado(centro, t, fase=0.0, solta=0.0):
    """Dois fios trançados em volta de uma linha central; `solta` junta as pontas no fim."""
    dist = [0.0]
    for (x0, y0), (x1, y1) in zip(centro, centro[1:]):
        dist.append(dist[-1] + math.hypot(x1 - x0, y1 - y0))
    total, fios = dist[-1], ([], [])
    for i, (x, y) in enumerate(centro):
        (xa, ya), (xb, yb) = centro[max(i - 1, 0)], centro[min(i + 1, len(centro) - 1)]
        m = math.hypot(xb - xa, yb - ya)
        nx, ny = -(yb - ya) / m, (xb - xa) / m
        a = AMP * (min(1, (total - dist[i]) / solta) if solta else 1) * math.cos(math.pi * (dist[i] + fase) / PASSO)
        fios[0].append((x + nx * a, y + ny * a))
        fios[1].append((x - nx * a, y - ny * a))

    def cheio(d):
        return f'<path d="{d}" stroke="{t["fundo"]}" stroke-width="9"/><path d="{d}" stroke="{t["fio"]}" stroke-width="5.5"/>'

    def listrado(d):
        return f'<path d="{d}" stroke="{t["fio"]}" stroke-width="5.5"/><path d="{d}" stroke="{t["branco"]}" stroke-width="3"/>'
    # o fio cheio passa por cima em um cruzamento sim, outro não
    por_cima, trecho = "", []
    for i, s in enumerate(dist):
        volta = ((s + fase) / PASSO) % 2
        if .25 < volta < .75:
            trecho.append(fios[0][i])
        elif trecho:
            por_cima += linha(trecho)
            trecho = []
    return (f'<g fill="none" stroke-linecap="butt" stroke-linejoin="round"><path d="{linha(fios[0])}" stroke="{t["fio"]}" stroke-width="5.5"/>'
            + f'<path d="{linha(fios[1])}" stroke="{t["fundo"]}" stroke-width="9"/>' + listrado(linha(fios[1]))
            + (cheio(por_cima) if por_cima else "") + "</g>")


MONO = "ui-monospace,SFMono-Regular,Consolas,Menlo,monospace"

CSS = ("@keyframes p{0%{stroke-dashoffset:4;opacity:1}99%{opacity:1}to{stroke-dashoffset:-100;opacity:0}}"
       ".p{stroke-dasharray:4 300;opacity:0;animation:p var(--d) linear var(--i)}"
       "@keyframes a{from{transform:scale(.4)}60%{transform:scale(1.5)}}"
       ".a{transform-box:fill-box;transform-origin:center;animation:a .5s ease-out backwards}"
       "@keyframes c{from{opacity:.9;transform:scale(.2)}to{opacity:0;transform:scale(1)}}"
       ".c{transform-box:fill-box;transform-origin:center;opacity:0;animation:c .9s ease-out 5.1s 2}"
       "@keyframes s{from{transform:translateY(450px);animation-timing-function:cubic-bezier(.3,.6,.25,1)}14%,to{transform:none}}"
       ".s{animation:s 7s 3 backwards}"
       "@media(prefers-reduced-motion:reduce){*{animation:none!important}}")


def svg(h, rotulo, corpo):
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {L} {h}" role="img" aria-label="{rotulo}"><style>{CSS}</style>{corpo}</svg>'


def embaralhar(antes, palavra, x, y, corpo, t):
    """Cada letra corre num trilho vertical: passam duas cópias na cor do fio e a letra pousa."""
    passo, meio, letras = 150, math.ceil(len(palavra) / 2), ""
    for i, c in enumerate(palavra):
        traco = texto(c, x, y, corpo, "currentColor", FORTE, "letra", antes + palavra[:i + 1])
        atraso = .5 + (i // 2 if i % 2 else meio * .55 + i / 2) * .07
        copias = "".join(f'<use href="#s{i}" y="{-passo * k}" color="{t["tinta"] if k == 3 else t["fio"]}"/>' for k in (1, 2, 3))
        letras += f'<g class="s" style="animation-delay:{atraso:.2f}s"><g id="s{i}">{traco}</g>{copias}</g>'
    return (f'<clipPath id="trilho"><rect x="0" y="{y - 112}" width="{L}" height="{passo}"/></clipPath>'
            f'<g clip-path="url(#trilho)" color="{t["tinta"]}">{letras}</g>')


def barra(linguagens, x, y, largura, t):
    """Faixa com a proporção de cada linguagem e a legenda embaixo."""
    total, dx, partes, legenda = sum(linguagens.values()), x, "", []
    for i, (nome, n) in enumerate(linguagens.items()):
        w = largura * n / total
        partes += f'<rect x="{dx:.1f}" y="{y}" width="{max(w - 3, 1.5):.1f}" height="6" rx="2" fill="{t["fio"]}" opacity="{(1, .6, .35, .2)[i]}"/>'
        dx += w
        if i < 2:
            legenda.append(f"{nome} {100 * n / total:.0f}%")
    mil = f"{total:,}".replace(",", ".")
    return (partes + texto(", ".join(legenda), x, y + 37, 26, t["apoio"])
            + texto(f"{mil} linhas", x + largura, y + 37, 26, t["apoio"], LEVE, "fim"))


def no(y, t, atraso):
    return (f'<circle cx="{X}" cy="{y}" r="15" fill="{t["fundo"]}" stroke="{t["tinta"]}" stroke-width="4"/>'
            f'<circle class="a" style="animation-delay:{atraso:.2f}s" cx="{X}" cy="{y}" r="6" fill="{t["fio"]}"/>')


def caminho(t):
    y, partes, nos = 418, [], []
    nos.append((y - 14, 0))
    partes.append(texto(QUEM, 150, y, 42, t["tinta"], FORTE))
    for i, frase in enumerate(BIO):
        partes.append(texto(frase, 150, y + 50 + i * 42, 31, t["apoio"]))
    y += 218
    for nome, itens in CAMADAS:
        nos.append((y - 14, 0))
        partes.append(texto(nome, 150, y, 42, t["tinta"], FORTE) + "".join(texto(f, 400, y - 1 + i * 38, 30, t["apoio"]) for i, f in enumerate(itens)))
        y += 34 + 38 * len(itens)
    y += 24
    for nome, pergunta, situacao, linguagens in PROJETOS:
        nos.append((y - 13, 1))
        partes.append(texto(nome, 400, y, 42, t["tinta"], FORTE) + texto(situacao, 960, y, 26, t["apoio"], LEVE, "fim")
                      + texto(pergunta, 400, y + 42, 30, t["apoio"]) + barra(linguagens, 400, y + 64, 560, t))
        y += 168
    h = math.ceil((y - 40) / (2 * PASSO)) * 2 * PASSO
    topo, tempo = 112, 3.6
    cabo = [(X, s) for s in range(topo, h + 1, 4)] + ([(X, h)] if (h - topo) % 4 else [])
    desenho = trancado(cabo, t, fase=topo)
    for yn, proj in nos:
        atraso = .2 + tempo * (yn - topo) / (h - topo)
        if proj:
            desenho += f'<path d="M{X + 14} {yn}H366" stroke="{t["fio"]}" stroke-width="2" opacity=".55"/><circle class="a" style="animation-delay:{atraso:.2f}s" cx="372" cy="{yn}" r="7" fill="{t["fio"]}"/>'
        desenho += no(yn, t, atraso)
    pinos = "".join(f"M{X - 21 + i * 6} 22v18" for i in range(8))
    conector = (f'<g fill="none" stroke="{t["tinta"]}" stroke-width="4" stroke-linejoin="round"><path fill="{t["fundo"]}" d="M{X - 31} 12h62v66h-12v34h-38v-34h-12z"/>'
                f'<path stroke="{t["fio"]}" stroke-width="3" d="{pinos}"/><path d="M{X - 12} 78v-24h24v24"/></g>')
    pulso = f'<path class="p" style="--d:{tempo}s;--i:.2s" pathLength="100" d="M{X} {topo}V{h}" fill="none" stroke="{t["tinta"]}" stroke-width="9" stroke-linecap="round"/>'
    titulo = (texto("Do cabo", 144, 116, 138, t["tinta"], FORTE) + texto("ao", 144, 254, 138, t["tinta"], FORTE)
              + embaralhar("ao ", "clique", 144, 254, 138, t) + texto(LEMA, 150, 338, 31, t["apoio"]))
    rotulo = ("Do cabo ao clique. " + LEMA + " " + QUEM + ": " + " ".join(BIO) + " "
              + " ".join(f"{n}: {' '.join(i)}." for n, i in CAMADAS) + " " + " ".join(f"{n}, {s}: {q}" for n, q, s, _ in PROJETOS))
    return h, svg(h, rotulo, desenho + conector + titulo + "".join(partes) + pulso)


def acesso(t, h0):
    """Contador de visitas e log de acessos. Os dados entram entre os marcadores, por atualizar.py."""
    h = 10 * PASSO
    centro = [(X, s) for s in range(0, h + 1, 4)]
    corpo = (trancado(centro, t, fase=h0) + no(46, t, 3.8) + no(196, t, 3.9)
             + texto("Visitas", 150, 60, 42, t["tinta"], FORTE) + texto("a este perfil", 150, 98, 28, t["apoio"])
             + "<!--visitas--><!--/visitas-->"
             + texto("Log de", 150, 210, 42, t["tinta"], FORTE) + texto("acessos", 150, 256, 42, t["tinta"], FORTE)
             + texto("Registrar acesso", 150, 302, 25, t["fio"])
             + "<!--acessos--><!--/acessos-->")
    return h, svg(h, "Contador de visitas e log de acessos. Clique para registrar o seu.", corpo)


def clique(t, h0):
    nome, pergunta, como, situacao = FIM
    h, centro = 384, []
    centro += [(X, s) for s in range(0, 151, 3)]
    centro += [(X + 60 - 60 * math.cos(a), 150 + 60 * math.sin(a)) for a in (math.pi / 2 * i / 30 for i in range(1, 31))]
    centro += [(s, 210) for s in range(X + 63, 470, 3)]
    centro += [(470 + 46 * math.sin(a), 164 + 46 * math.cos(a)) for a in (math.pi / 2 * i / 24 for i in range(0, 25))]
    centro += [(516, s) for s in range(161, 145, -3)]
    seta = "M0 0V62L15 48L26 73L38 68L27 43H47Z"
    corpo = (trancado(centro, t, fase=h0, solta=70)
             + f'<path class="p" style="--d:.9s;--i:4.3s" pathLength="100" d="{linha(centro)}" fill="none" stroke="{t["tinta"]}" stroke-width="9" stroke-linecap="round"/>'
             + texto(nome, 144, 160, 150, t["tinta"], FORTE)
             + f'<circle class="c" cx="484" cy="76" r="44" fill="none" stroke="{t["fio"]}" stroke-width="5"/>'
             + f'<path transform="translate(484 76)" d="{seta}" fill="{t["tinta"]}" stroke="{t["fundo"]}" stroke-width="4" stroke-linejoin="round"/>'
             + texto(pergunta, 150, 282, 34, t["tinta"]) + texto(como, 150, 330, 31, t["apoio"])
             + texto(situacao, 150, 372, 28, t["apoio"]) + "<!--pizza--><!--/pizza-->")
    return svg(h, f"{nome}: {pergunta} {como} {situacao}.", corpo)


if __name__ == "__main__":
    import atualizar
    saida = {}
    for tema, cores in TEMAS.items():
        altura, saida[f"caminho-{tema}.svg"] = caminho(cores)
        soma, saida[f"acesso-{tema}.svg"] = acesso(cores, altura)
        saida[f"clique-{tema}.svg"] = clique(cores, altura + soma)
    gravar(saida)
    atualizar.escrever(PASTA, atualizar.VAZIO)
