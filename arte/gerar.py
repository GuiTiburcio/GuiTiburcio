"""Gera as imagens do perfil (caixa de pizza) em SVG.

Uso, no Windows com PowerShell 7:  python arte/gerar.py
Os textos viram traço para aparecerem iguais em qualquer computador.
Para mudar um projeto, edite PROJETOS e rode de novo.
"""
import json
import math
import os
import random
import subprocess
import tempfile
from pathlib import Path

PASTA = Path(__file__).resolve().parent

KRAFT, KRAFT_LUZ, VINCO = "#CF9E66", "#D9AC76", "#A87843"
TINTA, MOLHO, PAPEL, CANETA = "#2A170C", "#9E1B16", "#F6E7C8", "#17348F"
MASSA = "#E0A04C"

NOME, TEXTO, MAO = "Bahnschrift SemiBold Condensed", "Bahnschrift SemiCondensed", "Ink Free"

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
  if ($t.ancora -eq 'meio') { $dx = $t.x - $b.X - $b.Width / 2 } elseif ($t.ancora -eq 'inicio') { $dx = $t.x - $b.X }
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
    caneta = f' stroke="{cor}" stroke-width="1"' if fonte == MAO else ""
    return f'<path fill="{cor}"{caneta} d="@@{len(_textos) - 1}@@"/>'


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
def papelao(w, h, semente):
    rnd = random.Random(semente)
    fibras = "".join(
        f"M{rnd.uniform(14, w - 24):.0f} {rnd.uniform(14, h - 14):.0f}l{rnd.uniform(3, 10):.0f} {rnd.uniform(-2, 2):.1f}"
        for _ in range(w * h // 4000))
    return (f'<defs><pattern id="onda" width="9" height="9" patternUnits="userSpaceOnUse">'
            f'<rect width="4" height="9" fill="{KRAFT_LUZ}" opacity=".35"/></pattern></defs>'
            f'<rect x="4" y="4" width="{w - 8}" height="{h - 8}" rx="14" fill="{KRAFT}"/>'
            f'<rect x="4" y="4" width="{w - 8}" height="{h - 8}" rx="14" fill="url(#onda)"/>'
            f'<path d="{fibras}" stroke="{VINCO}" stroke-width="1.2" opacity=".5" fill="none"/>')


def polar(cx, cy, r, graus):
    a = math.radians(graus)
    return cx + r * math.cos(a), cy + r * math.sin(a)


def fatia(cx, cy, r, a0, a1, cor, borda):
    """Fatia com recheio na cor do projeto e borda de massa."""
    def p(raio, a):
        return "%.1f %.1f" % polar(cx, cy, raio, a)
    ri = r - borda
    return (f'<g stroke="{TINTA}" stroke-width="4" stroke-linejoin="round">'
            f'<path fill="{MASSA}" d="M{cx} {cy}L{p(r, a0)}A{r} {r} 0 0 1 {p(r, a1)}Z"/>'
            f'<path fill="{cor}" d="M{cx} {cy}L{p(ri, a0)}A{ri} {ri} 0 0 1 {p(ri, a1)}Z"/></g>')


def recheio(pid, cx, cy, t):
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


# --- tampa da caixa -------------------------------------------------------
def tampa():
    w, h = 1000, 640
    cx, cy, r = 750, 286, 208
    css = ["@keyframes risca{from{stroke-dashoffset:90}}",
           "@keyframes escreve{from{transform:scaleX(0)}}",
           ".v{stroke-dasharray:90;animation:risca .3s ease-out backwards}",
           ".m{transform-origin:56px 0;animation:escreve 1s linear 4s backwards}"]
    sabores, fatias = [], []
    for i, p in enumerate(PROJETOS):
        x, y = 58 + (i % 2) * 210, 390 + (i // 2) * 50
        t = .6 + i * .65
        sabores.append(f'<rect x="{x}" y="{y - 25}" width="28" height="28" rx="3" fill="{PAPEL}" stroke="{TINTA}" stroke-width="3"/>'
                       f'<path class="v" style="animation-delay:{t:.2f}s" d="M{x + 5} {y - 13}l9 11 22-33" fill="none" stroke="{CANETA}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>'
                       + texto(p["nome"], x + 42, y, 32, TINTA))
        passo = 360 / len(PROJETOS)
        meio = -90 - passo / 2 + i * passo
        gx, gy = polar(0, 0, 9, meio)
        fx, fy = polar(0, 0, 70, meio)
        rx, ry = polar(cx, cy, 126, meio)
        css.append(f"@keyframes f{i}{{from{{opacity:0;transform:translate({fx:.0f}px,{fy:.0f}px)}}}}"
                   f".f{i}{{animation:f{i} .5s cubic-bezier(.2,.9,.3,1.15) {t + .25:.2f}s backwards}}")
        fatias.append(f'<g transform="translate({gx:.1f} {gy:.1f})"><g class="f{i}">'
                      + fatia(cx, cy, r, meio - passo / 2, meio + passo / 2, p["cor"], 24)
                      + recheio(p["id"], rx, ry, 86) + "</g></g>")
    css.append("@media(prefers-reduced-motion:reduce){*{animation:none!important}}")
    nomes = ", ".join(p["nome"] for p in PROJETOS)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" aria-label="Gui Tiburcio, futuro engenheiro de computação em Cuiabá. Caixa de pizza com cinco sabores marcados: {nomes}.">'
            f'<style>{"".join(css)}</style>{papelao(w, h, 7)}'
            f'<clipPath id="caixa"><rect x="4" y="4" width="{w - 8}" height="{h - 8}" rx="14"/></clipPath>'
            f'<rect clip-path="url(#caixa)" y="566" width="{w}" height="80" fill="{MOLHO}"/>'
            + texto("Gui", 54, 142, 160, MOLHO, NOME) + texto("Tiburcio", 54, 280, 160, MOLHO, NOME)
            + texto("Futuro engenheiro de computação", 57, 334, 33, TINTA)
            + "".join(sabores)
            + f'<g class="m">{texto("Obs.: entregar com um sorriso", 58, 542, 38, CANETA, MAO)}</g>'
            + f'<circle cx="{cx}" cy="{cy}" r="{r + 24}" fill="{PAPEL}" stroke="{TINTA}" stroke-width="4"/>'
            + "".join(fatias)
            + texto("Afinal, tudo acaba em pizza", w / 2, 613, 38, PAPEL, NOME, "meio") + "</svg>")


# --- lateral da caixa, uma por projeto ------------------------------------
def lateral(i, p):
    w, h = 1000, 236
    cx, cy, r = 620, 118, 356
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" aria-label="{p["nome"]}: {" ".join(p["linhas"])} {p["selo"]}.">'
            + papelao(w, h, 20 + i)
            + f'<clipPath id="c"><rect x="4" y="4" width="{w - 8}" height="{h - 8}" rx="14"/></clipPath>'
            + f'<g clip-path="url(#c)">{fatia(cx, cy, r, -33, 33, p["cor"], 40)}</g>'
            + recheio(p["id"], cx + 225, cy, 138)
            + texto(p["nome"], 44, 88, 82, MOLHO, NOME)
            + texto(p["linhas"][0], 46, 131, 29, TINTA) + texto(p["linhas"][1], 46, 166, 29, TINTA)
            + texto(p["selo"], 46, 208, 29, CANETA, MAO) + "</svg>")


gravar({"caixa.svg": tampa(), **{f'{p["id"]}.svg': lateral(i, p) for i, p in enumerate(PROJETOS)}})
