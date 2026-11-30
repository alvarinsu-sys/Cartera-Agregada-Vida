# -*- coding: utf-8 -*-
"""Genera DOSIER_TECNICO_Obligaciones_Agregadas.pdf.
Uso: python dosier.py <carpeta_temporal>"""
import json, math, sys, pathlib, hashlib, datetime as dt
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import mathtext
from matplotlib.font_manager import FontProperties
from PIL import Image as PILImage
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm, mm
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_JUSTIFY, TA_CENTER, TA_LEFT
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer, Table, TableStyle, Image,
                                PageBreak, KeepTogether, CondPageBreak, NextPageTemplate)
from reportlab.platypus.tableofcontents import TableOfContents
from reportlab.lib.fonts import addMapping

from diccionario import DICCIONARIO, REGLAS
from motor import TABLAS_INFO, Mortalidad, cargar_tablas

AQUI = pathlib.Path(__file__).resolve().parent
RAIZ = AQUI.parent
TMP = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else AQUI / "_build")
TMP.mkdir(parents=True, exist_ok=True)
SALIDA = RAIZ / "DOSIER_TECNICO_Obligaciones_Agregadas.pdf"
VERSION = "1.0"
FECHA = "29/10/2026"

# ---------------------------------------------------------------- fuentes
FD = pathlib.Path(matplotlib.get_data_path()) / "fonts" / "ttf"
pdfmetrics.registerFont(TTFont("DV", str(FD / "DejaVuSans.ttf")))
pdfmetrics.registerFont(TTFont("DV-B", str(FD / "DejaVuSans-Bold.ttf")))
pdfmetrics.registerFont(TTFont("DV-I", str(FD / "DejaVuSans-Oblique.ttf")))
pdfmetrics.registerFont(TTFont("DV-BI", str(FD / "DejaVuSans-BoldOblique.ttf")))
pdfmetrics.registerFont(TTFont("DVS", str(FD / "DejaVuSerif.ttf")))
pdfmetrics.registerFont(TTFont("DVS-B", str(FD / "DejaVuSerif-Bold.ttf")))
pdfmetrics.registerFont(TTFont("DVS-I", str(FD / "DejaVuSerif-Italic.ttf")))
pdfmetrics.registerFont(TTFont("DVS-BI", str(FD / "DejaVuSerif-BoldItalic.ttf")))
for fam, (r, b, i, bi) in {"DV": ("DV", "DV-B", "DV-I", "DV-BI"), "DVS": ("DVS", "DVS-B", "DVS-I", "DVS-BI")}.items():
    addMapping(fam, 0, 0, r); addMapping(fam, 1, 0, b); addMapping(fam, 0, 1, i); addMapping(fam, 1, 1, bi)

AZUL = colors.HexColor("#1F3A5F")
AZUL2 = colors.HexColor("#3B6EA5")
GRIS = colors.HexColor("#5B6470")
FONDO = colors.HexColor("#F2F5F9")
AMBAR = colors.HexColor("#FFF6E0")
ROJO = colors.HexColor("#A33A3A")

st = {}
st["body"] = ParagraphStyle("body", fontName="DVS", fontSize=9.6, leading=13.6, alignment=TA_JUSTIFY, spaceAfter=5)
st["small"] = ParagraphStyle("small", parent=st["body"], fontSize=8.2, leading=10.8, alignment=TA_LEFT, spaceAfter=0)
st["cell"] = ParagraphStyle("cell", fontName="DV", fontSize=7.6, leading=9.6, alignment=TA_LEFT)
st["cellb"] = ParagraphStyle("cellb", parent=st["cell"], fontName="DV-B")
st["cellh"] = ParagraphStyle("cellh", parent=st["cell"], fontName="DV-B", textColor=colors.white)
st["h1"] = ParagraphStyle("h1", fontName="DV-B", fontSize=16, leading=20, textColor=AZUL, spaceBefore=6, spaceAfter=10)
st["h2"] = ParagraphStyle("h2", fontName="DV-B", fontSize=12, leading=15, textColor=AZUL, spaceBefore=10, spaceAfter=5)
st["h3"] = ParagraphStyle("h3", fontName="DV-B", fontSize=10, leading=13, textColor=AZUL2, spaceBefore=7, spaceAfter=3)
st["bullet"] = ParagraphStyle("bullet", parent=st["body"], leftIndent=14, bulletIndent=4, spaceAfter=2)
st["nota"] = ParagraphStyle("nota", parent=st["body"], fontName="DV", fontSize=8.6, leading=11.8, alignment=TA_LEFT)
st["caption"] = ParagraphStyle("caption", parent=st["small"], alignment=TA_CENTER, textColor=GRIS, spaceBefore=2, spaceAfter=8)
st["toc1"] = ParagraphStyle("toc1", fontName="DV-B", fontSize=10, leading=15, leftIndent=0)
st["toc2"] = ParagraphStyle("toc2", fontName="DV", fontSize=9, leading=12.5, leftIndent=16)
st["toc3"] = ParagraphStyle("toc3", fontName="DV", fontSize=8.2, leading=11, leftIndent=32, textColor=GRIS)
st["h3c"] = ParagraphStyle("h3c", fontName="DV-B", fontSize=11, leading=14, textColor=AZUL2, spaceBefore=12, spaceAfter=4)
st["lab"] = ParagraphStyle("lab", fontName="DV-B", fontSize=9.2, leading=12.5, textColor=AZUL, spaceBefore=5, spaceAfter=1)
st["q"] = ParagraphStyle("q", parent=st["body"], fontName="DVS-B", spaceAfter=1, leftIndent=10)
st["a"] = ParagraphStyle("a", parent=st["body"], leftIndent=10)

ANCHO = A4[0] - 4.2 * cm


# ---------------------------------------------------------------- utilidades
def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def P(t, s="body"):
    return Paragraph(t, st[s])


def B(items):
    return [Paragraph(t, st["bullet"], bulletText="•") for t in items]


ERRORES_F = []
matplotlib.rcParams["mathtext.fontset"] = "stix"


def F(tex, size=11.5, ancho_max=None):
    """Fórmula renderizada con mathtext como imagen."""
    h = hashlib.md5((tex + str(size)).encode()).hexdigest()[:12]
    ruta = TMP / f"f_{h}.png"
    if not ruta.exists():
        try:
            mathtext.math_to_image(f"${tex}$", str(ruta), prop=FontProperties(size=size), dpi=300, format="png")
        except ValueError as e:
            ERRORES_F.append(str(e).strip().splitlines()[-1] + "  ←  " + tex[:90])
            return Spacer(1, 1)
    w, hh = PILImage.open(ruta).size
    wpt, hpt = w / 300 * 72, hh / 300 * 72
    am = ancho_max or ANCHO
    if wpt > am:
        hpt *= am / wpt
        wpt = am
    im = Image(str(ruta), width=wpt, height=hpt)
    im.hAlign = "CENTER"
    return im


def FF(*texs, size=11.5):
    out = [Spacer(1, 2)]
    for t in texs:
        out += [F(t, size), Spacer(1, 4)]
    return out


def caja(flow, color=FONDO, borde=AZUL2):
    t = Table([[flow]], colWidths=[ANCHO])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), color), ("BOX", (0, 0), (-1, -1), 0.6, borde),
                           ("LEFTPADDING", (0, 0), (-1, -1), 8), ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                           ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
    return t


def NOTA(texto, titulo="Nota", color=FONDO):
    return KeepTogether([Spacer(1, 3), caja(Paragraph(f"<b>{titulo}.</b> {texto}", st["nota"]), color), Spacer(1, 6)])


def T(filas, anchos, cab=True, font=None, zebra=True, repeat=1, aligns=None):
    data = []
    for i, f in enumerate(filas):
        fila = []
        for j, c in enumerate(f):
            if isinstance(c, (Paragraph, Image, Table)):
                fila.append(c)
            else:
                sty = st["cellh"] if (cab and i == 0) else st["cell"]
                if font:
                    sty = ParagraphStyle("f", parent=sty, fontSize=font, leading=font * 1.25)
                if aligns and aligns[j] == "R" and not (cab and i == 0):
                    sty = ParagraphStyle("r", parent=sty, alignment=2)
                fila.append(Paragraph(str(c), sty))
        data.append(fila)
    t = Table(data, colWidths=[a * ANCHO for a in anchos], repeatRows=repeat if cab else 0)
    t.spaceAfter = 7
    s = [("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#B8C2CE")), ("VALIGN", (0, 0), (-1, -1), "TOP"),
         ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4),
         ("TOPPADDING", (0, 0), (-1, -1), 2.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5)]
    if cab:
        s.append(("BACKGROUND", (0, 0), (-1, 0), AZUL))
    if zebra:
        for i in range(1 if cab else 0, len(data)):
            if i % 2 == 0:
                s.append(("BACKGROUND", (0, i), (-1, i), FONDO))
    t.setStyle(TableStyle(s))
    return t


def fnum(v, d=2):
    s = f"{v:,.{d}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


class Doc(BaseDocTemplate):
    def __init__(self, fn, **kw):
        super().__init__(fn, pagesize=A4, leftMargin=2.1 * cm, rightMargin=2.1 * cm, topMargin=2.2 * cm,
                         bottomMargin=2 * cm, title="Dosier técnico · Cartera agregada de vida",
                         author="Álvaro Insua Muñoz", subject="Seguros de Vida · MCAF UC3M", **kw)
        fr = Frame(self.leftMargin, self.bottomMargin, self.width, self.height, id="n")
        self.addPageTemplates([PageTemplate(id="portada", frames=[fr], onPage=self.portada),
                               PageTemplate(id="normal", frames=[fr], onPage=self.pagina)])
        self.h1n = 0

    def portada(self, c, d):
        pass

    def pagina(self, c, d):
        c.saveState()
        c.setFont("DV", 7.5)
        c.setFillColor(GRIS)
        c.drawString(2.1 * cm, A4[1] - 1.35 * cm, "Dosier técnico · Cartera agregada de vida · Álvaro Insua Muñoz")
        c.drawRightString(A4[0] - 2.1 * cm, A4[1] - 1.35 * cm, f"Versión {VERSION} · {FECHA}")
        c.setStrokeColor(colors.HexColor("#C9D2DC"))
        c.line(2.1 * cm, A4[1] - 1.5 * cm, A4[0] - 2.1 * cm, A4[1] - 1.5 * cm)
        c.drawString(2.1 * cm, 1.2 * cm, "MCAF · UC3M · Seguros de Vida")
        c.drawRightString(A4[0] - 2.1 * cm, 1.2 * cm, f"Página {d.page}")
        c.restoreState()

    def afterFlowable(self, f):
        if isinstance(f, Paragraph) and getattr(f, "_toc", None):
            lvl, txt = f._toc
            key = f"k{id(f)}"
            self.canv.bookmarkPage(key)
            self.canv.addOutlineEntry(txt, key, level=lvl, closed=lvl > 0)
            self.notify("TOCEntry", (lvl, txt, self.page, key))


H1N = [0]
H2N = [0]


def H1(t):
    H1N[0] += 1
    H2N[0] = 0
    txt = f"{H1N[0]}. {t}"
    p = Paragraph(txt, st["h1"])
    p._toc = (0, txt)
    return [CondPageBreak(9 * cm), p]


def H2(t):
    H2N[0] += 1
    txt = f"{H1N[0]}.{H2N[0]} {t}"
    p = Paragraph(txt, st["h2"])
    p._toc = (1, txt)
    return [CondPageBreak(4 * cm), p]


def HA(t):  # anexo
    p = Paragraph(t, st["h1"])
    p._toc = (0, t)
    return [PageBreak(), p]


def H3(t):
    return [Paragraph(t, st["h3"])]


H3N = [0]


def H3C(t):
    """Concepto de la guía: título numerado con entrada de tercer nivel en el índice."""
    H3N[0] += 1
    txt = f"{H1N[0]}.{H2N[0]}.{H3N[0]} {t}"
    p = Paragraph(txt, st["h3c"])
    p._toc = (2, txt)
    return [CondPageBreak(4.5 * cm), p]


def guia_conceptos():
    """Capítulo «Guía de conceptos»: la explicación extensa de cada concepto (scripts/conceptos.py)."""
    from conceptos import CONCEPTOS
    S = []
    S += H1("Guía de conceptos: explicaciones detalladas")
    S.append(P("Este capítulo explica, uno por uno, los conceptos de la herramienta que pueden generar dudas. Cada concepto existe en "
               "<b>tres niveles</b>, escritos desde una misma fuente (<i>scripts/conceptos.py</i>) para que no se contradigan:"))
    S += B(["<b>En una frase</b>: el texto del botón «?» que aparece junto al concepto en su apartado de la herramienta.",
            "<b>En un párrafo</b>: la ficha del glosario de la pestaña «Bases técnicas».",
            "<b>Explicación completa</b>: lo que sigue en este capítulo, con qué es, para qué sirve, cómo se calcula aquí, cómo se interpreta, "
            "fórmulas, ejemplos numéricos y preguntas frecuentes."])
    S.append(P("Los ejemplos usan la cartera de prueba <i>05_cartera_grande</i> (4.529 contratos valorados sobre 4.134 personas, valoración "
               "a 31/12/2026, interés global del 3 % y tablas según contrato), salvo que se indique otra. Los capítulos 2 a 12 contienen "
               "las definiciones formales; este capítulo está pensado para leerse de forma independiente."))
    filas = [["Concepto", "Dónde aparece en la herramienta", "Grupo"]]
    for c in CONCEPTOS:
        filas.append([c["nombre"], c["apartado"], c["grupo"].split(" · ")[0]])
    S.append(T(filas, [0.5, 0.36, 0.14]))
    grupos = []
    for c in CONCEPTOS:
        if c["grupo"] not in grupos:
            grupos.append(c["grupo"])
    for g in grupos:
        S += H2(g.split(" · ", 1)[1] if " · " in g else g)
        H3N[0] = 0
        for c in [c for c in CONCEPTOS if c["grupo"] == g]:
            S += H3C(c["nombre"])
            S.append(P(f"<b>Dónde aparece:</b> {esc(c['apartado'])}.", "small"))
            S.append(Spacer(1, 3))
            S.append(caja(Paragraph(f"<b>En una frase.</b> {esc(c['breve'])}", st["nota"])))
            S.append(Spacer(1, 4))
            S.append(Paragraph("En un párrafo", st["lab"]))
            S.append(P(esc(c["media"])))
            for tit, txt in c.get("larga", []):
                S.append(Paragraph(esc(tit), st["lab"]))
                S.append(P(esc(txt)))
            if c.get("formulas"):
                S.append(Paragraph("Fórmulas", st["lab"]))
                S += FF(*c["formulas"], size=10.5)
            if c.get("dudas"):
                S.append(Paragraph("Preguntas frecuentes", st["lab"]))
                for q, a in c["dudas"]:
                    S.append(Paragraph(f"¿ {esc(q).lstrip('¿').strip()}" if not q.startswith("¿") else esc(q), st["q"]))
                    S.append(Paragraph(esc(a), st["a"]))
    return S


# ---------------------------------------------------------------- figuras
def fig_tablas():
    ruta = TMP / "fig_tablas.png"
    mort = Mortalidad(cargar_tablas())
    fig, axs = plt.subplots(1, 2, figsize=(9, 3.4), sharey=True)
    edades = list(range(0, 121))
    for ax, s, tit in ((axs[0], "H", "Hombres"), (axs[1], "M", "Mujeres")):
        for code, col, ls in (("PER2020_Ind_2o", "#2a78d6", "-"), ("PASEM2020_General_2o", "#c2410c", "-"),
                              ("PER2020_Ind_1er", "#2a78d6", ":"), ("PASEM2020_NoRel_1er", "#c2410c", ":"),
                              ("PE80", "#555555", "--")):
            w = mort.omega(code)
            qs = [mort.q(code, s, x, 1960) for x in edades if x < w]
            ax.semilogy(edades[:len(qs)], qs, ls, color=col, lw=1.2, label=code.replace("_", " "))
        ax.set_title(tit + " (PER: nacidos en 1960)", fontsize=9)
        ax.set_xlabel("edad x", fontsize=8)
        ax.grid(alpha=.25)
        ax.tick_params(labelsize=7)
    axs[0].set_ylabel("q_x (escala log)", fontsize=8)
    axs[1].legend(fontsize=6.5, loc="lower right")
    fig.tight_layout()
    fig.savefig(ruta, dpi=220)
    plt.close(fig)
    return ruta


def fig_pr():
    """Las tres subcarteras del ejemplo del cap. 2.4 con la aproximación normal."""
    ruta = TMP / "fig_pr.png"
    from statistics import NormalDist
    sub = [("1 · 480 vida entera (5 años)", 480, 0.3972, 0.1442), ("2 · 440 mixtos 10 años (3 años)", 440, 0.8535, 0.0078),
           ("3 · 590 rentas diferidas (4 años)", 590, 4.1823, 3.6105)]
    fig, axs = plt.subplots(1, 3, figsize=(10, 2.8))
    for ax, (t, n, e, s) in zip(axs, sub):
        mu, sd = n * e, math.sqrt(n) * s
        nd = NormalDist(mu, sd)
        xs = [mu - 4 * sd + 8 * sd * k / 300 for k in range(301)]
        ax.plot(xs, [nd.pdf(x) for x in xs], color="#2a78d6")
        ax.set_title(t, fontsize=8.5)
        ax.tick_params(labelsize=7)
        ax.set_yticks([])
        if n == 590:
            xx = [x for x in xs if x <= 2600]
            ax.fill_between(xx, [nd.pdf(x) for x in xx], color="#2a78d6", alpha=.15)
            ax.axvline(2600, color="#c2410c", lw=1)
            ax.text(2600, nd.pdf(mu) * 0.9, f"  P(C3 ≤ 2.600) = {nd.cdf(2600):.4f}", fontsize=7, color="#c2410c")
    fig.tight_layout()
    fig.savefig(ruta, dpi=220)
    plt.close(fig)
    return ruta


def fig_flujo():
    """Esquema del cálculo (de la fila del fichero a los resultados)."""
    ruta = TMP / "fig_flujo.png"
    fig, ax = plt.subplots(figsize=(10, 3.2))
    ax.axis("off")
    cajas = [
        (0.0, "Fichero CSV/XLSX\n(una fila = un contrato)"),
        (1.0, "Revisión de cartera\nerrores · no vigentes\nadvertencias"),
        (2.0, "Bases técnicas\ntabla · interés · gastos\nx' = x + y, rejilla g"),
        (3.0, "Contrato c\nvectores L_c(j), B_c(j)\nE[B], E[G], E[I]"),
        (4.0, "Persona p (misma U)\nS_p(U) = Σ L_c\nmomentos 1-4"),
        (5.0, "Cartera O = Σ S_p\nE, Var, γ1, γ2\nTCL · Euler"),
    ]
    for x, t in cajas:
        ax.add_patch(matplotlib.patches.FancyBboxPatch((x * 1.7, 0.55), 1.45, 0.9, boxstyle="round,pad=0.03",
                                                       fc="#EAF1FA", ec="#3B6EA5", lw=1))
        ax.text(x * 1.7 + 0.725, 1.0, t, ha="center", va="center", fontsize=7.6)
        if x < 5:
            ax.annotate("", xy=(x * 1.7 + 1.68, 1.0), xytext=(x * 1.7 + 1.47, 1.0), arrowprops=dict(arrowstyle="->", color="#3B6EA5"))
    sal = ["Normal · calidad", "Composición", "Flujos / ALM", "Contratos", "Run-off", "VaR · SCR", "Monte Carlo", "Escenarios"]
    for k, t in enumerate(sal):
        xx = 0.2 + k * 1.25
        ax.add_patch(matplotlib.patches.FancyBboxPatch((xx, -0.25), 1.1, 0.42, boxstyle="round,pad=0.02", fc="#FFF6E0", ec="#C08A2B", lw=0.8))
        ax.text(xx + 0.55, -0.04, t, ha="center", va="center", fontsize=7.2)
    ax.annotate("", xy=(5.0, 0.2), xytext=(9.3, 0.53), arrowprops=dict(arrowstyle="->", color="#C08A2B"))
    ax.set_xlim(-0.1, 10.2)
    ax.set_ylim(-0.4, 1.6)
    fig.tight_layout()
    fig.savefig(ruta, dpi=220)
    plt.close(fig)
    return ruta


def IMG(ruta, ancho=ANCHO, cap=None):
    w, h = PILImage.open(ruta).size
    im = Image(str(ruta), width=ancho, height=ancho * h / w)
    out = [im]
    if cap:
        out.append(P(cap, "caption"))
    return KeepTogether(out)


# ---------------------------------------------------------------- datos de verificación
def cargar_json(n):
    p = AQUI / n
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


REF = cargar_json("resultados_referencia.json") or {}
TEST = cargar_json("test_ejercicios.json") or []
WEB = cargar_json("verificacion_web.json")


# ================================================================= CONTENIDO
def contenido():
    S = []
    # ---------------- portada
    S += [Spacer(1, 3.2 * cm),
          Paragraph("DOSIER TÉCNICO", ParagraphStyle("p0", fontName="DV-B", fontSize=12, textColor=AZUL2, leading=16)),
          Spacer(1, 6),
          Paragraph("Cartera agregada de vida",
                    ParagraphStyle("p1", fontName="DV-B", fontSize=24, leading=30, textColor=AZUL)),
          Spacer(1, 10),
          Paragraph("Obligaciones agregadas de una cartera de seguros de vida formada por subcarteras de distintas modalidades. Bases técnicas, métodos de cálculo, reglas de validación de datos y verificación de la herramienta web "
                    "«Cartera agregada de vida · Actuarial project» (valor esperado, distribución, composición, flujos ALM, run-off, VaR/SCR, "
                    "Monte Carlo y escenarios).", ParagraphStyle("p2", fontName="DVS", fontSize=11.5, leading=16, textColor=GRIS)),
          Spacer(1, 1.6 * cm)]
    ficha = [["Autor", "Álvaro Insua Muñoz"],
             ["Asignatura", "Seguros de Vida · Máster en Ciencias Actuariales y Financieras (UC3M), curso 2026/27"],
             ["Contenido", "Procesos yBx, yIx, yLx y reservas; seguros, rentas, conmutaciones y gastos; agregación y riesgo de la cartera"],
             ["Normativa", "Resolución DGSFP de 17/12/2020 (BOE-A-2020-17154), Reglamento Delegado (UE) 2015/35 y art. 32 del ROSSP"],
             ["Versión y fecha", f"{VERSION} · {FECHA}"],
             ["Contenido de la carpeta", "index.html (herramienta) · datos/ (carteras de prueba) · scripts/ (motor de referencia en Python, "
                                         "generador de carteras, diccionario y este dosier)"]]
    S.append(T([[Paragraph(f"<b>{a}</b>", st["cell"]), b] for a, b in ficha], [0.22, 0.78], cab=False, zebra=False))
    S += [Spacer(1, 1.2 * cm),
          NOTA("Este dosier es el documento auditable de la herramienta. Cada fórmula que usa la página web está aquí, con su regla "
               "de redondeo, su convenio de fechas y su comprobación numérica. Si algo de la web no está en el dosier, es un fallo de la web.",
               "Para quien audite"),
          NextPageTemplate("normal"), PageBreak()]
    # ---------------- índice
    S.append(Paragraph("Índice", st["h1"]))
    toc = TableOfContents()
    toc.levelStyles = [st["toc1"], st["toc2"], st["toc3"]]
    toc.dotsMinLevel = 0
    S += [toc, PageBreak()]

    # ================= 1
    S += H1("Objeto, alcance y contenidos")
    S += H2("Qué calcula la herramienta")
    S.append(P("La herramienta lee una cartera de contratos de vida (un fichero CSV o Excel con una fila por contrato), revisa la "
               "calidad de los datos y valora, a una <b>fecha de valoración</b> elegida, la variable aleatoria «valor actual de las "
               "obligaciones futuras netas de primas» de cada contrato, de cada persona y de la cartera entera. Sigue el esquema "
               "del cap. 2: el valor en el instante y de las prestaciones futuras de un contrato emitido a la edad x es la "
               "variable aleatoria <i>yBx</i>; el de las primas pendientes, <i>yIx</i>; y la obligación neta (la reserva aleatoria), "
               "<i>yLx = yBx − yIx</i>, a la que se añaden los gastos de gestión <i>yGⁱx</i>."))
    S.append(P("Con esa variable la herramienta presenta, en este orden:"))
    S += B(["<b>Revisión de cartera</b>: contratos, personas, errores, contratos no vigentes y advertencias (cap. 12).",
            "<b>1 · Valor esperado de las obligaciones agregadas</b>: media, varianza, desviación típica, coeficiente de variación, "
            "asimetría y curtosis, con el desglose prestaciones + gastos − primas (caps. 5 y 6).",
            "<b>2 · Distribución</b>: aproximación normal por el teorema central del límite y medidas de la calidad de esa "
            "aproximación (cota de Berry–Esseen, número efectivo de cabezas, asimetría residual) (cap. 6).",
            "<b>3 · Composición por modalidad</b> y aportación de cada grupo a la desviación típica (asignación de Euler) (cap. 6).",
            "<b>4 · Prestaciones y primas esperadas</b> año a año y gráfico ALM, con duraciones (cap. 7).",
            "<b>5 · Todos los contratos</b>, con lo que aporta cada uno y una ficha «Abrir» con su tabla de contingencia, sus momentos, "
            "su reserva prospectiva y sus flujos (caps. 4 y 5).",
            "<b>6 · Run-off</b> de la cartera cerrada: provisión esperada, contratos en vigor y flujos de cada año (cap. 8).",
            "<b>7 · Probabilidades de exceso, VaR, TVaR y SCR</b> (SCR = VaR − E) por tres vías: normal, Normal Power y Monte Carlo (cap. 9).",
            "<b>8 · Simulación de Monte Carlo</b> con el método de la transformada inversa: un año (y mes) de fallecimiento por persona y "
            "escenario (cap. 10).",
            "<b>9 · Escenarios y sensibilidad</b>: tipos de interés, mortalidad, longevidad, gastos, catastrófico y cambio de bases, "
            "con una agregación simplificada al estilo de la fórmula estándar de Solvencia II (cap. 11)."])
    S += [Spacer(1, 4), IMG(fig_flujo(), cap="Figura 1. Recorrido del cálculo: de la fila del fichero a los resultados.")]
    S += H2("Qué no hace (alcance)")
    S += B(["No modeliza rescates, reducciones, caídas de cartera, participación en beneficios, reaseguro ni opciones del tomador.",
            "Descuenta con un tipo técnico plano por contrato (no con la curva libre de riesgo de EIOPA) y no calcula margen de riesgo.",
            "Supone independencia entre las vidas de personas distintas. El riesgo de que cambie la mortalidad de todos a la vez "
            "(nivel o tendencia) no está en la distribución, sino en los escenarios del cap. 11.",
            "El SCR del cap. 9 mide la desviación aleatoria de la siniestralidad durante toda la vida de la cartera. No es el SCR a un año "
            "de Solvencia II; la aproximación a la fórmula estándar está en el cap. 11 y también está simplificada.",
            "Herramienta docente: no sustituye las bases técnicas registradas de una entidad aseguradora."])
    S += H2("Contenidos y normativa")
    S.append(T([["Contenido o norma", "Qué recoge"],
                ["Primas, reservas y agregación (caps. 2, 4 y 6)", "Procesos yBx, yIx, yLx; reserva yVx = E[yLx]; distribución de yBx para cada seguro y renta"
                 "; agregación de subcarteras por el TCL (ejemplo 480/440/590); prima única y nivelada; modelo con gastos, "
                 "primas de inventario y comercial, reserva de inventario."],
                ["Seguros (cap. 4)", "Definición y distribución de los seguros discretos (pago al final del año de fallecimiento): dotal puro, temporal, "
                 "mixto, vida entera, diferidos; momentos de orden k con v^k."],
                ["Rentas (cap. 4)", "Rentas prepagables y pospagables, temporales, vitalicias, diferidas y fraccionadas; técnica de pagos corrientes."],
                ["Conmutaciones (cap. 4)", "D, N, S, C, M, R para expresar las esperanzas (equivalencias del cap. 4)."],
                ["Gastos (caps. 2 a 4)", "Proceso de gastos yGⁱx, prima de inventario Pⁱ por equivalencia, reserva de inventario (art. 32 ROSSP) y enfoque "
                 "retrospectivo."],
                ["Convenios y ejercicios (caps. 3, 5 y 15)", "Convenios ω = 120, 1.er/2.º orden, interpolación lineal de lx en edades no enteras, "
                 "tabla por modalidad (PASEM para fallecimiento, PER para supervivencia), combinaciones sobre una misma cabeza y "
                 "19 ejercicios resueltos usados como pruebas (cap. 15)."],
                ["BOE-A-2020-17154", "Las nueve tablas PER2020/PASEM2020 de 1.er y 2.º orden, edades 0-120, con λx en las PER."],
                ["PE-80", "Tabla histórica de varones y mujeres (cap. 3)."],
                ["Reglamento Delegado (UE) 2015/35", "Choques de los submódulos de vida (arts. 137, 138, 140 y 143) y matriz de correlaciones (art. 136), "
                 "solo para la aproximación del cap. 11."]],
               [0.3, 0.7]))
    S += H2("Cómo leer este dosier")
    S.append(P("Los capítulos 2 a 12 dan las definiciones formales y las reglas exactas que aplica la herramienta; el 13 es el diccionario de "
               "datos; el 14 describe las carteras de prueba y el 15 la verificación. El <b>capítulo 16, «Guía de conceptos»</b>, explica a "
               "fondo cada concepto que puede generar dudas (qué es, para qué sirve, cómo se calcula, cómo se interpreta, ejemplos y preguntas "
               "frecuentes), en el mismo orden que la herramienta. En la herramienta, cada uno de esos conceptos tiene un botón «?» con una "
               "explicación de una frase y una ficha de un párrafo en la pestaña «Bases técnicas»."))
    S += H2("Cómo auditar")
    S.append(P("La carpeta <i>scripts/</i> contiene un <b>motor de referencia en Python</b> (<i>motor.py</i>) que implementa las mismas "
               "reglas que la página web, escrito de forma independiente y sin optimizaciones. La auditoría consiste en tres comprobaciones, "
               "cuyos resultados están en el cap. 15:"))
    S += B(["El motor reproduce los ejercicios resueltos (<i>test_ejercicios.py</i>) y el caso de prueba del BOE.",
            "La web y el motor dan los mismos resultados sobre las carteras de prueba (<i>resultados_referencia.py</i>).",
            "El Monte Carlo de la web converge a los momentos exactos (media y desviación dentro del error estándar)."])
    S.append(P("Para repetirlo: <i>python test_ejercicios.py</i> → <i>python generar_carteras.py</i> → "
               "<i>python resultados_referencia.py</i> → <i>python construir_web.py</i> → <i>python dosier.py</i>. Necesita Python 3 con openpyxl, reportlab, matplotlib y pillow."))

    # ================= 2
    S += H1("Marco conceptual: prestaciones, primas y reservas")
    S += H2("Prestaciones futuras: el proceso yBx")
    S.append(P("Se define <i>yBx</i> como el valor, en el instante y posterior a la emisión, de las prestaciones futuras de un "
               "contrato emitido a una persona de edad x. En y = 0 coincide con la variable habitual: <i>0Bx = Zx</i> en "
               "los seguros y <i>0Bx = Yx</i> en las rentas. Su esperanza en y = 0 es la prima única pura. La familia {yBx} es un "
               "proceso estocástico: la herramienta lo evalúa en el y de cada contrato a la fecha de valoración."))
    S += FF(r"{}_{0}B_x = Z_x \;\mathrm{(seguros)},\qquad {}_{0}B_x = Y_x \;\mathrm{(rentas)},\qquad \mathrm{E}[{}_{0}B_x]=\mathrm{prima\ única\ pura}")
    S.append(P("Como la persona sigue viva en y, su vida futura es la de una cabeza de edad x + y: todas las probabilidades se toman "
               "desde x + y y los plazos que quedan se acortan en y. Por ejemplo, para el temporal a n años ("
               "en su versión discreta):"))
    S += FF(r"{}_{y}B_x = C\,v^{K+1}\ \mathrm{si}\ K\leq n-y-1;\qquad {}_{y}B_x = 0\ \mathrm{si}\ K\geq n-y",
            r"\mathrm{E}\left[({}_{y}B_x)^k\right] = C^k \sum_{j=0}^{n-y-1} v^{k(j+1)}\;{}_{j}p_{x+y}\;q_{x+y+j} = C^k\;{}^{k}A^{1}_{x+y:\overline{n-y|}}")
    S.append(P("donde K es el número de años completos que vive desde la valoración. Con k = 1 se obtiene la esperanza y con k = 2 el momento "
               "de segundo orden (al tipo «doble», v²)."))
    S += H2("Primas pendientes: el proceso yIx")
    S.append(P("<i>yIx</i> es el valor en y de las primas que quedan por pagar. Con <b>prima única</b>, <i>0Ix = E[0Bx]</i> y <i>yIx = 0</i> "
               "para y &gt; 0. Con <b>prima nivelada</b> P, <i>yIx</i> es una renta actuarial prepagable de cuantía P limitada al periodo de "
               "pago, y P se fija con el principio de equivalencia:"))
    S += FF(r"\mathrm{E}[{}_{0}B_x]=\mathrm{E}[{}_{0}I_x] \;\Rightarrow\; P=\dfrac{\mathrm{E}[{}_{0}B_x]}{\ddot a_{x:\overline{s|}}}")
    S.append(NOTA("En la herramienta, una prima única se considera <b>ya cobrada</b> en la emisión, así que <i>yIx = 0</i> también cuando "
                  "y = 0. La igualdad <i>0Ix = E[0Bx]</i> sirve para estudiar el precio en ese instante; en una valoración de "
                  "provisiones la prima ya está en el activo y no es un flujo pendiente.", "Convenio"))
    S += H2("Obligación neta yLx, reserva yVx y gastos")
    S.append(P("La obligación neta futura (la reserva como variable aleatoria) y su esperanza, la reserva, son"))
    S += FF(r"{}_{y}L_x={}_{y}B_x-{}_{y}I_x,\qquad {}_{y}V_x=\mathrm{E}[{}_{y}L_x]=\mathrm{E}[{}_{y}B_x]-\mathrm{E}[{}_{y}I_x]")
    S.append(P("Con gastos se añade el proceso de gastos generales <i>yGⁱx</i> y la prima pasa a ser la de inventario Pⁱ. La "
               "herramienta trabaja siempre con esta versión; sin gastos se reduce a la anterior:"))
    S += FF(r"{}_{y}L^{i}_x={}_{y}B_x+{}_{y}G^{i}_x-{}_{y}I^{i}_x,\qquad \mathrm{E}[{}_{0}L^{i}_x]=0\;\Rightarrow\;"
            r"P^{i}=\dfrac{\mathrm{E}[{}_{0}B_x]+\mathrm{E}[{}_{0}G^{i}_x]}{\mathrm{E}[{}_{0}I_x(P=1)]},\qquad {}_{y}V^{i}_x=\mathrm{E}[{}_{y}L^{i}_x]")
    S.append(P("La reserva de inventario <i>yVⁱx</i> es la provisión matemática legal según el art. 32 del ROSSP. "
               "Se calcula de forma <b>prospectiva</b> (flujos futuros), que es el enfoque recomendado. El retrospectivo da el mismo valor "
               "cuando las bases de valoración coinciden con las de tarificación; la herramienta lo usa como comprobación de los ejemplos "
               "(cap. 15). Los gastos comerciales <i>yGᶜx</i> (comisiones) afectan a la prima comercial, pero no se modelizan porque la "
               "provisión de inventario no los incluye."))
    S += H2("De un contrato a la cartera: ejemplo con tres subcarteras")
    S.append(P("El ejemplo parte de una cartera de personas de 25 años al emitir: (1) 480 seguros de vida entera emitidos hace 5 "
               "años; (2) 440 mixtos a 10 años emitidos hace 3; (3) 590 rentas de jubilación de 100.000 ptas./mes emitidas hace 4. Como las "
               "vidas son independientes, cada subcartera es una suma de variables independientes e idénticas y, por el TCL,"))
    S += FF(r"C_1\approx N(480\cdot 0{,}3972,\;480\cdot 0{,}1442^2),\quad C_2\approx N(440\cdot 0{,}8535,\;440\cdot 0{,}0078^2),\quad "
            r"C_3\approx N(590\cdot 4{,}1823,\;590\cdot 3{,}6105^2)", size=10.5)
    S.append(P("Y permite responder a una pregunta de riesgo: si alguien asume las obligaciones de la subcartera 3 a cambio de 2.600 M, ¿con qué "
               "probabilidad le basta? La lectura gráfica da 0,9323 (un 7 % de riesgo de quedarse corto). Con la fórmula sale "
               "Φ((2.600 − 2.467,56)/87,70) = Φ(1,510) = <b>0,9345</b>. Esa pregunta, generalizada a cualquier cartera, umbral y nivel "
               "de confianza, es el núcleo de los bloques 2, 7 y 8 de la herramienta."))
    S.append(IMG(fig_pr(), cap="Figura 2. Aproximación normal de las tres subcarteras del ejemplo (en millones de ptas.)."))
    S.append(P("La herramienta generaliza el ejemplo en tres sentidos: (a) contratos <b>heterogéneos</b> (edades, capitales, plazos, tablas y "
               "tipos distintos), así que se suman momentos contrato a contrato en lugar de multiplicar por N; (b) <b>varios contratos sobre "
               "una misma persona</b>, que no son independientes (cap. 5); y (c) la distribución exacta de cada cabeza permite medir cuánto se "
               "equivoca la normal (cap. 6) y simular la cartera (cap. 10). La réplica del ejemplo con las tablas de 2020 es el fichero "
               "<i>04_cartera_tres_subcarteras.csv</i> (cap. 14)."))

    # ================= 3
    S += H1("Bases técnicas")
    S += H2("Bases biométricas: tablas de mortalidad")
    S.append(P("La herramienta lleva incorporadas diez tablas. Nueve son las de la Resolución de la DGSFP de 17 de diciembre de 2020 "
               "(BOE-A-2020-17154, en vigor desde el 31/12/2020), con edades de 0 a 120 y valores en tanto por mil. La décima es la PE-80, "
               "una tabla histórica. Las PER y PASEM se han comprobado con el caso de prueba del "
               "BOE (cap. 15)."))
    filas = [["Código (campo «tabla»)", "Tabla", "Uso", "Tipo", "Orden", "ω"]]
    usos = {"PER2020_Ind_2o": "Supervivencia (rentas, dotales), individual", "PER2020_Col_2o": "Supervivencia, colectivos",
            "PASEM2020_General_2o": "Fallecimiento (riesgo), general", "PASEM2020_Decesos_2o": "Decesos",
            "PER2020_Ind_1er": "Supervivencia, individual (recargada)", "PER2020_Col_1er": "Supervivencia, colectivos (recargada)",
            "PASEM2020_Rel_1er": "Riesgo, recargo 10,1875 %", "PASEM2020_NoRel_1er": "Riesgo, recargo 15,5 %",
            "PASEM2020_Decesos_1er": "Decesos, recargo 10,1875 %", "PE80": "Tabla histórica"}
    for code, (nom, fam, ordn) in TABLAS_INFO.items():
        tipo = "Generacional (λx)" if code.startswith("PER") else "De periodo"
        filas.append([f"<b>{code}</b>", nom, usos[code], tipo, {"2o": "2.º", "1er": "1.er", "-": "—"}[ordn],
                      "100" if code == "PE80" else "120"])
    S.append(T(filas, [0.23, 0.25, 0.23, 0.13, 0.08, 0.08]))
    S += H3("Ajuste generacional (PER2020)")
    S.append(P("Las PER2020 son generacionales: la tasa depende del año T en que la persona cumple la edad x. La fórmula del BOE es exponencial "
               "(no se usa (1 − λ)^(T−2012)):"))
    S += FF(r"q_x^{(T)} = \dfrac{q_x^{\mathrm{base\,2012}}}{1000}\;e^{-\lambda_x\,(T-2012)},\qquad T=\mathrm{año\ de\ nacimiento}+x")
    S.append(P("Las PASEM2020 son de periodo (q_x = valor/1000, sin año). En la PE-80, q_x viene en tanto por uno, empieza en 1 año "
               "(se toma q₀ = q₁) y termina en ω = 100 con q₁₀₀ = 1."))
    S += H3("Asignación de la tabla a cada contrato")
    S += B(["Si el campo <i>tabla</i> está informado, se usa esa tabla.",
            "Si está vacío, se usa la tabla por defecto de la modalidad: <b>PASEM2020_General_2o</b> para los seguros de "
            "fallecimiento y mixtos (TEMPORAL, VIDA_ENTERA, MIXTO, DIFERIDO_TEMPORAL, VIDA_ENTERA_DIFERIDO) y <b>PER2020_Ind_2o</b> para los "
            "de supervivencia (DOTAL, RENTA).",
            "El control «Base biométrica» de la herramienta permite: <i>según contrato</i> (lo anterior, opción por defecto); <i>forzar "
            "2.º orden</i> (cada tabla de 1.er orden se sustituye por su equivalente de 2.º; las PASEM Rel/NoRel, por la PASEM General); "
            "<i>forzar 1.er orden</i> (PER Ind → PER Ind 1.er, PER Col → PER Col 1.er, PASEM General → <b>PASEM NoRel 1.er</b>, PASEM Decesos → "
            "Decesos 1.er); o <i>una tabla concreta</i> para toda la cartera."])
    S.append(NOTA("Según la Resolución DGSFP de 17/12/2020, el <b>2.º orden es la mejor estimación</b> (sin recargos, la que exige Solvencia II "
                  "para la mejor estimación) y el <b>1.er orden lleva recargos de prudencia</b> (tarificación y provisiones contables). "
                  "Al forzar el 1.er orden, para la PASEM General se "
                  "elige la NoRel (recargo 15,5 %) porque, de las dos de 1.er orden, es la más prudente para un seguro de fallecimiento.",
                  "Criterio", AMBAR))
    S += H3("Edades no enteras y final de la tabla")
    S.append(P("Dentro de cada año de edad se supone <b>distribución uniforme de los fallecimientos</b> (UDD), que es la interpolación lineal de "
               "l<sub>x</sub>: <i>l(x+s) = l(x) − s·d(x)</i>, de donde"))
    S += FF(r"{}_{k+s}p_{x}={}_{k}p_{x}\,(1-s\,q_{x+k}),\qquad \Pr(\mathrm{fallece\ en\ }[k+\dfrac{r}{g},k+\dfrac{r+1}{g}))=\dfrac{{}_{k}p_x\,q_{x+k}}{g},\quad 0\leq s<1")
    S.append(P("Por encima de ω la supervivencia es nula: q<sub>ω</sub> = 1, de modo que la vida futura de una persona de edad x' dura como mucho "
               "ω + 1 − x' años. Una cobertura que pasaría de ω se valora igual, porque la probabilidad de estar vivo es 0 (advertencia W02)."))
    S += H3("Escenarios de mortalidad")
    S.append(P("Los escenarios del cap. 11 modifican las tasas como <i>q' = min(1, f·q)</i> en todas las edades (f = 1,15 para mortalidad, "
               "0,80 para longevidad, etc.) y, en el catastrófico, <i>q' = min(1, q + 0,0015)</i> solo en el primer año tras la valoración."))
    S.append(IMG(fig_tablas(), cap="Figura 3. Tasas de mortalidad de las tablas principales, en escala logarítmica (PER para la generación de 1960)."))

    S += H2("Bases financieras")
    S.append(P("Cada contrato se descuenta a su <b>tipo de interés técnico</b> anual efectivo i (campo <i>interes_tecnico</i>; si está vacío, "
               "el interés global de la herramienta, 3 % por defecto). El factor de descuento de un pago en el instante τ (en años desde la "
               "valoración) es"))
    S += FF(r"v^{\tau}=(1+i)^{-\tau},\qquad \tau\in\{0,\ 1/12,\ 2/12,\ \ldots\}")
    S.append(P("Se usan rentas y potencias exactas (no las aproximaciones ä⁽ᵐ⁾ ≈ ä − (m−1)/2m), y momentos de "
               "orden k con v<sup>kτ</sup> (es decir, al tipo (1+i)<sup>k</sup> − 1). Los escenarios de tipos "
               "suman Δ a todos los tipos técnicos a la vez: i' = i + Δ."))
    S += H2("Gastos")
    S.append(P("El campo <i>gastos_gestion</i> es un gasto interno de administración G en euros por año, <b>prepagable</b> en cada aniversario "
               "de póliza mientras el contrato está en vigor y la persona vive (incluidos los años sin primas y los de una prima única). Es el "
               "proceso <i>yGⁱx</i> con un gasto fijo anual. El escenario de gastos de Solvencia II lo multiplica por 1,10 y "
               "le aplica una inflación de +1 punto desde la valoración: G·1,10·1,01<sup>τ</sup>."))
    S += H2("Bases temporales: fechas, edades y rejilla")
    S.append(P("La herramienta usa años de póliza enteros (y = 0, 1, 2, …). Para llevar fechas reales a ese esquema:"))
    S.append(T([["Magnitud", "Definición", "Regla"],
                ["Años exactos", "días entre dos fechas / 365,25", "—"],
                ["Edad a la valoración x'", "redondeo(años exactos de fecha_nacimiento a fecha de valoración)", "Edad actuarial (cumpleaños más próximo); el redondeo de .5 es hacia arriba"],
                ["Antigüedad y", "redondeo(años exactos de fecha_emision a fecha de valoración)", "Aniversario de póliza más próximo"],
                ["Edad de emisión x", "x = x' − y", "Así todos los contratos de una persona comparten x' (necesario para agregarlos)"],
                ["Año de nacimiento", "año de fecha_nacimiento", "Para el ajuste generacional de las PER"],
                ["Duración total D", "n (temporal, dotal, mixto); m + n (temporal diferido); m + n o ω (renta); ω (vida entera y vida entera diferido)",
                 "Si y ≥ D el contrato está vencido (N02)"],
                ["Instante de un pago", "τ = t − y, donde t es el instante en tiempo de póliza", "Solo se valoran los pagos con τ ≥ 0"]],
               [0.2, 0.42, 0.38]))
    S.append(P("<b>Calendario de pagos.</b> Capital de fallecimiento: al final del año de póliza en que se fallece. "
               "Capital de supervivencia: en t = n si vive. Primas: prepagables en t = h/m<sub>p</sub>, h = 0, 1, … mientras t sea menor que la duración "
               "de pagos. Renta prepagable: t = d + h/m; pospagable: t = d + (h+1)/m. Gastos: en cada t entero menor que D. Un pago con τ = 0 "
               "(vence justo en la valoración) se considera pendiente."))
    S.append(P("<b>Rejilla.</b> La vida futura desde la valoración se discretiza en g pasos por año: g = 1 si todos los contratos de la persona "
               "son anuales y g = 12 si alguno tiene renta o prima fraccionada (todos los fraccionamientos admitidos, 1, 2, 3, 4, 6 y 12, "
               "dividen a 12). Para pagos anuales, g = 1 y g = 12 dan exactamente el mismo resultado, porque bajo UDD la supervivencia en los "
               "instantes enteros no depende de la rejilla."))
    S.append(NOTA("Redondear y a años enteros equivale a valorar cada contrato en su aniversario más próximo; el error máximo es de medio año en "
                  "el calendario de pagos. Es el convenio de edad actuarial. Un contrato emitido hace "
                  "menos de 6 meses se valora como recién emitido (y = 0).", "Aproximación"))
    S += H2("Hipótesis de dependencia")
    S += B(["Las vidas de <b>personas distintas</b> son independientes.",
            "Los contratos de <b>una misma persona</b> dependen de una única vida y se agregan antes de calcular momentos de orden 2 o más. "
            "No se suman varianzas: por ejemplo, Var(Z₁ + Z₂) = Var Z₁ + Var Z₂ − 2E[Z₁]E[Z₂] cuando los dos pagos son excluyentes.",
            "Si los contratos de una persona usan <b>tablas distintas</b> (por ejemplo, un temporal con PASEM y una renta con PER), su vida se "
            "representa con una única uniforme U y cada tabla se aplica con su inversa: J<sub>t</sub> = F<sub>t</sub><super>−1</super>(U). Es el acoplamiento comonótono, "
            "el mismo que usa el Monte Carlo del cap. 10. Con una sola tabla se reduce al caso habitual."])

    # ================= 4
    S += H1("Las modalidades: variable aleatoria de cada contrato")
    S.append(P("Notación: x' = x + y es la edad a la valoración y K, los años completos que vive desde la valoración. "
               "<sub>k</sub>p y q se toman de la tabla del contrato a partir de x'. C es el capital (en rentas, la cuantía anual), v = 1/(1+i), y "
               "el momento de orden k se obtiene elevando cada valor a k. Las conmutaciones (D<sub>x</sub> = v<sup>x</sup>l<sub>x</sub>, "
               "M<sub>x</sub> = Σ C<sub>x+j</sub>, N<sub>x</sub> = Σ D<sub>x+j</sub>) dan la esperanza con k = 1 cuando "
               "la tabla no es generacional. Todas las fórmulas están en su versión discreta."))
    S.append(T([["Código", "Prestación", "yBx (valores)", "E[yBx] (k = 1)"],
                ["TEMPORAL (n)", "C al final del año de fallecimiento si fallece antes de n",
                 "C·v^(K+1) si K ≤ n−y−1; 0 si no", "C·A¹(x+y : n−y) = C·(M<sub>x+y</sub> − M<sub>x+n</sub>)/D<sub>x+y</sub>"],
                ["VIDA_ENTERA", "C al final del año de fallecimiento", "C·v^(K+1)", "C·A(x+y) = C·M<sub>x+y</sub>/D<sub>x+y</sub>"],
                ["DOTAL (n)", "C en n si vive (capital diferido)", "C·v^(n−y) si K ≥ n−y; 0 si no", "C·<sub>n−y</sub>E<sub>x+y</sub> = C·D<sub>x+n</sub>/D<sub>x+y</sub>"],
                ["MIXTO (n, C')", "C si fallece antes de n; C' si vive en n", "C·v^(K+1) si K ≤ n−y−1; C'·v^(n−y) si K ≥ n−y",
                 "C·A¹(x+y : n−y) + C'·<sub>n−y</sub>E<sub>x+y</sub>"],
                ["DIFERIDO_TEMPORAL (m, n)", "C si fallece entre m y m+n", "y &lt; m: C·v^(K+1) si m−y ≤ K ≤ m+n−y−1; 0 si no. y ≥ m: temporal de m+n−y años",
                 "y &lt; m: C·<sub>m−y</sub>E<sub>x+y</sub>·A¹(x+m : n). y ≥ m: C·A¹(x+y : m+n−y)"],
                ["VIDA_ENTERA_DIFERIDO (m)", "C si fallece después de m", "y &lt; m: C·v^(K+1) si K ≥ m−y; 0 si no. y ≥ m: vida entera",
                 "y &lt; m: C·<sub>m−y</sub>E<sub>x+y</sub>·A(x+m). y ≥ m: C·A(x+y)"],
                ["RENTA (d, n, m, PRE/POS, g)", "C/m en cada fracción mientras viva, desde d durante n años (vitalicia si n vacío), creciendo g al año",
                 "Σ de los pagos con τ ≥ 0 que caen antes del fallecimiento (abajo)", "y &lt; d: C·<sub>d−y|</sub>ä⁽ᵐ⁾(x+y : n). y ≥ d: C·ä⁽ᵐ⁾(x+y : d+n−y)"]],
               [0.2, 0.24, 0.29, 0.27]))
    S += H2("Seguros de fallecimiento y mixtos")
    S.append(P("Para todos los seguros de fallecimiento, la cobertura es un intervalo [a, b) de años de póliza: [0, n) en el temporal y el mixto, "
               "[0, ω) en la vida entera, [m, m+n) en el temporal diferido y [m, ω) en la vida entera diferido. Si la persona fallece en el año "
               "k desde la valoración (año de póliza y + k), cobra C·v<sup>k+1</sup> cuando a ≤ y + k &lt; b. Por tanto"))
    S += FF(r"\mathrm{E}\left[({}_{y}B_x)^k\right]=\sum_{j=0}^{\omega-x'} \mathbf{1}\{a\leq y+j<b\}\,(C\,v^{j+1})^k\;{}_{j}p_{x'}\,q_{x'+j}\;+\;"
            r"(C'\,v^{n-y})^k\;{}_{n-y}p_{x'}\ \ \mathrm{(solo\ dotal\ y\ mixto)}", size=10.5)
    S.append(P("Este sumatorio reproduce la tabla de contingencia: un sumando por año de fallecimiento, más una fila de "
               "supervivencia y una fila de valor 0 con la probabilidad restante (que aporta 0 a los momentos)."))
    S += H2("Rentas")
    S.append(P("Con fraccionamiento m, diferimiento d, duración n (∞ si es vitalicia), revalorización g y tipo PRE/POS, el pago h-ésimo "
               "(h = 0, 1, …, nm − 1) se hace en"))
    S += FF(r"t_h=d+\dfrac{h}{m}\ \mathrm{(PRE)}\quad\mathrm{o}\quad t_h=d+\dfrac{h+1}{m}\ \mathrm{(POS)},\qquad "
            r"\mathrm{importe}_h=\dfrac{C}{m}\,(1+g)^{\lfloor h/m\rfloor}",
            r"{}_{y}B_x=\sum_{h:\ t_h\geq y}\mathrm{importe}_h\;v^{t_h-y}\;\mathbf{1}\{T>t_h-y\},\qquad "
            r"\mathrm{E}[{}_{y}B_x]=\sum_{h:\ t_h\geq y}\mathrm{importe}_h\,v^{t_h-y}\;{}_{t_h-y}p_{x'}")
    S.append(P("que es la técnica de pagos corrientes. La varianza no se obtiene sumando, porque los pagos están "
               "correlacionados; se calcula con la distribución completa (cap. 5): una fila por subperiodo "
               "con probabilidad <i>(i−1)/m|1/m q</i>. Una renta inmediata (d = 0) PRE en y = 0 incluye el pago de τ = 0."))
    S += H2("Primas pendientes yIx y gastos yGⁱx")
    S.append(P("Con prima periódica de importe anual P, fraccionada en m<sub>p</sub> pagos prepagables durante s años (duración de pagos):"))
    S += FF(r"{}_{y}I_x=\sum_{h:\ y\leq h/m_p<s}\dfrac{P}{m_p}\,v^{h/m_p-y}\,\mathbf{1}\{T>h/m_p-y\},\qquad "
            r"\mathrm{E}[{}_{y}I_x]=P\;\ddot a^{(m_p)}_{x':\overline{s-y|}}\quad (y<s)",
            r"{}_{y}G^{i}_x=\sum_{t=y}^{D-1}G\,(1+\iota)^{t-y}\,v^{t-y}\,\mathbf{1}\{T>t-y\},\qquad \mathrm{E}[{}_{y}G^{i}_x]=G\,\ddot a_{x':\overline{D-y|}}\quad(\iota=0)")
    S.append(P("Periodos de pago por defecto: toda la cobertura (vida entera: hasta el fallecimiento); en la vida entera diferida y en las rentas "
               "diferidas, durante el diferimiento. Una renta inmediata no admite prima periódica (E16)."))
    S += H2("Prima de equivalencia")
    S.append(P("Si una prima periódica viene vacía, se calcula en la emisión (y = 0, edad x, la misma tabla y el mismo tipo que el contrato) "
               "con la ecuación de equivalencia, incluidos los gastos de gestión:"))
    S += FF(r"P^{i}=\dfrac{\mathrm{E}[{}_{0}B_x]+\mathrm{E}[{}_{0}G^{i}_x]}{\ddot a^{(m_p)}_{x:\overline{s|}}}\qquad\Rightarrow\qquad \mathrm{E}[{}_{0}L^{i}_x]=0")
    S.append(P("La prima calculada se <b>congela</b>: en los escenarios del cap. 11 no se recalcula, porque es contractual. Si la prima está "
               "declarada, se usa la declarada y se compara con la de equivalencia: si es inferior al 95 %, se avisa de insuficiencia (W08)."))
    S += H2("Reserva prospectiva de un contrato a lo largo del tiempo")
    S.append(P("En la ficha de cada contrato se muestra la reserva esperada en cada aniversario futuro t, condicionada a que la persona viva en t. "
               "Se obtiene de los flujos esperados del contrato, FE(τ) (cap. 7):"))
    S += FF(r"{}_{y+t}V^{i}_x=\dfrac{1}{{}_{t}p_{x'}}\left[\sum_{\tau\geq t}v^{\tau-t}\,FE_{sup}(\tau)+\sum_{\tau>t}v^{\tau-t}\,FE_{fall}(\tau)\right]")
    S.append(P("donde FE<sub>sup</sub> agrupa prestaciones de supervivencia, rentas y gastos (con signo +) y primas (con signo −), y FE<sub>fall</sub> "
               "son los capitales de fallecimiento. Un capital de fallecimiento que se paga justo en t corresponde a una muerte anterior a t: "
               "es un siniestro pendiente, no reserva matemática; por eso solo cuentan los τ &gt; t."))

    # ================= 5
    S += H1("Distribución exacta de un contrato y de una persona")
    S += H2("Variable de rejilla J")
    S.append(P("Sea T la vida futura (continua) desde la valoración de una persona de edad x' y J = ⌊g·T⌋ el número de pasos de 1/g años que "
               "vive. Con UDD,"))
    S += FF(r"\Pr(J=j)=\dfrac{{}_{k}p_{x'}\;q_{x'+k}}{g},\qquad k=\lfloor j/g\rfloor,\qquad j=0,1,\dots,g(\omega+1-x')-1",
            r"\mathrm{vivo\ en\ }\tau=\dfrac{s}{g}\ \Leftrightarrow\ J\geq s,\qquad \Pr(J\geq s)={}_{\lfloor s/g\rfloor}p_{x'}\left(1-\dfrac{s-g\lfloor s/g\rfloor}{g}\,q_{x'+\lfloor s/g\rfloor}\right)")
    S.append(P("Todo pago de un contrato es o bien un pago «de supervivencia» en un instante τ = s/g (se cobra si J ≥ s: capitales de "
               "supervivencia, rentas, primas y gastos), o bien un capital de fallecimiento que depende solo del año k = ⌊J/g⌋. Por tanto el "
               "valor del contrato condicionado a J = j es"))
    S += FF(r"L_c(j)=\sum_{s\leq j}a_s+D_{\lfloor j/g\rfloor},\qquad a_s=\sum_{\mathrm{pagos\ en\ }s/g}\pm\,\mathrm{importe}\cdot v^{s/g},\qquad "
            r"D_k=C\,v^{k+1}\,\mathbf{1}\{a\leq y+k<b\}")
    S.append(P("con signo + para prestaciones y gastos y − para primas. La suma acumulada se calcula en un solo recorrido. Para la variable de "
               "prestaciones brutas B<sub>c</sub>(j) se hace lo mismo, sin primas ni gastos. Los momentos son sumas finitas, exactas:"))
    S += FF(r"\mathrm{E}[L_c^{\,r}]=\sum_j \Pr(J=j)\,L_c(j)^r,\qquad r=1,2,3,4")
    S.append(P("De ahí salen la media, la varianza σ², la asimetría γ₁ = μ₃/σ³ y la curtosis γ₂ = μ₄/σ⁴."))
    S += H2("Agregación de los contratos de una persona")
    S.append(P("Para la persona p con contratos c₁, …, c<sub>r</sub>, la obligación es S<sub>p</sub> = Σ<sub>c</sub> L<sub>c</sub>, función de una sola vida. Con una única "
               "tabla, S<sub>p</sub>(j) = Σ<sub>c</sub> L<sub>c</sub>(j) y sus momentos se calculan con la misma Pr(J = j). Con varias tablas, cada una con su función de "
               "distribución F<sub>t</sub>(j) = Pr(J ≤ j), se usa una única U ~ U(0,1):"))
    S += FF(r"J_t(U)=\min\{j:\ F_t(j)\geq U\},\qquad S_p(U)=\sum_c L_c\left(J_{t(c)}(U)\right)")
    S.append(P("S<sub>p</sub>(U) es constante a trozos en U, con saltos en la unión de los puntos {F<sub>t</sub>(j)}. Ordenando esa unión, "
               "u₀ = 0 &lt; u₁ &lt; … &lt; u<sub>M</sub> = 1, los momentos son exactos:"))
    S += FF(r"\mathrm{E}[S_p^{\,r}]=\sum_{l=1}^{M}(u_l-u_{l-1})\;S_p(u_l)^r")
    S.append(P("Este cálculo reproduce los dos ejercicios con dos contratos sobre la misma cabeza (Ej. 3 y Caso 5, cap. 15)."))
    S += H2("Covarianza de cada contrato con su persona")
    S.append(P("Con la misma partición se obtiene Cov(L<sub>c</sub>, S<sub>p</sub>) = E[L<sub>c</sub>S<sub>p</sub>] − E[L<sub>c</sub>]E[S<sub>p</sub>], "
               "que es la aportación del contrato a la varianza de la cartera (cap. 6.4)."))

    # ================= 6
    S += H1("Agregación de la cartera y aproximación normal")
    S += H2("Momentos y cumulantes de la cartera")
    S.append(P("La obligación agregada es O = Σ<sub>p</sub> S<sub>p</sub>. Como las personas son independientes, se suman la media, la varianza y "
               "los cumulantes de orden 3 y 4 (κ₃ = μ₃, κ₄ = μ₄ − 3σ⁴):"))
    S += FF(r"\mathrm{E}[O]=\sum_p\mathrm{E}[S_p],\quad \mathrm{Var}(O)=\sum_p\mathrm{Var}(S_p),\quad \kappa_3(O)=\sum_p\kappa_3(S_p),\quad \kappa_4(O)=\sum_p\kappa_4(S_p)",
            r"\gamma_1(O)=\dfrac{\kappa_3(O)}{\sigma_O^{3}},\qquad \gamma_2^{exc}(O)=\dfrac{\kappa_4(O)}{\sigma_O^{4}},\qquad CV=\dfrac{\sigma_O}{\mathrm{E}[O]}")
    S.append(P("La herramienta muestra además E[O] desglosada en E[B] + E[G] − E[I] (prestaciones, gastos y primas pendientes, en valor actual) y "
               "permite elegir como variable de estudio la obligación neta <b>L</b> (por defecto) o las prestaciones brutas <b>B</b>."))
    S += H2("Teorema central del límite y ley de los grandes números")
    S.append(P("Con muchas personas independientes y ninguna dominante (condición de Lindeberg), O se aproxima por una normal:"))
    S += FF(r"O\;\approx\;N\left(\mathrm{E}[O],\ \mathrm{Var}(O)\right),\qquad \Pr(O\leq u)\approx\Phi\!\left(\dfrac{u-\mathrm{E}[O]}{\sigma_O}\right)")
    S.append(P("Para N contratos iguales, CV(O) = CV(L)/√N: el riesgo relativo cae con la raíz del tamaño (ley de los grandes números). En una "
               "cartera heterogénea el papel de N lo hace el <b>número efectivo de cabezas</b>, que vale N si todas pesan igual y 1 si una sola "
               "persona concentra toda la varianza:"))
    S += FF(r"N_{ef}=\dfrac{\left(\sum_p\mathrm{Var}(S_p)\right)^2}{\sum_p\mathrm{Var}(S_p)^2},\qquad \mathrm{cuota\ máxima}=\dfrac{\max_p\mathrm{Var}(S_p)}{\mathrm{Var}(O)}")
    S += H2("Calidad de la estimación")
    S.append(P("La herramienta califica la aproximación normal con cuatro indicadores, todos calculados de forma exacta:"))
    S += B(["<b>Cota de Berry–Esseen</b> (no idénticas, constante 0,56 de Shevtsova, 2010): el error máximo de la función de distribución "
            "normal, en cualquier punto, es como mucho",
            ])
    S += FF(r"\sup_u\left|\Pr(O\leq u)-\Phi\!\left(\dfrac{u-\mathrm{E}[O]}{\sigma_O}\right)\right|\;\leq\;0{,}56\;\dfrac{\sum_p \mathrm{E}|S_p-\mathrm{E}S_p|^3}{\sigma_O^{3}}")
    S += B(["<b>Asimetría γ₁ y exceso de curtosis</b> de O: la normal tiene 0 y 0. Con |γ₁| &lt; 0,1 la normal es buena en las colas; con "
            "γ₁ mayor, el VaR normal se queda corto y conviene la Normal Power o el Monte Carlo.",
            "<b>N<sub>ef</sub> y cuota máxima</b>: con N<sub>ef</sub> pequeño (por ejemplo, &lt; 30) o una cabeza con más del 10 % de la varianza, "
            "el TCL no es fiable.",
            "<b>Precisión relativa</b>: con probabilidad 95 %, la obligación queda en E[O](1 ± 1,96·CV)."])
    S.append(P("Semáforo de la herramienta: <b>buena</b> si cota de Berry–Esseen &lt; 0,02 y |γ₁| &lt; 0,1; <b>aceptable</b> si cota &lt; 0,05 y "
               "|γ₁| &lt; 0,3; <b>débil</b> en otro caso. La <b>Normal Power</b> corrige el cuantil con la asimetría:"))
    S += FF(r"\mathrm{VaR}^{NP}_{\alpha}=\mathrm{E}[O]+\sigma_O\left(z_\alpha+\dfrac{\gamma_1}{6}(z_\alpha^2-1)\right)")
    S += H2("Composición y aportación al riesgo (Euler)")
    S.append(P("La desviación típica de la cartera depende de su composición: de cuántos contratos hay de cada modalidad, de lo volátil que es cada "
               "una (CV alto en temporales y diferidos, bajo en mixtos y dotales) y de cuánto se compensan dentro de una misma persona. Para "
               "repartir σ<sub>O</sub> sin dejar restos se usa la asignación de Euler:"))
    S += FF(r"\mathrm{Var}(O)=\sum_c \mathrm{Cov}(L_c,O)=\sum_c\mathrm{Cov}(L_c,S_{p(c)}),\qquad \sigma_O=\sum_c\dfrac{\mathrm{Cov}(L_c,S_{p(c)})}{\sigma_O}")
    S.append(P("La aportación de un grupo (modalidad, tabla, sexo o tramo de edad) es la suma de las de sus contratos. Para cada modalidad se "
               "calcula también la desviación «aislada» (la que tendría la subcartera sola, agregando por persona) y el <b>efecto "
               "diversificación</b> 1 − σ<sub>O</sub>/Σ<sub>G</sub>σ<sub>G</sub>. Una aportación negativa indica que el contrato compensa a "
               "otros de la misma persona (por ejemplo, una renta frente a un temporal)."))

    # ================= 7
    S += H1("Flujos esperados y análisis ALM")
    S.append(P("Para cada pago posible se calcula su importe esperado sin descontar en su instante τ:"))
    S += FF(r"FE(\tau)=\mathrm{importe}\cdot{}_{\tau}p_{x'}\quad(\mathrm{supervivencia,\ rentas,\ primas,\ gastos}),\qquad "
            r"FE(k+1)=C\cdot{}_{k}p_{x'}\,q_{x'+k}\quad(\mathrm{fallecimiento})")
    S.append(P("y se acumulan por año natural desde la valoración: el «año t» recoge los pagos de supervivencia con τ ∈ [t−1, t) y los capitales "
               "de fallecimiento pagados en τ = t (fallecimientos del año t). El gráfico ALM muestra salidas (fallecimiento, supervivencia, rentas, "
               "gastos) frente a entradas (primas) y el flujo neto. Comprobación interna: Σ v<sup>τ</sup>FE(τ) = E[O]."))
    S.append(P("<b>Duración de Macaulay</b> de las salidas y de las entradas, con el tipo de cada contrato:"))
    S += FF(r"D=\dfrac{\sum_\tau \tau\,v^{\tau}FE(\tau)}{\sum_\tau v^{\tau}FE(\tau)}")
    S.append(P("El hueco de duraciones y la sensibilidad a ±100 pb del cap. 11 resumen el riesgo de tipo de interés de la cartera (ALM)."))

    # ================= 8
    S += H1("Evolución temporal: run-off de la cartera cerrada")
    S.append(P("Con la cartera cerrada (sin nueva producción) y las bases centrales, la <b>provisión esperada</b> al final del año t es el valor en t "
               "de los flujos esperados posteriores:"))
    S += FF(r"R(t)=\sum_{\tau\geq t}v^{\tau-t}FE_{sup}(\tau)+\sum_{\tau>t}v^{\tau-t}FE_{fall}(\tau)=\sum_c {}_{t}p_{x'_c}\;{}_{y_c+t}V_c,\qquad R(0)=\mathrm{E}[O]")
    S.append(P("Es la provisión que quedará en balance en t si la mortalidad y los tipos son los previstos. Además se muestran, para cada año, los "
               "<b>contratos en vigor esperados</b> Σ<sub>c</sub> Pr(vivo en t)·1{y<sub>c</sub> + t &lt; D<sub>c</sub>}, las prestaciones y primas esperadas "
               "del año y la provisión liberada. La relación de recurrencia R(t−1) = Σ v<sup>τ−(t−1)</sup>FE(τ) [año t] + v·R(t) sirve de "
               "comprobación (es el equivalente agregado de la recurrencia de la reserva)."))

    # ================= 9
    S += H1("Probabilidades de exceso, VaR, TVaR y SCR")
    S.append(P("Para un umbral u (por ejemplo, los activos que respaldan la cartera) y un nivel de confianza α:"))
    S.append(T([["Medida", "Normal", "Normal Power", "Monte Carlo"],
                ["Probabilidad de exceso Pr(O &gt; u)", "1 − Φ((u − E)/σ)", "—", "proporción de escenarios con O &gt; u"],
                ["VaR<sub>α</sub>", "E + z<sub>α</sub>σ", "E + σ(z + γ₁(z²−1)/6)", "cuantil empírico de orden α"],
                ["TVaR<sub>α</sub> = E[O | O ≥ VaR]", "E + σ·φ(z<sub>α</sub>)/(1−α)", "—", "media de los escenarios ≥ VaR"],
                ["SCR<sub>α</sub> = VaR<sub>α</sub> − E[O]", "z<sub>α</sub>σ", "σ(z + γ₁(z²−1)/6)", "VaR empírico − E[O] exacta"],
                ["Capital para Pr(insuficiencia) = ε", "E + z<sub>1−ε</sub>σ", "—", "—"]],
               [0.3, 0.22, 0.24, 0.24]))
    S.append(P("Por defecto, α = 99,5 % (el nivel de Solvencia II). Es el «Esperanza + SCR» que pide el encargo: la provisión E[O] cubre la "
               "obligación media y el SCR cubre la desviación hasta el cuantil α. La herramienta reproduce también la pregunta del "
               "cap. 2.4: dado un importe u, ¿con qué probabilidad basta?"))
    S.append(NOTA("El horizonte de este VaR es toda la vida de la cartera (la variable es el valor actual de todos los flujos futuros) y solo "
                  "recoge la <b>fluctuación aleatoria</b> de la mortalidad con bases conocidas. No incluye el riesgo de nivel, tendencia o "
                  "catástrofe ni el de tipos de interés: esos riesgos están en los escenarios del cap. 11.", "Alcance del SCR", AMBAR))

    # ================= 10
    S += H1("Simulación de Monte Carlo (método de la transformada inversa)")
    S.append(P("Cada escenario simula una vida para cada persona de la cartera con el método inverso, a partir de la función de distribución "
               "exacta del cap. 5:"))
    pasos = [["Paso", "Operación"],
             ["1", "Generador pseudoaleatorio <b>mulberry32</b> (estado de 32 bits, periodo 2³²) con semilla elegible (2026 por defecto); "
                   "la misma semilla reproduce exactamente los mismos escenarios."],
             ["2", "Para cada escenario s = 1, …, N y cada persona p: se genera U ~ U(0,1)."],
             ["3", "Para cada tabla t de la persona: J<sub>t</sub> = min{j : F<sub>t</sub>(j) ≥ U} por búsqueda binaria. Es el año de fallecimiento "
                   "(k = ⌊J/g⌋) y, con g = 12, el mes dentro del año: el método inverso «alrededor del año» que pide el encargo."],
             ["4", "Valor de la persona en el escenario: S<sub>p</sub> = Σ<sub>t</sub> S<sub>p,t</sub>(J<sub>t</sub>) (vectores precalculados del cap. 5)."],
             ["5", "O<sup>(s)</sup> = Σ<sub>p</sub> S<sub>p</sub>. Se cuentan también los fallecimientos del primer año (J &lt; g)."],
             ["6", "Con los N valores: media, desviación, asimetría, cuantiles, VaR, TVaR, probabilidades de exceso e histograma frente a la normal."]]
    S.append(T(pasos, [0.08, 0.92]))
    S.append(P("<b>Error de simulación.</b> El error estándar de la media es s/√N y la herramienta muestra (Ê − E[O])/(s/√N), que debe estar "
               "entre −3 y 3: es la comprobación de que el simulador y el cálculo exacto coinciden. El intervalo del 95 % del VaR empírico se toma "
               "de los estadísticos de orden de posiciones Nα ± 1,96√(Nα(1−α)). Con N = 5.000 y α = 99,5 % solo hay unos 25 escenarios en la "
               "cola, así que el VaR al 99,5 % es inestable; para la cola, mejor N ≥ 20.000."))
    S.append(P("La herramienta enseña además unos escenarios representativos (el peor, los percentiles 99,5, 95 y 50 y el mejor), con su número "
               "de fallecimientos y su valor, y para una persona elegida dibuja su función de distribución con la U simulada y el año que resulta, "
               "para ilustrar el método inverso."))

    # ================= 11
    S += H1("Escenarios y sensibilidad")
    S.append(P("Cada escenario vuelve a valorar toda la cartera (momentos exactos) con las bases modificadas y las <b>primas congeladas</b> en su "
               "valor central:"))
    S.append(T([["Escenario", "Modificación", "Lectura"],
                ["Interés ±50 pb y ±100 pb", "i' = i + Δ en todos los contratos", "Riesgo de tipo de interés (ALM); sensibilidad ≈ −duración"],
                ["Mortalidad ±10 %", "q' = min(1, q·(1 ± 0,10))", "Sensibilidad biométrica"],
                ["SII · Mortalidad +15 %", "q' = min(1, 1,15·q) (art. 137)", "Submódulo de mortalidad"],
                ["SII · Longevidad −20 %", "q' = 0,80·q (art. 138)", "Submódulo de longevidad"],
                ["SII · Gastos", "G' = 1,10·G·1,01<sup>τ</sup> (art. 140)", "Submódulo de gastos"],
                ["SII · Catastrófico", "q' = min(1, q + 0,0015) solo el primer año (art. 143)", "Submódulo catastrófico"],
                ["Bases de 1.er / 2.º orden", "Cambio de tablas del cap. 3.1", "Margen de prudencia de las tablas"],
                ["Personalizado", "Δi, factor de q, factor de gastos e inflación elegidos", "Libre"]],
               [0.28, 0.4, 0.32]))
    S.append(P("Para cada escenario se muestran E[O], ΔE[O], σ<sub>O</sub> y el VaR normal, y un gráfico de tornado con ΔE[O]."))
    S += H2("Aproximación a la fórmula estándar de Solvencia II (vida)")
    S.append(P("En la fórmula estándar el choque de mortalidad se aplica solo a los contratos en los que subir la mortalidad aumenta la provisión, y "
               "el de longevidad solo a aquellos en los que bajarla la aumenta. Como E[O] es una suma por contratos, eso equivale a sumar las "
               "variaciones positivas contrato a contrato:"))
    S += FF(r"SCR_{mort}=\sum_c\max\left(0,\ \Delta\mathrm{E}[L_c]^{(q\cdot1{,}15)}\right),\qquad SCR_{long}=\sum_c\max\left(0,\ \Delta\mathrm{E}[L_c]^{(q\cdot0{,}80)}\right)",
            r"SCR_{gast}=\max(0,\Delta\mathrm{E}[O]^{gast}),\qquad SCR_{cat}=\max(0,\Delta\mathrm{E}[O]^{cat}),\qquad SCR_{vida}=\sqrt{\sum_{a,b}\rho_{ab}\,SCR_a\,SCR_b}")
    S.append(T([["ρ", "mort", "long", "gast", "cat"], ["mort", "1", "−0,25", "0,25", "0,25"], ["long", "−0,25", "1", "0,25", "0"],
                ["gast", "0,25", "0,25", "1", "0,25"], ["cat", "0,25", "0", "0,25", "1"]], [0.2] * 5))
    S.append(NOTA("Simplificaciones: tipo técnico en lugar de la curva libre de riesgo, sin margen de riesgo, sin caídas ni revisión, sin efecto de "
                  "absorción de pérdidas y con choques sobre la provisión neta de primas. Sirve para comparar órdenes de magnitud con el SCR de "
                  "volatilidad del cap. 9, no para un informe regulatorio.", "Simplificación", AMBAR))

    # ================= 12
    S += H1("Revisión de cartera: reglas de validación")
    S.append(P("Antes de valorar, cada fila pasa por las reglas siguientes, en este orden: identificadores, sexo, fechas, modalidad, importes, "
               "parámetros de la modalidad, primas, interés, tabla, coherencia de la persona, edad frente a ω, estado y vencimiento. "
               "Un <b>error</b> excluye la fila; un contrato <b>no vigente</b> se informa pero no se valora; una <b>advertencia</b> no impide valorarlo."))
    S.append(T([["Código", "Nivel", "Regla", "Efecto"]] + [list(r) for r in REGLAS], [0.08, 0.13, 0.5, 0.29]))
    S.append(P("<b>Recuentos de la sección «Revisión de cartera»</b>: filas leídas; contratos valorados; <b>personas</b> (id_persona distintos entre "
               "los valorados); filas con error; contratos no vigentes; filas con al menos una advertencia; y número de incidencias por código. "
               "La lista de incidencias se puede filtrar y muestra fila, contrato, código y mensaje. También se informan las reglas por defecto que "
               "se han aplicado: tabla por modalidad, interés global y primas calculadas por equivalencia."))

    # ================= 13
    S += H1("Diccionario de datos de la cartera de entrada")
    S.append(P("Una fila por contrato. Los nombres de columna no distinguen mayúsculas y se ignoran los espacios de los extremos; el orden de las "
               "columnas es libre y las columnas desconocidas se ignoran. «Exigencia» indica si el campo es obligatorio, opcional o condicional "
               "(obligatorio según la modalidad)."))
    filas = [["Campo", "Exigencia", "Contenido", "Regla"]]
    for c, e, ct, r in DICCIONARIO:
        filas.append([f"<b>{c}</b>", e, esc(ct), esc(r)])
    S.append(T(filas, [0.19, 0.11, 0.30, 0.40]))
    S += H2("Formato de los ficheros")
    S += B(["<b>CSV</b>: separador «;», «,» o tabulador (se detecta en la cabecera); codificación UTF-8 (con o sin BOM). Números con coma o punto "
            "decimal; si aparecen los dos, el punto es separador de miles (1.234,56). Símbolos € y % se ignoran.",
            "<b>Excel (.xlsx/.xls)</b>: se lee la hoja «cartera» o, si no existe, la primera. Las fechas pueden ser fechas de Excel o texto.",
            "<b>Fechas</b>: AAAA-MM-DD, DD/MM/AAAA, DD-MM-AAAA, AAAA/MM/DD o número de serie de Excel.",
            "Las carteras generadas incluyen una hoja «diccionario» con esta misma tabla."])

    # ================= 14
    S += H1("Carteras de prueba generadas")
    S.append(P("Todas son ficticias y reproducibles (semillas fijas en <i>generar_carteras.py</i>), con fecha de valoración de diseño 31/12/2026. "
               "Se recomienda probar en este orden:"))
    datos = []
    for n, d in [("01_cartera_mini_12 (.csv y .xlsx)", "12 contratos, 10 personas. Los 8 primeros son ejercicios resueltos emitidos en la "
                  "fecha de valoración (y = 0, prima única, i = 3 %): deben salir los valores del cap. 15. Los 4 últimos tienen antigüedad, "
                  "primas periódicas, renta revalorizable y mixto con capital de supervivencia distinto."),
                 ("02_cartera_errores.csv", "43 filas: 24 se valoran (7 de ellas con advertencia), 17 tienen error y 2 no están vigentes; hay un caso de cada error E01-E16 y de cada "
                  "estado no vigente. Sirve para probar la revisión de cartera."),
                 ("03_cartera_pequena (.csv y .xlsx)", "269 contratos sobre 240 personas: todas las modalidades, combinados sobre la misma persona y 1 % no vigentes."),
                 ("04_cartera_tres_subcarteras.csv", "Ejemplo de las tres subcarteras (cap. 2.4): 480 vida entera (y = 5), 440 mixtos a 10 años (y = 3) y "
                  "590 rentas mensuales de 100.000/mes desde los 65 (y = 4), todos emitidos a los 25 años, i = 2,3 %, prima única. Usa las tablas de "
                  "2020 y seguros discretos, así que los valores no coinciden con los del cap. 2.4 (que usa otra tabla y seguros continuos), pero la estructura sí."),
                 ("05_cartera_grande (.csv y .xlsx)", "≈ 4.600 contratos sobre 4.200 personas: la cartera de trabajo."),
                 ("06_cartera_muy_grande.csv", "≈ 18.000 contratos sobre 16.500 personas: prueba de carga.")]:
        datos.append([f"<b>{n}</b>", d])
    S.append(T([["Fichero (carpeta datos/)", "Contenido"]] + datos, [0.32, 0.68]))
    S += H2("Diseño de la cartera sintética")
    S.append(T([["Perfil (peso)", "Contratos", "Edad de emisión", "Parámetros"],
                ["Riesgo (30)", "TEMPORAL", "22-58", "n de 5 a 30 (sin pasar de los 75), capital lognormal de mediana 150.000 €, prima anual o mensual, gastos 0-60 €"],
                ["Vida entera (6)", "VIDA_ENTERA", "30-65", "Capital de mediana 60.000 €, prima periódica (vitalicia o 20-25 años) o única"],
                ["Mixto (12)", "MIXTO", "25-55", "n de 10 a 25, a veces con capital de supervivencia = 50 %"],
                ["Dotal (4 + 3)", "DOTAL", "0-8 / 40-58", "Hasta los 18 años / 10-15 años"],
                ["Diferidos (3 + 4)", "DIFERIDO_TEMPORAL, VIDA_ENTERA_DIFERIDO", "28-55", "m de 5 a 10 / hasta los 65"],
                ["Rentas (14 + 9 + 5)", "RENTA vitalicia, diferida de jubilación y temporal", "60-80 / 35-60 / 58-75",
                 "Mensual casi siempre, PRE/POS, revalorización 0-2 %, algunas con PER Colectivos"],
                ["Combinados (6 + 4)", "TEMPORAL + VIDA_ENTERA_DIFERIDO; MIXTO + RENTA diferida", "25-50", "Dos contratos sobre la misma persona (con tablas distintas en el segundo)"]],
               [0.16, 0.24, 0.14, 0.46]))
    S.append(P("Antigüedades de 0 a 25 años; tipos técnicos según el año de emisión (4 % antes de 2000; 3 % hasta 2008; 2,5 % hasta 2015; 1 % "
               "hasta 2021; 2,5 % después), con un 10 % en blanco (interés global); un 30 % de los contratos emitidos antes de 2000 con PE-80; "
               "el 60 % de las primas periódicas declaradas, iguales a la de equivalencia con un recargo del 3 al 25 % (en un 0,5-1 %, un 25 % "
               "por debajo, para provocar W08)."))

    # ================= 15
    S += H1("Verificación")
    S += H2("Tablas: caso de prueba del BOE")
    S.append(P("PER2020 Individuales 2.º orden, hombre de 65 años nacido en 1960: <sub>10</sub>p<sub>65</sub> = <b>0,917908</b>, igual al valor "
               "de referencia. Las 9 tablas tienen 121 edades y q<sub>120</sub> = 1.000 ‰."))
    S += H2("Motor frente a los ejercicios resueltos")
    S.append(P("Valoración en 2026, nacidos en 2026 − x, i = 3 %, y = 0 y prima única; PASEM2020 General 2.º orden para fallecimiento y mixtos, "
               "PER2020 Ind. 2.º orden para dotales y rentas."))
    if TEST:
        filas = [["Caso", "Sexo", "E (motor)", "E (ref.)", "σ (motor)", "σ (ref.)", "Máx |Δ|"]]
        peor = 0
        for r in TEST:
            d = max(abs(r["E"] - r["E_ref"]), abs(r["sd"] - r["sd_ref"]))
            peor = max(peor, d)
            filas.append([esc(r["caso"]), r["sexo"], fnum(r["E"]), fnum(r["E_ref"]), fnum(r["sd"]), fnum(r["sd_ref"]), fnum(d, 3)])
        S.append(T(filas, [0.34, 0.06, 0.13, 0.13, 0.12, 0.12, 0.1], aligns="LLRRRRR"))
        S.append(P(f"Las {len(TEST)} comparaciones coinciden al céntimo (diferencia máxima {fnum(peor, 4)} €, por el redondeo de los valores "
                   "de referencia). Incluyen los dos combinados sobre una misma persona (Ej. 3 y Caso 5), que validan la agregación con "
                   "dependencia del cap. 5, y rentas mensuales, bimestrales y semestrales pre y pospagables, que validan la rejilla UDD."))
    S += H2("Resultados de referencia de las carteras de prueba")
    if REF:
        S.append(P("Bases centrales: valoración a 31/12/2026, interés global 3 %, tabla según contrato, variable L (obligación neta)."))
        filas = [["Cartera", "Filas", "Valorados", "Personas", "Con error", "No vigentes", "Con advert."]]
        for n, o in REF.items():
            filas.append([esc(n.replace(".csv", "")), o["filas"], o["validos"], o["personas"], o["filas_error"], o["filas_no_vigentes"],
                          o["filas_con_advertencia"]])
        S.append(T(filas, [0.4, 0.1, 0.1, 0.1, 0.1, 0.1, 0.1], aligns="LRRRRRR"))
        for n, o in REF.items():
            if "escenarios" not in o:
                continue
            t = o["tot"]
            r = o["riesgo_995"]
            S += [CondPageBreak(9 * cm)] + H3(f"{esc(n)}")
            kv = [("E[B] prestaciones", fnum(t["EB"])), ("E[G] gastos", fnum(t["EG"])), ("E[I] primas pendientes", fnum(t["EI"])),
                  ("E[O] = E[B] + E[G] − E[I]", f"<b>{fnum(t['E'])}</b>"), ("σ (desviación típica)", fnum(t["sd"])),
                  ("CV = σ / E[O]", fnum(t["sd"] / t["E"], 5) if t["E"] else "—"), ("γ₁ (asimetría)", fnum(t["g1"], 4)),
                  ("γ₂ − 3 (exceso de curtosis)", fnum(t["g2exc"], 4)), ("Cota de Berry–Esseen", fnum(t.get("berry_esseen", 0), 4)),
                  ("N efectivo de cabezas", fnum(t["Neff"], 1)), ("SCR 99,5 % normal", fnum(r["SCR_normal"])), ("SCR 99,5 % Normal Power", fnum(r["SCR_NP"]))]
            mitad = (len(kv) + 1) // 2
            filas = [["Magnitud", "Valor", "Magnitud", "Valor"]]
            for k in range(mitad):
                a = kv[k]
                b = kv[k + mitad] if k + mitad < len(kv) else ("", "")
                filas.append([a[0], a[1], b[0], b[1]])
            S.append(T(filas, [0.28, 0.22, 0.28, 0.22], aligns="LRLR"))
            fe = [["Escenario", "E[O]", "ΔE[O]", "Σ max(0, ΔE[L<sub>c</sub>])", "σ"]]
            for e in o["escenarios"]:
                fe.append([esc(e["escenario"]), fnum(e["E"]), fnum(e["dE"]), fnum(e["suma_deltas_positivos"]), fnum(e["sd"])])
            S.append(T(fe, [0.32, 0.18, 0.17, 0.18, 0.15], aligns="LRRRR", font=7))
            if "scr_vida_simplificado" in o:
                s = o["scr_vida_simplificado"]
                S.append(P(f"SCR de vida simplificado: mortalidad {fnum(s['mort'])}, longevidad {fnum(s['long'])}, gastos {fnum(s['gast'])}, "
                           f"catastrófico {fnum(s['cat'])} → agregado <b>{fnum(s['total'])}</b> (suma sin diversificar {fnum(s['suma'])}).", "small"))
    S += H2("Herramienta web frente al motor de referencia")
    if WEB:
        filas = [["Cartera", "Magnitud", "Web", "Motor Python", "Diferencia relativa"]]
        for r in WEB["comparacion"]:
            filas.append([esc(r["cartera"]), esc(r["magnitud"]), esc(r["web"]), esc(r["python"]), esc(r["dif"])])
        S.append(T(filas, [0.2, 0.22, 0.22, 0.22, 0.14], aligns="LLRRR", font=7))
        for t in WEB.get("notas", []):
            S.append(P(t))
    else:
        S.append(P("<i>Pendiente: se completa al terminar la herramienta web.</i>"))

    # ================= 16
    S += guia_conceptos()

    # ================= 17
    S += H1("Limitaciones y posibles ampliaciones")
    S += B(["Seguros de fallecimiento pagados al final del año (discretos). Para el pago en el momento del fallecimiento bastaría multiplicar por "
            "i/δ bajo UDD.",
            "Sin rescates ni caídas: en productos de ahorro la provisión real depende del valor de rescate.",
            "Tipo plano por contrato; una curva de tipos exigiría descontar cada τ con su tipo spot.",
            "Antigüedad y edad redondeadas a enteros (cap. 3.4).",
            "La PE-80 se completa con q₀ = q₁ y termina en ω = 100.",
            "La distribución solo recoge el riesgo de fluctuación. El riesgo de parámetros (nivel y tendencia de la mortalidad) está en los escenarios.",
            "Acoplamiento comonótono entre tablas de una misma persona: es la elección natural (la misma vida), pero es una hipótesis.",
            "Aproximación a Solvencia II simplificada (cap. 11)."])

    # ================= Anexos
    S += HA("Anexo A. Notación")
    S.append(T([["Símbolo", "Significado"],
                ["x, y, x' = x + y", "Edad de emisión, antigüedad (años de póliza enteros), edad a la valoración"],
                ["K, T, J", "Años completos de vida futura, vida futura continua, pasos de 1/g años vividos (todo desde la valoración)"],
                ["g", "Pasos de la rejilla por año (1 o 12)"],
                ["<sub>k</sub>p<sub>x</sub>, q<sub>x</sub>, <sub>m|</sub>q<sub>x</sub>", "Supervivencia, mortalidad anual, mortalidad diferida"],
                ["v, i, δ", "Factor de descuento, tipo técnico, tanto instantáneo"],
                ["yBx, yIx, yGⁱx", "Valor en y de prestaciones, primas pendientes y gastos"],
                ["yLx, yLⁱx", "Obligación neta futura (reserva aleatoria) sin y con gastos"],
                ["yVx, yVⁱx", "Reserva (esperanza de yLx) y reserva de inventario"],
                ["P, Pⁱ", "Prima pura y de inventario (anual)"],
                ["L<sub>c</sub>, S<sub>p</sub>, O", "Obligación de un contrato, de una persona y de la cartera"],
                ["FE(τ)", "Flujo esperado (sin descontar) en τ"],
                ["R(t)", "Provisión esperada de la cartera cerrada al final del año t"],
                ["γ₁, γ₂", "Asimetría y curtosis; exceso = γ₂ − 3"],
                ["N<sub>ef</sub>", "Número efectivo de cabezas"],
                ["VaR<sub>α</sub>, TVaR<sub>α</sub>, SCR<sub>α</sub>", "Cuantil, media de la cola y VaR − E"]], [0.3, 0.7]))
    S += HA("Anexo B. Extracto de las tablas (q<sub>x</sub> en tanto por mil)")
    mort = Mortalidad(cargar_tablas())
    edades = [0, 10, 20, 30, 40, 50, 60, 65, 70, 75, 80, 85, 90, 95, 100, 110]
    cods = ["PER2020_Ind_2o", "PER2020_Col_2o", "PASEM2020_General_2o", "PER2020_Ind_1er", "PASEM2020_NoRel_1er", "PE80"]
    for s, sn in (("H", "Hombres"), ("M", "Mujeres")):
        filas = [["Edad"] + [c.replace("_", " ") for c in cods]]
        for x in edades:
            filas.append([str(x)] + [fnum(mort.q(c, s, x, 1960) * 1000, 3) if x <= mort.omega(c) else "—" for c in cods])
        S += H3(f"{sn} (PER: generación de 1960)")
        S.append(T(filas, [0.1] + [0.15] * 6, aligns="L" + "R" * 6))
    S.append(P("Las tablas completas (0-120, ambos sexos, λx de las PER) están en <i>scripts/tablas.json</i> y en el código de la página.", "small"))
    S += HA("Anexo C. Mapa de la herramienta")
    S.append(P("Disposición: a la izquierda, la lista de apartados y el cuadro «Bases de la valoración» (fecha, interés global, base "
               "biométrica, variable L o B y nivel de confianza); en el centro, el apartado elegido, con el contenido secundario plegado en "
               "desplegables; a la derecha, una ficha fija con E[O], σ, la campana, el VaR y el SCR, la calidad de la normal, los recuentos de "
               "la cartera y las bases. En pantallas estrechas las columnas se apilan."))
    S.append(T([["Apartado", "Qué muestra", "Capítulos"],
                ["§ Bases técnicas", "Resumen de bases, tablas, diccionario de datos, reglas de validación y glosario de conceptos (explicación media)", "3, 12, 13, 16"],
                ["↑ Datos", "Carga de ficheros y carteras de ejemplo", "13, 14"],
                ["✓ Revisión de cartera", "Recuentos de contratos, personas, errores, no vigentes y advertencias; lista filtrable de incidencias", "12"],
                ["1 · Resumen", "E[O], σ, Var, CV, γ₁, γ₂ y desglose E[B] + E[G] − E[I]; fecha, tipos, ramo y tablas usadas", "5, 6"],
                ["2 · Distribución", "Densidad normal, cuantiles y semáforo de calidad (Berry–Esseen, N<sub>ef</sub>, γ₁)", "6"],
                ["3 · Subcarteras", "Por modalidad, tabla, sexo o tramo de edad: contratos, capitales, E, σ aislada, aportación de Euler, diversificación", "6"],
                ["4 · Flujos / ALM", "Prestaciones y primas esperadas por año, flujo neto y duraciones", "7"],
                ["5 · Contratos", "Tabla paginada y ordenable con la aportación de cada contrato; ficha «Abrir»", "4, 5"],
                ["6 · Run-off", "Provisión esperada, contratos en vigor y flujos año a año (cartera cerrada)", "8"],
                ["7 · Riesgo", "Pr(O &gt; u), VaR, TVaR y SCR (normal, NP y MC); «¿con qué probabilidad basta u?»", "9"],
                ["8 · Monte Carlo", "Histograma frente a la normal, contraste con los momentos exactos, escenarios y método inverso ilustrado", "10"],
                ["9 · Escenarios", "Tabla y tornado de escenarios, SCR de vida simplificado y escenario personalizado", "11"]],
               [0.16, 0.66, 0.18]))
    return S


def main():
    doc = Doc(str(SALIDA))
    c = contenido()
    if ERRORES_F:
        print("\n".join(ERRORES_F))
        sys.exit("Hay fórmulas que no se pueden renderizar")
    doc.multiBuild(c)
    print("PDF:", SALIDA, f"{SALIDA.stat().st_size/1024:.0f} KB")


if __name__ == "__main__":
    main()
