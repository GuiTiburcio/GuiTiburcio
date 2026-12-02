"""Gera as imagens do perfil (terno, gravata e circuito) em SVG.

Uso, no Windows com PowerShell 7:  python arte/gerar.py
Os textos viram traço para aparecerem iguais em qualquer computador.
Para mudar um projeto, edite PROJETOS e rode de novo.
"""
import json
import math
import os
import subprocess
import tempfile
from pathlib import Path

PASTA = Path(__file__).resolve().parent

CAMISA, LISTRA = "#DDE7F3", "#C6D5E8"
TERNO, LAPELA, NOITE = "#1B2945", "#26375A", "#101A2E"
BRANCO, COBRE, COBRE_LUZ, VINHO = "#FBFCFE", "#A5541D", "#E9A86B", "#74192F"

NOME, TEXTO, COTA = "Bodoni MT Condensed", "Bahnschrift SemiCondensed", "Cascadia Mono SemiBold"

PROJETOS = [
    dict(id="pizza", nome="Pizza", cor="#2F6BFF", selo="Código aberto, em prévia",
         linhas=["Conversor de arquivos para Windows.", "Segure Ctrl, arraste e solte no formato."]),
    dict(id="roots", nome="Roots", cor="#476024", selo="Código fechado",
         linhas=["Mostra a saúde do computador e explica", "o que fazer, até para quem é leigo."]),
    dict(id="graveto", nome="Graveto", cor="#C4622D", selo="Protótipo, código fechado",
         linhas=["Lista de presentes com Pix: cada convidado", "traz um graveto e o ninho fica pronto."]),
    dict(id="agencia", nome="Site de agência", cor="#2B2440", selo="Em construção, código fechado",
         linhas=["Página para uma agência de marketing,", "com animações feitas em GSAP."]),
    dict(id="prospeccao", nome="Prospecção", cor="#D9261C", selo="Código fechado",
         linhas=["Sistema para uma agência acompanhar leads,", "mensagens prontas e eventos da região."]),
]

# --- texto em traço -------------------------------------------------------
_textos = []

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
  $b = $g.GetBounds(); $dx = $t.x
  if ($t.ancora -eq 'meio') { $dx = $t.x - $b.X - $b.Width / 2 } elseif ($t.ancora -eq 'fim') { $dx = $t.x - $b.X - $b.Width } elseif ($t.ancora -eq 'inicio') { $dx = $t.x - $b.X }
  $p = $g.PathPoints; $k = $g.PathTypes; $sb = [Text.StringBuilder]::new()
  for ($i = 0; $i -lt $p.Length; $i++) {
    $n = { param($q) ($q.X + $dx).ToString('0.#', $ic) + ' ' + ($q.Y + $t.y).ToString('0.#', $ic) }
    switch ($k[$i] -band 7) {
      0 { [void]$sb.Append('M' + (& $n $p[$i])) }
      1 { [void]$sb.Append('L' + (& $n $p[$i])) }
      3 { [void]$sb.Append('C' + (& $n $p[$i]) + ' ' + (& $n $p[$i+1]) + ' ' + (& $n $p[$i+2])); $i += 2 }
    }
    if ($k[$i] -band 128) { [void]$sb.Append('Z') }
  }
  [pscustomobject]@{ d = $sb.ToString(); largura = $b.Width }
}
ConvertTo-Json @($res) -Compress | Set-Content $saida -Encoding utf8
"""


def texto(t, x, y, corpo, cor, fonte=TEXTO, ancora="inicio"):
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
            svg = svg.replace(f"@@{i}@@", tracos[i]["d"])
        (PASTA / nome).write_text(svg, encoding="utf-8", newline="\n")
        print(nome, len(svg) // 1024, "KB")


# --- peças ----------------------------------------------------------------
def polar(cx, cy, r, graus):
    a = math.radians(graus)
    return cx + r * math.cos(a), cy + r * math.sin(a)


def tecido(w, h):
    """Camisa social listrada, com a costura na borda."""
    return (f'<defs><pattern id="listra" width="14" height="14" patternUnits="userSpaceOnUse">'
            f'<rect width="14" height="14" fill="{CAMISA}"/><rect width="4" height="14" fill="{LISTRA}"/></pattern></defs>'
            f'<rect width="{w}" height="{h}" rx="14" fill="url(#listra)"/>'
            f'<rect x="11" y="11" width="{w - 22}" height="{h - 22}" rx="7" fill="none" stroke="{TERNO}" stroke-width="2" stroke-dasharray="11 7" opacity=".45"/>')


def broche(p, cx, cy, r):
    return (f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{p["cor"]}" stroke="{COBRE_LUZ}" stroke-width="{r / 8:.1f}"/>'
            + simbolo(p["id"], cx, cy, r * 1.15))


def simbolo(pid, cx, cy, t):
    """Símbolo de cada projeto, centrado em (cx, cy), com t px de tamanho."""
    if pid == "pizza":  # o menu circular
        partes = []
        for i in range(6):
            a0, a1 = -120 + i * 60 + 4, -60 + i * 60 - 4
            x = ["%.1f %.1f" % polar(0, 0, r, a) for r, a in ((50, a0), (50, a1), (22, a1 - 3), (22, a0 + 3))]
            partes.append(f'<path d="M{x[0]}A50 50 0 0 1 {x[1]}L{x[2]}A22 22 0 0 0 {x[3]}Z" '
                          f'fill="#fff" opacity="{1 if i == 1 else .42}"/>')
        return f'<g transform="translate({cx:.1f} {cy:.1f}) scale({t / 100:.3f})">{"".join(partes)}<circle r="14" fill="#fff"/></g>'
    if pid == "roots":  # símbolo do Roots
        return (f'<g transform="translate({cx:.1f} {cy:.1f}) scale({t / 30:.3f}) translate(-16 -16)">'
                '<path d="M25,8 C18,0 3,7 3,18 C3,27 12,31 21,27 C26,24 29,18 27,13" fill="none" stroke="#E3CA91" stroke-width="1.7" stroke-linecap="round"/>'
                '<path d="M9,24 C1,13 16,6 27,9 C22,12 25,22 13,23 L9,24 Z" fill="#D9E5A6"/></g>')
    if pid == "graveto":  # ninho de gravetos com um ovo
        return (f'<g transform="translate({cx:.1f} {cy:.1f}) scale({t / 100:.3f})" stroke-linecap="round" fill="none">'
                '<ellipse cx="0" cy="-12" rx="17" ry="23" fill="#fff"/>'
                '<path d="M-46 2L40 12M46 0L-42 14M-38 22L36 26M38 16L-30 32M-22 38L26 36" stroke="#3B1D0E" stroke-width="9"/>'
                '<path d="M-46 2L40 12M46 0L-42 14M-38 22L36 26M38 16L-30 32M-22 38L26 36" stroke="#F3D29B" stroke-width="5"/></g>')
    if pid == "agencia":  # janela de navegador
        return (f'<g transform="translate({cx:.1f} {cy:.1f}) scale({t / 100:.3f})">'
                '<rect x="-46" y="-36" width="92" height="72" rx="8" fill="#fff"/>'
                '<path d="M-46-18H46" stroke="#2B2440" stroke-width="5"/>'
                '<g fill="#2B2440"><circle cx="-35" cy="-27" r="3.5"/><circle cx="-24" cy="-27" r="3.5"/><circle cx="-13" cy="-27" r="3.5"/>'
                '<rect x="-34" y="-6" width="40" height="9" rx="2"/><rect x="-34" y="9" width="28" height="6" rx="2" opacity=".5"/>'
                '<rect x="-34" y="20" width="20" height="8" rx="4"/><path d="M14 28V8h20v20Z" opacity=".5"/></g></g>')
    return (f'<g transform="translate({cx:.1f} {cy:.1f}) scale({t / 100:.3f})">'  # ponto no mapa
            '<path fill="#fff" fill-rule="evenodd" d="M0 50C-20 22-34 6-34-14a34 34 0 0 1 68 0C34 6 20 22 0 50ZM0-28a14 14 0 1 0 0 28 14 14 0 0 0 0-28Z"/></g>')


# --- capa -----------------------------------------------------------------
def capa():
    w, h = 1000, 620
    css = ["@keyframes trilha{from{stroke-dashoffset:100}}",
           ".t{stroke-dasharray:100;animation:trilha 1.6s ease-in-out .3s backwards}",
           "@keyframes prega{from{opacity:0;transform:scale(1.9)}}",
           ".b{transform-box:fill-box;transform-origin:center;animation:prega .35s ease-out backwards}",
           "@media(prefers-reduced-motion:reduce){*{animation:none!important}}"]
    espelho = 'transform="translate(1460 0) scale(-1 1)"'
    lado = (f'<path fill="{TERNO}" d="M466 640C470 500 462 396 538 352C590 324 640 306 664 250C660 350 660 520 652 640Z"/>'
            f'<path d="M520 640C524 560 526 500 518 442" fill="none" stroke="{NOITE}" stroke-width="4"/>'
            f'<path fill="{LAPELA}" stroke="{NOITE}" stroke-width="3" stroke-linejoin="round" d="M664 246C634 268 618 292 612 318L578 396L618 408L594 436C606 506 630 570 652 640C664 520 666 400 672 300Z"/>')
    colarinho = f'<path fill="{BRANCO}" stroke="{TERNO}" stroke-width="3" stroke-linejoin="round" d="M664 226C660 244 654 258 648 270L686 352L730 296C706 278 682 252 664 226Z"/>'
    fone = (f'<g transform="rotate(24 640 262)"><rect x="612" y="222" width="50" height="84" rx="22" fill="{NOITE}"/>'
            f'<rect x="604" y="232" width="20" height="64" rx="10" fill="{COBRE_LUZ}"/></g>')
    # trilhas de circuito bordadas na gravata
    trilhas = ["M731 404V452L712 471V520", "M744 400V470L760 486V552", "M735 596V548L744 535V500"]
    furos = [(712, 520), (760, 552), (744, 500)]
    frouxa = (f'<g transform="rotate(-4 730 350)"><path fill="{VINHO}" stroke="{NOITE}" stroke-width="3" stroke-linejoin="round" d="M716 384H750L788 566L735 612L688 566Z"/>'
              f'<g fill="none" stroke="{COBRE_LUZ}" stroke-width="4" stroke-linejoin="round">'
              + "".join(f'<path class="t" pathLength="100" d="{d}"/>' for d in trilhas) + "</g>"
              + "".join(f'<circle cx="{x}" cy="{y}" r="6" fill="{VINHO}" stroke="{COBRE_LUZ}" stroke-width="4"/>' for x, y in furos)
              + f'<path fill="#8C2440" stroke="{NOITE}" stroke-width="3" stroke-linejoin="round" d="M702 334Q732 326 764 334L750 386H716Z"/></g>')
    lugares = [(628, 356), (832, 356), (622, 452), (838, 452), (548, 500)]
    broches, lista = [], []
    for i, p in enumerate(PROJETOS):
        x, y = 78 + (i % 2) * 180, 428 + (i // 2) * 56
        broches.append(f'<g class="b" style="animation-delay:{1.5 + i * .22:.2f}s">{broche(p, *lugares[i], 25)}</g>')
        lista.append(broche(p, x, y, 20) + texto(p["nome"], x + 30, y + 10, 29, TERNO))
    nomes = ", ".join(p["nome"] for p in PROJETOS)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" aria-label="Gui Tiburcio, futuro engenheiro de computação. Blazer aberto, gravata frouxa com trilhas de circuito, fone no pescoço e um broche por projeto: {nomes}.">'
            f'<style>{"".join(css)}</style>{tecido(w, h)}'
            f'<clipPath id="q"><rect width="{w}" height="{h}" rx="14"/></clipPath><g clip-path="url(#q)"><g transform="translate(990 640) scale(.95) translate(-990 -654)">'
            f'<path d="M636 262C640 164 820 164 824 262" fill="none" stroke="{NOITE}" stroke-width="20"/>'
            f'<path d="M664 228C690 196 770 196 796 228L730 310Z" fill="#AEBFD6" stroke="{TERNO}" stroke-width="3"/>'
            f'<path fill="{BRANCO}" d="M664 250L730 300L796 250L812 640H648Z"/>'
            f'<path d="M730 300V640" stroke="{LISTRA}" stroke-width="4"/>'
            f'{lado}<g {espelho}>{lado}</g>'
            f'<path d="M690 322L716 346M770 322L746 346" stroke="{VINHO}" stroke-width="24"/>'
            f'{colarinho}<g {espelho}>{colarinho}</g>{frouxa}{fone}<g {espelho}>{fone}</g>{"".join(broches)}</g></g>'
            # cota de desenho técnico: a folga do nó
            f'<path fill="none" stroke="{COBRE}" stroke-width="3" d="M751 302L868 118H962"/><circle cx="751" cy="302" r="6" fill="{COBRE}"/>'
            + texto("folga: 4 cm", 962, 103, 28, COBRE, COTA, "fim")
            + texto("Gui", 50, 160, 176, TERNO, NOME) + texto("Tiburcio", 50, 308, 176, TERNO, NOME)
            + texto("Futuro engenheiro de computação", 56, 366, 31, COBRE)
            + "".join(lista) + "</svg>")


# --- gravata, uma por projeto ---------------------------------------------
def gravata(p):
    w, h = 1000, 224
    forma = "M566 112L664 26L1010 58V166L664 198Z"
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" aria-label="{p["nome"]}: {" ".join(p["linhas"])} {p["selo"]}.">'
            + tecido(w, h)
            + f'<defs><pattern id="e" width="46" height="46" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><g opacity=".38">{simbolo(p["id"], 23, 23, 21)}</g></pattern>'
            f'<clipPath id="q"><rect width="{w}" height="{h}" rx="14"/></clipPath></defs>'
            f'<g clip-path="url(#q)" stroke-linejoin="round"><path d="{forma}" fill="{NOITE}" opacity=".22" transform="translate(5 9)"/>'
            f'<path d="{forma}" fill="{p["cor"]}"/><path d="{forma}" fill="url(#e)" stroke="{NOITE}" stroke-width="4"/></g>'
            + broche(p, 748, 112, 60)
            + texto(p["nome"], 42, 92, 84, TERNO, NOME)
            + texto(p["linhas"][0], 44, 131, 28, TERNO) + texto(p["linhas"][1], 44, 164, 28, TERNO)
            + texto(p["selo"], 44, 199, 21, COBRE, COTA) + "</svg>")


gravar({"capa.svg": capa(), **{f'{p["id"]}.svg': gravata(p) for p in PROJETOS}})
