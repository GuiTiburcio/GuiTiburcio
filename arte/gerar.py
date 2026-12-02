"""Gera o desenho do perfil: um par trançado que vai do conector ao clique.

Uso, no Windows com PowerShell 7:  python arte/gerar.py
Os textos viram traço para aparecerem iguais em qualquer computador.
Para mudar o conteúdo, edite CAMADAS e FIM e rode de novo.
"""
import json
import math
import os
import subprocess
import tempfile
from pathlib import Path

PASTA = Path(__file__).resolve().parent
FORTE, LEVE = "Segoe UI Variable Display Semib", "Segoe UI Variable Text"
TEMAS = {"escuro": dict(tinta="#F0F6FC", apoio="#9DA7B3", fio="#F0883E", branco="#FFF1E5", fundo="#0D1117"),
         "claro": dict(tinta="#1F2328", apoio="#59636E", fio="#C4560B", branco="#FFFFFF", fundo="#FFFFFF")}

# camada, o que entra nela, projetos (nome, a pergunta que ele responde, situação)
CAMADAS = [
    ("Rede", "MikroTik, VLAN, VPN e telefonia", []),
    ("Servidor", "Linux, Proxmox e Active Directory", []),
    ("Segurança", "Wazuh e TryHackMe, em estudo", []),
    ("Windows", "Diagnóstico, PowerShell e implantação", []),
    ("Web", "JavaScript, TypeScript e React", [
        ("Enlace", "“O que eu dou de presente?”", "Casamento com Pix, protótipo"),
        ("Site de agência", "“Vocês têm site?”", "Em construção"),
        ("Prospecção", "“Quem eu procuro hoje?”", "Contatos de uma agência")]),
    ("Programa", "C# e .NET", [
        ("Roots", "“Por que meu computador está lento?”", "Diagnóstico do PC")]),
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
  $dx = if ($t.ancora -eq 'fim') { $t.x - $b.X - $b.Width } else { $t.x - $b.X }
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


def texto(t, x, y, corpo, cor, fonte=LEVE, ancora="inicio"):
    _textos.append(dict(texto=t, x=x, y=y, corpo=corpo, fonte=fonte, ancora=ancora))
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


CSS = ("@keyframes p{0%{stroke-dashoffset:4;opacity:1}99%{opacity:1}to{stroke-dashoffset:-100;opacity:0}}"
       ".p{stroke-dasharray:4 300;opacity:0;animation:p var(--d) linear var(--i)}"
       "@keyframes a{from{transform:scale(0)}60%{transform:scale(1.5)}}"
       ".a{transform-box:fill-box;transform-origin:center;animation:a .5s ease-out backwards}"
       "@keyframes c{from{opacity:.9;transform:scale(.2)}to{opacity:0;transform:scale(1)}}"
       ".c{transform-box:fill-box;transform-origin:center;opacity:0;animation:c .9s ease-out 4.1s 2}"
       "@media(prefers-reduced-motion:reduce){*{animation:none!important}}")


def svg(h, rotulo, corpo):
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {L} {h}" role="img" aria-label="{rotulo}"><style>{CSS}</style>{corpo}</svg>'


def caminho(t):
    y, partes, nos = 426, [], []
    for nome, itens, projetos in CAMADAS:
        nos.append((y - 14, 0))
        partes.append(texto(nome, 150, y, 42, t["tinta"], FORTE) + texto(itens, 400, y - 1, 31, t["apoio"]))
        y += 78
        for p, pergunta, situacao in projetos:
            nos.append((y - 13, 1))
            partes.append(texto(p, 400, y, 42, t["tinta"], FORTE) + texto(situacao, 960, y, 28, t["apoio"], LEVE, "fim")
                          + texto(pergunta, 400, y + 43, 31, t["apoio"]))
            y += 120
        y += 16 if projetos else 0
    h = math.ceil((y - 30) / (2 * PASSO)) * 2 * PASSO
    topo = 112
    tempo = 3.2
    cabo = [(X, s) for s in range(topo, h + 1, 3)] + [(X, h)]
    desenho = trancado(cabo, t, fase=topo)
    for yn, proj in nos:
        atraso = f'style="animation-delay:{.2 + tempo * (yn - topo) / (h - topo):.2f}s"'
        if proj:
            desenho += f'<path d="M{X + 14} {yn}H366" stroke="{t["fio"]}" stroke-width="2" opacity=".55"/><circle class="a" {atraso} cx="372" cy="{yn}" r="7" fill="{t["fio"]}"/>'
        desenho += f'<circle cx="{X}" cy="{yn}" r="15" fill="{t["fundo"]}" stroke="{t["tinta"]}" stroke-width="4"/><circle class="a" {atraso} cx="{X}" cy="{yn}" r="6" fill="{t["fio"]}"/>'
    pinos = "".join(f"M{X - 21 + i * 6} 22v18" for i in range(8))
    conector = (f'<g fill="none" stroke="{t["tinta"]}" stroke-width="4" stroke-linejoin="round"><path fill="{t["fundo"]}" d="M{X - 31} 12h62v66h-12v34h-38v-34h-12z"/>'
                f'<path stroke="{t["fio"]}" stroke-width="3" d="{pinos}"/><path d="M{X - 12} 78v-24h24v24"/></g>')
    pulso = f'<path class="p" style="--d:{tempo}s;--i:.2s" pathLength="100" d="M{X} {topo}V{h}" fill="none" stroke="{t["tinta"]}" stroke-width="9" stroke-linecap="round"/>'
    titulo = (texto("Do cabo", 144, 116, 138, t["tinta"], FORTE) + texto("ao clique", 144, 250, 138, t["tinta"], FORTE)
              + texto("Problema que se repete vira programa.", 150, 322, 37, t["apoio"]))
    rotulo = "Do cabo ao clique. Problema que se repete vira programa. " + " ".join(
        f"{n}: {i}." + "".join(f" {p}, {s}: {q}" for p, q, s in ps) for n, i, ps in CAMADAS)
    return h, svg(h, rotulo, desenho + conector + titulo + "".join(partes) + pulso)


def clique(t, h0):
    nome, pergunta, como, situacao = FIM
    h, centro = 346, []
    centro += [(X, s) for s in range(0, 151, 3)]
    centro += [(X + 60 - 60 * math.cos(a), 150 + 60 * math.sin(a)) for a in (math.pi / 2 * i / 30 for i in range(1, 31))]
    centro += [(s, 210) for s in range(X + 63, 470, 3)]
    centro += [(470 + 46 * math.sin(a), 164 + 46 * math.cos(a)) for a in (math.pi / 2 * i / 24 for i in range(0, 25))]
    centro += [(516, s) for s in range(161, 145, -3)]
    seta = "M0 0V62L15 48L26 73L38 68L27 43H47Z"
    corpo = (trancado(centro, t, fase=h0, solta=70)
             + f'<path class="p" style="--d:.9s;--i:3.35s" pathLength="100" d="{linha(centro)}" fill="none" stroke="{t["tinta"]}" stroke-width="9" stroke-linecap="round"/>'
             + texto(nome, 144, 160, 150, t["tinta"], FORTE)
             + f'<circle class="c" cx="484" cy="76" r="44" fill="none" stroke="{t["fio"]}" stroke-width="5"/>'
             + f'<path transform="translate(484 76)" d="{seta}" fill="{t["tinta"]}" stroke="{t["fundo"]}" stroke-width="4" stroke-linejoin="round"/>'
             + texto(pergunta, 150, 282, 34, t["tinta"]) + texto(como, 150, 330, 31, t["apoio"])
             + texto(situacao, 960, 160, 28, t["apoio"], LEVE, "fim"))
    return svg(h, f"{nome}: {pergunta} {como} {situacao}.", corpo)


saida = {}
for tema, cores in TEMAS.items():
    altura, desenho = caminho(cores)
    saida[f"caminho-{tema}.svg"] = desenho
    saida[f"clique-{tema}.svg"] = clique(cores, altura)
gravar(saida)
