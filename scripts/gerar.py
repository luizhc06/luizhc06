"""Desenha os SVGs de assets/ em ASCII: quase tudo cinza, um violeta só nos detalhes.

Uso: pip install fonttools brotli pillow && python scripts/gerar.py

O texto fica como <text> em fonte monoespaçada do sistema (o GitHub não carrega
fonte externa dentro de SVG, mas a monoespaçada do sistema sempre existe). Cada
linha leva textLength, então as colunas batem em qualquer sistema.
"""
import io
import math
import random
from pathlib import Path

from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from PIL import Image, ImageDraw, ImageFont

RAIZ = Path(__file__).resolve().parent
SAIDA = RAIZ.parent / "assets"

FUNDO = "#0a0a0d"
APAGADO, CINZA, CLARO, BRANCO = "#3b3b46", "#6f6f7d", "#a9a9b6", "#ecebf2"
VIOLETA = "#b8a6ff"
MONO = "ui-monospace,SFMono-Regular,Menlo,Consolas,'DejaVu Sans Mono','Liberation Mono',monospace"
RAMPA = " .,:;+=*#%@"
CW = 0.6  # largura do caractere em relação ao corpo da fonte

CSS = f"""text{{font-family:{MONO};white-space:pre}}
.q{{opacity:0;animation:q 2.4s steps(1) infinite}}.q0{{opacity:1}}
@keyframes q{{0%{{opacity:1}}16.66%{{opacity:0}}}}
.cursor{{animation:pisca 1.1s steps(1) infinite}}@keyframes pisca{{50%{{opacity:0}}}}
@media(prefers-reduced-motion:reduce){{*{{animation:none!important}}}}"""


def esc(t):
    return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def linha(txt, x, y, tam, cor, extra=""):
    """Uma linha de texto travada na grade: cada caractere ocupa exatamente tam*CW."""
    if not txt.strip():
        return ""
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{tam}" fill="{cor}" textLength="{len(txt) * tam * CW:.1f}" '
            f'lengthAdjust="spacingAndGlyphs" xml:space="preserve"{extra}>{esc(txt)}</text>')


def svg(nome, w, h, titulo, corpo, folga=0):
    """Fundo escuro sempre, para o tema claro do GitHub não apagar o texto. folga: vão entre colunas no README."""
    f = f'<rect x="{folga}" width="{w - 2 * folga}" height="{h}" rx="8" fill="{FUNDO}"/>'
    (SAIDA / f"{nome}.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img">'
        f"<title>{esc(titulo)}</title><style>{CSS}</style>{f}{corpo}</svg>\n",
        encoding="utf-8", newline="\n")


def camadas(grade, x, y, tam, alt, cores):
    """grade: linhas de (caractere, nível). Um <text> por linha e por nível, para colorir sem tspan."""
    out = []
    for i, fila in enumerate(grade):
        for nivel, cor in enumerate(cores):
            s = "".join(c if n == nivel else " " for c, n in fila).rstrip()
            out.append(linha(s, x, y + i * alt, tam, cor))
    return "".join(out)


def buraco(cols, rows, fase, seed=3):
    """Buraco negro de lado, com disco de acreção e o arco do disco de trás dobrado por cima."""
    rnd = random.Random(seed)
    grade = []
    for j in range(rows):
        fila = []
        for i in range(cols):
            # célula é duas vezes mais alta que larga: corrige para o círculo sair redondo
            x = (i - cols / 2 + .5) / (cols / 2) * 2.9
            y = (j - rows / 2 + .5) / (rows / 2) * 2.9 * (rows * 2 / cols)
            r = math.hypot(x, y)
            ang = math.atan2(y, x)
            v = 0.0
            # anel de fótons e o disco de trás, dobrado por cima do horizonte
            if r >= 1:
                v = max(v, math.exp(-((r - 1.12) / .1) ** 2) * (.95 if y < 0 else .6))
                if y < .1:
                    v = max(v, math.exp(-((r - 1.42) / .16) ** 2) * .55 * (.75 + .25 * math.cos(2 * ang + fase)))
            # disco inclinado, quase de lado: a metade da frente passa na frente do horizonte
            yd = (y + x * .12) / .3
            rd = math.hypot(x, yd)
            if 1.25 < rd < 2.85 and (r >= 1 or yd > 0):
                giro = .65 + .35 * math.cos(3 * math.atan2(yd, x) - fase)
                v = max(v, (1 - abs(rd - 1.85)) * giro * (1.2 if x < 0 else 1))
            if r < 1 and v < .06:
                fila.append((" ", 0))
                continue
            if v < .06:
                fila.append(("*" if rnd.random() < .006 else "." if rnd.random() < .02 else " ", 0))
                continue
            k = min(len(RAMPA) - 1, max(1, int(v * (len(RAMPA) - 1) + .5)))
            fila.append((RAMPA[k], 0 if v < .3 else 1 if v < .6 else 2 if v < .85 else 3))
        grade.append(fila)
    return grade


def letreiro(txt, cols, aspecto=2.0):
    """Rasteriza o texto na Unbounded e devolve a grade em ASCII pela cobertura de cada célula."""
    f = instantiateVariableFont(TTFont(RAIZ / "fonts" / "unbounded.woff2"), {"wght": 900})
    f.flavor = None
    buf = io.BytesIO()
    f.save(buf)
    fonte = ImageFont.truetype(io.BytesIO(buf.getvalue()), 400)
    x0, y0, x1, y1 = fonte.getbbox(txt)
    img = Image.new("L", (x1 - x0, y1 - y0), 0)
    ImageDraw.Draw(img).text((-x0, -y0), txt, font=fonte, fill=255)
    cw = img.width / cols
    rows = round(img.height / (cw * aspecto))
    ch = img.height / rows
    grade = []
    for j in range(rows):
        fila = []
        for i in range(cols):
            cel = img.crop((int(i * cw), int(j * ch), int((i + 1) * cw), int((j + 1) * ch)))
            v = sum(cel.get_flattened_data()) / (255 * max(1, cel.width * cel.height))
            c = " " if v < .08 else RAMPA[min(len(RAMPA) - 1, 1 + int(v * (len(RAMPA) - 2) + .5))]
            fila.append((c, min(3, j * 4 // rows)))
        grade.append(fila)
    return grade


def hero():
    w, h, tam = 1200, 300, 10
    alt = tam * 1.15
    cols, rows = 78, 24
    # seis quadros do disco girando; sem movimento, fica só o primeiro
    quadros = "".join(
        f'<g class="q q{k}" style="animation-delay:{k * .4 - 2.4:.1f}s">'
        + camadas(buraco(cols, rows, k * 2 * math.pi / 18), 26, 22, tam, alt, [APAGADO, CINZA, CLARO, BRANCO])
        + "</g>" for k in range(6))
    nome = letreiro("RIZU", 104)
    ny = 58
    corpo = quadros + camadas(nome, 520, ny, tam, alt, [BRANCO, BRANCO, CLARO, CINZA])
    base = ny + len(nome) * alt + 30
    cargo, sub = "dev full stack", " · web · apps · integrações · agentes de IA"
    x = 520 + 3 * 16 * CW
    corpo += linha("~$", 520, base, 16, VIOLETA) + linha(cargo, x, base, 16, BRANCO)
    corpo += linha(sub, x + len(cargo) * 16 * CW, base, 16, CINZA)
    corpo += f'<rect class="cursor" x="{x + (len(cargo + sub) + 1) * 16 * CW:.1f}" y="{base - 13}" width="9" height="16" fill="{VIOLETA}"/>'
    svg("hero", w, h, f"Rizu, {cargo}: web, apps, integrações e agentes de IA", corpo)


def titulo(nome, comando):
    w, h, tam = 820, 30, 15
    corpo = linha("~$", 6, 21, tam, VIOLETA) + linha(comando, 6 + 3 * tam * CW, 21, tam, CLARO)
    svg(nome, w, h, comando, corpo, folga=4)


PROJETOS = [
    ("insurge", "Insurge", "Software sob medida contra o genérico."),
    ("orbyta", "Orbyta", "ERP em que cada área é um planeta."),
    ("torque", "Torque", "Ordem de serviço para oficina."),
    ("rizu", "Rizu", "Meu site: discos, animes e rádio."),
    ("solenne", "Solenne", "Minha IA pessoal, no Discord."),
    ("quorum", "Quorum", "Conselho de IAs que revisa software."),
    ("ghostframe", "ghostframe", "Frames gerados para VR, em alpha."),
]


def caixa(w, miolo, tam):
    """Caixa +---+ em volta das linhas de miolo [[(texto, cor), ...], ...]. A folga de 4 px nos lados é o vão entre colunas."""
    cols = int((w - 24) / (tam * CW))
    x, alt = (w - cols * tam * CW) / 2, tam * 1.3
    out = [linha("+" + "-" * (cols - 2) + "+", x, tam + 2, tam, APAGADO)]
    for i, partes in enumerate(miolo):
        y = tam + 2 + (i + 1) * alt
        out.append(linha("|" + " " * (cols - 2) + "|", x, y, tam, APAGADO))
        cx = x + 2 * tam * CW
        for t, cor in partes:
            out.append(linha(t[:cols - 4], cx, y, tam, cor))
            cx += len(t) * tam * CW
    out.append(linha("+" + "-" * (cols - 2) + "+", x, tam + 2 + (len(miolo) + 1) * alt, tam, APAGADO))
    return "".join(out), tam + 2 + (len(miolo) + 1) * alt + tam * .5


def projeto(chave, nome, frase, w=410, sufixo=""):
    corpo, h = caixa(w, [[("> ", VIOLETA), (nome.lower(), BRANCO)], [("  " + frase, CINZA)]], 13)
    svg(f"projeto-{chave}{sufixo}", w, round(h), f"{nome}: {frase}", corpo, folga=4)


def projeto_celular(chave, nome, frase, w=205):
    corpo, h = caixa(w, [[("> ", VIOLETA), (nome.lower(), BRANCO)]], 13)
    svg(f"projeto-{chave}-celular", w, round(h), f"{nome}: {frase}", corpo, folga=4)


STACK = [
    ("dev e gestão", "visual studio · github · obsidian · workspace"),
    ("monitoramento", "zabbix · grafana · unifi · aruba"),
    ("infra", "omv · virtualbox · proxmox"),
    ("telefonia", "issabel · asterisk · microsip · glpi"),
    ("segurança", "openvpn · bitdefender · pfsense · fortinet"),
    ("no dia a dia", "cachyos · niri · noctalia · windows 11"),
]


def stack():
    w = 820
    corpo, h = caixa(w, [[(f"{g:<16}", CINZA), (f, CLARO)] for g, f in STACK], 14)
    svg("stack", w, round(h), "; ".join(f"{g}: {f}" for g, f in STACK), corpo, folga=4)


if __name__ == "__main__":
    hero()
    titulo("titulo-projetos", "ls projetos/")
    titulo("titulo-stack", "cat stack.txt")
    for p in PROJETOS:
        if p is not PROJETOS[0]:  # o primeiro usa a versão larga
            projeto(*p)
        projeto_celular(*p, w=410 if p is PROJETOS[0] else 205)
    projeto(*PROJETOS[0], w=820, sufixo="-largo")  # sete projetos: o primeiro fecha a grade
    stack()
