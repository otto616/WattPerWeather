#!/usr/bin/env python3
"""Builds the report as a Word file (opens in Google Docs) that follows ReportingGuidelines.pdf:
title page, header and footer with "page n / total", justified text of at least 10 pt, no colours, numbered sections,
table of contents and list of figures made with fields, numbered captions and APA references.

    python3 scripts/build_docx.py OUT.docx           (needs python-docx, markdown-free, Pillow)
"""
import io
import re
import sys
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
INFORME = ROOT / "docs" / "informe"
BLACK = RGBColor(0, 0, 0)
SERIF, SANS, MONO = "Times New Roman", "Arial", "Courier New"

FIGURES = [
    ("fig-08-entrada.png", "Pantalla d'entrada: el mapa 3D de fons i el formulari."),
    ("fig-09-atles.png", "L'atles: relleu real, una columna i una cortina per comarca, filtres i rànquing."),
    ("fig-10-atles-eolica.png", "L'atles en mode eòlic, amb turbines."),
    ("fig-11-targeta-comarca.png", "Targeta d'una comarca seleccionada, amb la puntuació de cada tecnologia."),
    ("fig-12-pagina-comarca.png", "Pàgina d'una comarca: nota, recurs comparat amb Catalunya, clima i instal·lacions."),
    ("fig-13-admin-usuaris.png", "Panell d'administració: usuaris."),
    ("fig-14-admin-carregues.png", "Panell d'administració: càrregues i estat de les fonts."),
    ("fig-15-admin-us.png", "Panell d'administració: estadístiques d'ús."),
    ("fig-16-ranquing.png", "Rànquing: recurs contra saturació, correlació i taula."),
]

# in-text citations (APA) added to the text of the sections
CITE = [
    ("Vam triar **Open-Meteo** per al clima i\n**el portal de dades obertes de la Generalitat (ICAEN)** per a les instal·lacions energètiques.",
     "Vam triar **Open-Meteo** per al clima (Open-Meteo, s. d.) i\n**el portal de dades obertes de la Generalitat (ICAEN)** per a les instal·lacions energètiques (Generalitat de Catalunya, s. d.)."),
    ("- **API (FastAPI).** És", "- **API (FastAPI)** (FastAPI, s. d.). És"),
    ("- **Base de dades (PostgreSQL 16).**", "- **Base de dades (PostgreSQL 16)** (PostgreSQL Global Development Group, s. d.)."),
    ("Un *circuit breaker* funciona com el diferencial de casa:", "Un *circuit breaker* (Nygard, 2018) funciona com el diferencial de casa:"),
    ("- **Eina**: Locust 2.32,", "- **Eina**: Locust 2.32 (Locust, s. d.),"),
    ("per **gRPC**, que és com un telèfon intern entre dos programes, amb un guió fix i tipat.", "per **gRPC** (gRPC Authors, s. d.), que és com un telèfon intern entre dos programes, amb un guió fix i tipat."),
    ("JWT d'accés (15 min) + refresc (7 dies) amb rotació", "JWT d'accés (15 min) + refresc (7 dies) amb rotació (Jones et al., 2015)"),
    ("les *Terrain\nTiles* d'AWS Open Data", "les *Terrain\nTiles* d'AWS Open Data (Amazon Web Services, s. d.)"),
    ("amb la llibreria three.js, que servim nosaltres mateixos.", "amb la llibreria three.js (three.js, s. d.), que servim nosaltres mateixos."),
]

REFERENCES = [
    "Amazon Web Services. (s. d.). *Terrain Tiles on AWS Open Data*. Consultat el 20 de desembre de 2026, a https://registry.opendata.aws/terrain-tiles/",
    "FastAPI. (s. d.). *FastAPI documentation*. Consultat el 20 de desembre de 2026, a https://fastapi.tiangolo.com",
    "Generalitat de Catalunya. (s. d.). *Portal de dades obertes de la Generalitat de Catalunya (ICAEN)*. Consultat el 20 de desembre de 2026, a https://analisi.transparenciacatalunya.cat/",
    "gRPC Authors. (s. d.). *gRPC for Python*. Consultat el 20 de desembre de 2026, a https://grpc.io/docs/languages/python",
    "Jones, M., Bradley, J., i Sakimura, N. (2015). *JSON Web Token (JWT)* (RFC 7519). Internet Engineering Task Force. https://www.rfc-editor.org/rfc/rfc7519",
    "Locust. (s. d.). *Locust documentation*. Consultat el 20 de desembre de 2026, a https://locust.io",
    "Nygard, M. T. (2018). *Release it! Design and deploy production-ready software* (2a ed.). Pragmatic Bookshelf.",
    "Open-Meteo. (s. d.). *Open-Meteo: free weather API*. Consultat el 20 de desembre de 2026, a https://open-meteo.com/",
    "PostgreSQL Global Development Group. (s. d.). *PostgreSQL 16 documentation*. Consultat el 20 de desembre de 2026, a https://www.postgresql.org/docs/16/",
    "three.js. (s. d.). *three.js documentation*. Consultat el 20 de desembre de 2026, a https://threejs.org",
]

counter = {"field": 0}
LANG = "ca"
BODY = 10.5
PIC_W, PIC_H = 15.5, 20.0
LIST_FIGS = True
H1_BREAK = True
SRC = INFORME
TXT = {
    "ca": dict(fig="Figura", tab="Taula", code="Quadre de codi", contents="Índex", figlist="Llista de figures", refs="13 Referències",
               header="WattPerWeather · Informe del Projecte 2 · Computació Distribuïda 2026-27", page="Pàgina",
               authors_foot="Otto Biel Ródenas i Unai Celaya Balaguer", activity="Projecte 2: Web Services",
               title="WattPerWeather: on convé construir energia renovable a Catalunya",
               course="Computació Distribuïda · Enginyeria Informàtica, quart curs · Curs 2026-27", uni="Universitat de Lleida",
               authors="**Autors:** Otto Biel Ródenas i Unai Celaya Balaguer", profs="**Professors:** Josep Lluís Lérida, Eloi Gabaldón, Jordi Vilaplana",
               date="**Data de lliurament:** 21 de desembre de 2026", repo="**Repositori:** https://github.com/otto616/WattPerWeather"),
    "en": dict(fig="Figure", tab="Table", code="Code listing", contents="Contents", figlist="List of figures", refs="13 References",
               header="WattPerWeather · Project 2 report · Distributed Computing 2026-27", page="Page",
               authors_foot="Otto Biel Ródenas and Unai Celaya Balaguer", activity="Project 2: Web Services",
               title="WattPerWeather: where to build renewable energy in Catalonia",
               course="Distributed Computing · Computer Science Degree, 4th year · Academic year 2026-27", uni="University of Lleida",
               authors="**Authors:** Otto Biel Ródenas and Unai Celaya Balaguer", profs="**Professors:** Josep Lluís Lérida, Eloi Gabaldón, Jordi Vilaplana",
               date="**Submission date:** 21 December 2026", repo="**Repository:** https://github.com/otto616/WattPerWeather"),
}
FIGURES_EN = [
    "Entry screen: the 3D map in the background and the sign-in form.",
    "The atlas: real relief, one column and one curtain per county, filters and ranking.",
    "The atlas in wind mode, with turbines.",
    "Card of a selected county, with the score of each technology.",
    "County page: score, resource compared with Catalonia, climate and installations.",
    "Admin panel: users.",
    "Admin panel: data loads and state of the sources.",
    "Admin panel: usage statistics.",
    "Ranking: resource against saturation, correlation and table.",
]
REFERENCES_EN = [
    "Amazon Web Services. (n.d.). *Terrain Tiles on AWS Open Data*. Retrieved December 20, 2026, from https://registry.opendata.aws/terrain-tiles/",
    "FastAPI. (n.d.). *FastAPI documentation*. Retrieved December 20, 2026, from https://fastapi.tiangolo.com",
    "Generalitat de Catalunya. (n.d.). *Open data portal of the Generalitat de Catalunya (ICAEN)*. Retrieved December 20, 2026, from https://analisi.transparenciacatalunya.cat/",
    "gRPC Authors. (n.d.). *gRPC for Python*. Retrieved December 20, 2026, from https://grpc.io/docs/languages/python",
    "Jones, M., Bradley, J., & Sakimura, N. (2015). *JSON Web Token (JWT)* (RFC 7519). Internet Engineering Task Force. https://www.rfc-editor.org/rfc/rfc7519",
    "Locust. (n.d.). *Locust documentation*. Retrieved December 20, 2026, from https://locust.io",
    "Nygard, M. T. (2018). *Release it! Design and deploy production-ready software* (2nd ed.). Pragmatic Bookshelf.",
    "Open-Meteo. (n.d.). *Open-Meteo: free weather API*. Retrieved December 20, 2026, from https://open-meteo.com/",
    "PostgreSQL Global Development Group. (n.d.). *PostgreSQL 16 documentation*. Retrieved December 20, 2026, from https://www.postgresql.org/docs/16/",
    "three.js. (n.d.). *three.js documentation*. Retrieved December 20, 2026, from https://threejs.org",
]


# ---------------------------------------------------------------- low level helpers
def run_fmt(run, size=BODY, bold=False, italic=False, font=SERIF):
    run.font.name = font
    run._element.rPr.rFonts.set(qn("w:eastAsia"), font)
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = BLACK


def add_field(paragraph, instr, cached="", size=BODY, bold=False, font=SERIF, dirty=False):
    """A complex field with a cached result, so any editor shows something sensible."""
    def fld(kind):
        r = paragraph.add_run()
        run_fmt(r, size, bold, font=font)
        c = OxmlElement("w:fldChar")
        c.set(qn("w:fldCharType"), kind)
        if dirty and kind == "begin":
            c.set(qn("w:dirty"), "true")
        r._element.append(c)
        return r
    fld("begin")
    r = paragraph.add_run()
    run_fmt(r, size, bold, font=font)
    t = OxmlElement("w:instrText")
    t.set(qn("xml:space"), "preserve")
    t.text = f" {instr} "
    r._element.append(t)
    fld("separate")
    rr = paragraph.add_run(cached)
    run_fmt(rr, size, bold, font=font)
    fld("end")


def inline(paragraph, text, size=BODY, base_bold=False, base_italic=False, font=SERIF):
    text = re.sub(r"\[([^\]]+)\]\((https?://[^)]+)\)", r"\1", text)
    for part in re.split(r"(\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`)", text):
        if not part:
            continue
        if part.startswith("**") and part.endswith("**"):
            r = paragraph.add_run(part[2:-2]); run_fmt(r, size, True, base_italic, font)
        elif part.startswith("`") and part.endswith("`"):
            r = paragraph.add_run(part[1:-1]); run_fmt(r, size - 1.5, base_bold, base_italic, MONO)
        elif part.startswith("*") and part.endswith("*") and len(part) > 2:
            r = paragraph.add_run(part[1:-1]); run_fmt(r, size, base_bold, True, font)
        else:
            r = paragraph.add_run(part); run_fmt(r, size, base_bold, base_italic, font)


def para(doc, text="", size=BODY, align=WD_ALIGN_PARAGRAPH.JUSTIFY, bold=False, italic=False, space_after=6, keep_next=False, style=None):
    p = doc.add_paragraph(style=style)
    p.alignment = align
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.keep_with_next = keep_next
    if text:
        inline(p, text, size, bold, italic)
    return p


title_first = [True]


def heading(doc, text, level):
    p = doc.add_heading(level=level)
    size = {1: 16, 2: 13, 3: 11.5}[level]
    r = p.add_run(text)
    run_fmt(r, size, True, level == 3, SANS)
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_before = Pt(18 if level == 1 else 12)
    p.paragraph_format.space_after = Pt(8 if level == 1 else 4)
    p.paragraph_format.keep_with_next = True
    if level == 1 and (H1_BREAK or title_first[0]):
        p.paragraph_format.page_break_before = True
        title_first[0] = False
    return p


def box(paragraph):
    pPr = paragraph._p.get_or_add_pPr()
    b = OxmlElement("w:pBdr")
    for side in ("top", "left", "bottom", "right"):
        e = OxmlElement(f"w:{side}")
        e.set(qn("w:val"), "single"); e.set(qn("w:sz"), "4"); e.set(qn("w:space"), "4"); e.set(qn("w:color"), "808080")
        b.append(e)
    pPr.append(b)


def code_block(doc, lines):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_after = Pt(8)
    p.paragraph_format.keep_together = True
    box(p)
    for i, line in enumerate(lines):
        r = p.add_run(line)
        run_fmt(r, 8, font=MONO)
        if i < len(lines) - 1:
            r.add_break()


def caption(doc, label, number, rest, with_seq=False):
    p = doc.add_paragraph(style="Caption")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER if label == TXT[LANG]["fig"] else WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_after = Pt(8)
    p.paragraph_format.keep_with_next = label != TXT[LANG]["fig"]
    r = p.add_run(f"{label} "); run_fmt(r, 10, True, False)
    if with_seq:
        add_field(p, f"SEQ {label} \\* ARABIC", str(number), size=10, bold=True)
    else:
        r = p.add_run(str(number)); run_fmt(r, 10, True, False)
    r = p.add_run(". "); run_fmt(r, 10, True, False)
    inline(p, rest, 10, False, True)
    return p


def picture(doc, path: Path):
    im = Image.open(path).convert("RGB")
    im.thumbnail((1700, 3000))
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=82)
    buf.seek(0)
    ratio = im.width / im.height
    width = min(PIC_W, PIC_H * ratio)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_with_next = True
    p.paragraph_format.space_after = Pt(2)
    p.add_run().add_picture(buf, width=Cm(width))


def table(doc, rows):
    cols = len(rows[0])
    t = doc.add_table(rows=len(rows), cols=cols)
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, row in enumerate(rows):
        for j in range(cols):
            cell = t.cell(i, j)
            cell.text = ""
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_after = Pt(1)
            inline(p, row[j] if j < len(row) else "", 9, base_bold=(i == 0))
    tr = t.rows[0]._tr.get_or_add_trPr()
    h = OxmlElement("w:tblHeader"); h.set(qn("w:val"), "true"); tr.append(h)
    for row in t.rows:
        cant = OxmlElement("w:cantSplit"); row._tr.get_or_add_trPr().append(cant)
    doc.add_paragraph().paragraph_format.space_after = Pt(4)


# ---------------------------------------------------------------- markdown reader
def blocks(text):
    lines = text.split("\n")
    i = 0
    while i < len(lines):
        line = lines[i]
        if not line.strip() or line.strip() == "---":
            i += 1
        elif line.startswith("```"):
            i += 1; code = []
            while i < len(lines) and not lines[i].startswith("```"):
                code.append(lines[i]); i += 1
            i += 1
            yield ("code", code)
        elif line.startswith("#"):
            level = len(line) - len(line.lstrip("#"))
            yield ("h", level, line.lstrip("# ").strip()); i += 1
        elif line.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-{2,}:?", c) for c in cells):
                    rows.append(cells)
                i += 1
            yield ("table", rows)
        elif re.match(r"!\[[^\]]*\]\(([^)]+)\)", line.strip()):
            yield ("img", re.match(r"!\[[^\]]*\]\(([^)]+)\)", line.strip()).group(1)); i += 1
        elif re.match(r"^(\s*)([-*]|\d+\.)\s", line):
            items = []; ordered = bool(re.match(r"^\s*\d+\.", line))
            while i < len(lines) and re.match(r"^(\s*)([-*]|\d+\.)\s", lines[i]):
                item = re.sub(r"^\s*([-*]|\d+\.)\s", "", lines[i]); i += 1
                while i < len(lines) and lines[i].startswith("  ") and not re.match(r"^(\s*)([-*]|\d+\.)\s", lines[i]) and lines[i].strip():
                    item += " " + lines[i].strip(); i += 1
                items.append(item)
            yield ("list", ordered, items)
        elif line.startswith(">"):
            quote = []
            while i < len(lines) and lines[i].startswith(">"):
                quote.append(lines[i].lstrip("> ")); i += 1
            yield ("p", " ".join(quote))
        else:
            para_lines = []
            while i < len(lines) and lines[i].strip() and not re.match(r"^(#|```|\||!\[|>|\s*([-*]|\d+\.)\s)", lines[i]):
                para_lines.append(lines[i].strip()); i += 1
            yield ("p", " ".join(para_lines))


def build(out: Path):
    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21), Cm(29.7)
    sec.left_margin = sec.right_margin = Cm(2.3)
    sec.top_margin = sec.bottom_margin = Cm(2.2)
    sec.different_first_page_header_footer = True
    for name in ("Normal", "Caption"):
        st = doc.styles[name]
        st.font.name = SERIF; st.font.size = Pt(11 if name == "Normal" else 10); st.font.color.rgb = BLACK
        st.element.rPr.rFonts.set(qn("w:eastAsia"), SERIF)
    for n in (1, 2, 3):
        st = doc.styles[f"Heading {n}"]
        st.font.name = SANS; st.font.color.rgb = BLACK; st.font.bold = True

    # header and footer: useful information and "page n / total"
    hp = sec.header.paragraphs[0]
    hp.alignment = WD_ALIGN_PARAGRAPH.LEFT
    r = hp.add_run(TXT[LANG]["header"]); run_fmt(r, 9, italic=True)
    fp = sec.footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = fp.add_run(f'{TXT[LANG]["authors_foot"]} · {TXT[LANG]["page"]} '); run_fmt(r, 9)
    add_field(fp, "PAGE", "2", size=9)
    r = fp.add_run(" / "); run_fmt(r, 9)
    add_field(fp, "NUMPAGES", "40", size=9)

    # ---- title page
    for _ in range(5):
        para(doc, "", space_after=14)
    para(doc, TXT[LANG]["activity"], 13, WD_ALIGN_PARAGRAPH.CENTER, bold=True, space_after=26)
    p = para(doc, "", align=WD_ALIGN_PARAGRAPH.CENTER, space_after=26)
    r = p.add_run(TXT[LANG]["title"]); run_fmt(r, 24, True, font=SANS)
    for text in (TXT[LANG]["course"], TXT[LANG]["uni"]):
        para(doc, text, 12, WD_ALIGN_PARAGRAPH.CENTER, space_after=6)
    para(doc, "", space_after=24)
    para(doc, TXT[LANG]["authors"], 12, WD_ALIGN_PARAGRAPH.CENTER, space_after=6)
    para(doc, TXT[LANG]["profs"], 12, WD_ALIGN_PARAGRAPH.CENTER, space_after=6)
    para(doc, TXT[LANG]["date"], 12, WD_ALIGN_PARAGRAPH.CENTER, space_after=6)
    para(doc, TXT[LANG]["repo"], 12, WD_ALIGN_PARAGRAPH.CENTER, space_after=6)

    # ---- collect headings and figures for the cached field results
    files = [f for f in sorted(SRC.glob("[0-1][0-9]-*.md")) if not f.name.startswith("00-")]
    texts = []
    for f in files:
        t = f.read_text(encoding="utf-8")
        t = re.sub(r"^.*Dibuixar.*\n?", "", t, flags=re.M)
        t = re.sub(r"\s*\*\(`img/[^`]+`\)\*", "", t)
        t = t.replace("*(Otto: afegeix aquí què has comprovat tu mateix.)*", "**[PENDENT: Otto afegeix aquí què ha comprovat ell mateix.]**")
        t = t.replace("*(Pendent: un paràgraf de cadascú, en primera persona, amb el que ha après i què se\nn'emporta professionalment.)*", "**[PENDENT: un paràgraf de cadascú, en primera persona.]**")
        if LANG == "ca":
            for old, new in CITE:
                t = t.replace(old, new)
        if f.name.startswith("08-") and LANG == "ca":
            t = re.sub(r"\*\*Figures 8 a 16\*\*.*", "@@FIGS@@", t, flags=re.S)
        texts.append(t)
    toc = []
    figs = []
    for t in texts:
        for kind, *rest in blocks(t):
            if kind == "h" and rest[0] in (1, 2):
                title = rest[1].replace("·", "").replace("  ", " ").strip()
                toc.append((rest[0], title))
            if kind == "p":
                m = re.match(r"\*\*(?:Figura|Figure) (\d+)\.\*\*\s*(.*)", rest[0])
                if m:
                    figs.append((int(m.group(1)), m.group(2)))
    for k, (_, c) in enumerate(FIGURES if LIST_FIGS else []):
        figs.append((8 + k, FIGURES_EN[k] if LANG == "en" else c))
    figs.append((100, "Referències"))  # placeholder removed below
    figs = sorted({n: c for n, c in figs if n != 100}.items())

    # ---- table of contents and list of figures (fields: Word updates them on opening)
    p = para(doc, "", space_after=10)
    p.paragraph_format.page_break_before = True
    r = p.add_run(TXT[LANG]["contents"]); run_fmt(r, 16, True, font=SANS)
    first = para(doc, "", align=WD_ALIGN_PARAGRAPH.LEFT, space_after=2)
    add_field(first, 'TOC \\o "1-2" \\h \\z \\u', "", dirty=True)
    for level, title in toc:
        q = para(doc, "", align=WD_ALIGN_PARAGRAPH.LEFT, space_after=1)
        q.paragraph_format.left_indent = Cm(0.8 * (level - 1))
        rr = q.add_run(title); run_fmt(rr, 10.5, level == 1)
    if LIST_FIGS:
        p = para(doc, "", space_after=10)
        p.paragraph_format.page_break_before = True
        r = p.add_run(TXT[LANG]["figlist"]); run_fmt(r, 16, True, font=SANS)
        first = para(doc, "", align=WD_ALIGN_PARAGRAPH.LEFT, space_after=2)
        add_field(first, f'TOC \\h \\z \\c "{TXT[LANG]["fig"]}"', "", dirty=True)
        for n, c in figs:
            q = para(doc, "", align=WD_ALIGN_PARAGRAPH.LEFT, space_after=1)
            rr = q.add_run(f"{TXT[LANG]['fig']} {n}. {re.sub(r'[*`]', '', c)}"); run_fmt(rr, 10)

    # ---- body
    for t in texts:
        pending_fig = None
        stream = list(blocks(t))
        k = 0
        while k < len(stream):
            kind, *rest = stream[k]
            k += 1
            if kind == "h":
                level, title = rest
                title = title.replace(" · ", " ").replace("·", "").strip()
                heading(doc, title, min(level, 3))
            elif kind == "p":
                text = rest[0]
                if text == "@@FIGS@@":
                    for n, (name, cap) in enumerate(FIGURES, start=8):
                        picture(doc, INFORME / "img" / name)
                        caption(doc, TXT[LANG]["fig"], n, FIGURES_EN[n - 8] if LANG == "en" else cap, with_seq=True)
                    continue
                m = re.match(r"\*\*(Figura|Taula|Quadre de codi|Figure|Table|Code listing) ([\w]+)\.\*\*\s*(.*)", text) or re.match(r"\*\*(Figura|Taula|Quadre de codi|Figure|Table|Code listing) ([\w]+)\. (.*?)\*\*\s*(.*)", text)
                if m and m.group(1) in ("Figura", "Figure"):
                    pending_fig = (int(m.group(2)), m.group(3))
                elif m:
                    caption(doc, m.group(1), m.group(2), m.group(3))
                else:
                    para(doc, text)
            elif kind == "list":
                ordered, items = rest
                for n, item in enumerate(items, start=1):
                    p = doc.add_paragraph(style=None if ordered else "List Bullet")
                    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
                    p.paragraph_format.space_after = Pt(3)
                    if ordered:                                  # numbers typed so that every list starts at 1
                        p.paragraph_format.left_indent = Cm(0.9)
                        p.paragraph_format.first_line_indent = Cm(-0.6)
                        r = p.add_run(f"{n}. "); run_fmt(r, BODY)
                    inline(p, item)
            elif kind == "table":
                table(doc, rest[0])
            elif kind == "code":
                code_block(doc, rest[0])
                if pending_fig:
                    caption(doc, TXT[LANG]["fig"], pending_fig[0], pending_fig[1], with_seq=True); pending_fig = None
            elif kind == "img":
                path = (SRC / rest[0]).resolve()
                if path.exists():
                    picture(doc, path)
                if pending_fig:
                    caption(doc, TXT[LANG]["fig"], pending_fig[0], pending_fig[1], with_seq=True); pending_fig = None
        if pending_fig:
            caption(doc, TXT[LANG]["fig"], pending_fig[0], pending_fig[1], with_seq=True)

    # ---- references (APA)
    heading(doc, TXT[LANG]["refs"], 1)
    for ref in (REFERENCES_EN if LANG == "en" else REFERENCES):
        p = para(doc, ref, 10.5, WD_ALIGN_PARAGRAPH.LEFT, space_after=5)
        p.paragraph_format.left_indent = Cm(1.0)
        p.paragraph_format.first_line_indent = Cm(-1.0)
    doc.save(out)
    print("saved", out)


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[2] == "en":
        LANG = "en"
        SRC = INFORME / "en"
        PIC_W, PIC_H, LIST_FIGS, H1_BREAK = 12.5, 8.5, False, False
    build(Path(sys.argv[1]))
