#!/usr/bin/env python3
"""Builds the PDFs for the delivery with Google Chrome (headless): the report, the speaker notes and the slides.

    python3 scripts/build_pdfs.py OUT_DIR [SLIDES_DIR]

The report joins docs/informe/*.md; the notes come from docs/NOTES-OTTO.md; the slides are the HTML files of the
Slides artifact (SLIDES_DIR holds project/deck.css and project/slides/*.html).
Needs: python3 -m pip install markdown, and google-chrome.
"""
import re
import subprocess
import sys
from pathlib import Path

import markdown

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "web" / "public" / "fonts"
CHROME = "google-chrome"


def chrome_pdf(html: Path, pdf: Path):
    subprocess.run([CHROME, "--headless=new", "--no-sandbox", "--disable-gpu", "--no-pdf-header-footer",
                    "--virtual-time-budget=8000", f"--print-to-pdf={pdf}", f"file://{html}"], check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def md_html(text: str) -> str:
    return markdown.markdown(text, extensions=["tables", "fenced_code", "sane_lists"])


DOC_CSS = """
@page { size: A4; margin: 2.3cm 2.2cm 2.3cm 2.2cm;
  @top-left { content: "WattPerWeather · %(header)s"; font: 8.5pt 'Liberation Serif', serif; }
  @bottom-right { content: counter(page) "/" counter(pages); font: 9pt 'Liberation Serif', serif; } }
body { font: 10.5pt/1.45 'Liberation Serif', 'Times New Roman', serif; color: #000; text-align: justify; hyphens: auto; }
h1 { font: bold 17pt 'Liberation Sans', Arial, sans-serif; margin: 0 0 10pt; page-break-before: always; }
h1.first { page-break-before: avoid; }
h2 { font: bold 13pt 'Liberation Sans', Arial, sans-serif; margin: 16pt 0 6pt; }
h3 { font: bold italic 11pt 'Liberation Sans', Arial, sans-serif; margin: 12pt 0 4pt; }
p { margin: 0 0 7pt; } li { margin-bottom: 3pt; }
table { border-collapse: collapse; width: 100%%; margin: 8pt 0; font-size: 8.8pt; text-align: left; page-break-inside: avoid; }
th, td { border: .6pt solid #000; padding: 3pt 5pt; vertical-align: top; } th { font-weight: bold; background: #eee; }
code { font: 8.6pt 'Liberation Mono', monospace; } pre { font: 7.8pt/1.3 'Liberation Mono', monospace; white-space: pre-wrap; word-break: break-all;
  border: .5pt solid #888; padding: 5pt 7pt; text-align: left; page-break-inside: avoid; }
img { max-width: 100%%; max-height: 11.5cm; display: block; margin: 6pt auto; } .fig { text-align: center; page-break-inside: avoid; }
.fig p { font-size: 9pt; font-style: italic; text-align: center; }
blockquote { margin: 6pt 0; padding-left: 8pt; border-left: 2pt solid #000; font-size: 9.5pt; }
.cover { text-align: center; padding-top: 4cm; page-break-after: always; } .cover h1 { page-break-before: avoid; font-size: 24pt; margin-bottom: 20pt; }
.cover p { text-align: center; font-size: 12pt; } .toc { text-align: left; list-style: none; padding-left: 0; } .toc li { margin-bottom: 3pt; }
"""

FIGURES = [
    ("fig-08-entrada.png", "Figura 8. Pantalla d'entrada: el mapa 3D de fons i el formulari."),
    ("fig-09-atles.png", "Figura 9. L'atles: relleu real, una columna i una cortina per comarca, filtres i rànquing."),
    ("fig-10-atles-eolica.png", "Figura 10. L'atles en mode eòlic, amb turbines."),
    ("fig-11-targeta-comarca.png", "Figura 11. Targeta d'una comarca seleccionada, amb la puntuació de cada tecnologia."),
    ("fig-12-pagina-comarca.png", "Figura 12. Pàgina d'una comarca: nota, recurs comparat amb Catalunya, clima i instal·lacions."),
    ("fig-13-admin-usuaris.png", "Figura 13. Panell d'administració: usuaris."),
    ("fig-14-admin-carregues.png", "Figura 14. Panell d'administració: càrregues i estat de les fonts."),
    ("fig-15-admin-us.png", "Figura 15. Panell d'administració: estadístiques d'ús."),
    ("fig-16-ranquing.png", "Figura 16. Rànquing: recurs contra saturació, correlació i taula."),
]


def report(out: Path):
    parts = []
    toc = []
    for f in sorted((ROOT / "docs" / "informe").glob("[0-1][0-9]-*.md")):
        if f.name.startswith("00-"):
            continue
        text = f.read_text(encoding="utf-8")
        text = re.sub(r"^.*Dibuixar.*\n?", "", text, flags=re.M)
        text = re.sub(r"\s*\*\(`img/[^`]+`\)\*", "", text)
        text = text.replace("*(Otto: afegeix aquí què has comprovat tu mateix.)*", "**[PENDENT — Otto: afegeix aquí què has comprovat tu mateix.]**")
        text = text.replace("*(Pendent: un paràgraf de cadascú, en primera persona, amb el que ha après i què se\nn'emporta professionalment.)*",
                            "**[PENDENT — un paràgraf de cadascú, en primera persona.]**")
        title = text.splitlines()[0].lstrip("# ").replace("·", "").strip()
        toc.append(title)
        if f.name.startswith("08-"):
            text = re.sub(r"\*\*Figures 8 a 16\*\*.*", "@@FIGS@@", text, flags=re.S)
        html = md_html(text)
        html = re.sub(r'<img alt="([^"]*)" src="img/', r'<img alt="\1" src="file://%s/docs/informe/img/' % ROOT, html)
        html = html.replace("<p>@@FIGS@@</p>", "".join(
            f'<div class="fig"><img src="file://{ROOT}/docs/informe/img/{n}"><p>{c}</p></div>' for n, c in FIGURES))
        parts.append(html)
    cover = f"""<div class="cover"><h1>WattPerWeather: on convé construir energia renovable a Catalunya</h1>
<p><b>Projecte 2: Web Services</b></p><p>Computació Distribuïda · Enginyeria Informàtica, quart curs · 2026-27</p><br>
<p>Otto Biel Ródenas i Unai Celaya Balaguer</p><p>Professors: Josep Lluís Lérida, Eloi Gabaldón, Jordi Vilaplana</p><br>
<p>21 de desembre de 2026</p><p>Repositori: https://github.com/otto616/WattPerWeather</p></div>
<h1 class="first">Índex</h1><ol class="toc">{''.join(f'<li>{t}</li>' for t in toc)}</ol>"""
    page = out / "informe.html"
    page.write_text(f"<!doctype html><meta charset='utf-8'><style>{DOC_CSS % {'header': 'Informe del Projecte 2'}}</style>{cover}{''.join(parts)}", encoding="utf-8")
    chrome_pdf(page, out / "Informe-WattPerWeather.pdf")


def notes(out: Path):
    html = md_html((ROOT / "docs" / "GUIO-PRESENTACIO.md").read_text(encoding="utf-8"))
    html = html.replace("<h1>", '<h1 class="first">', 1)
    page = out / "notes.html"
    page.write_text(f"<!doctype html><meta charset='utf-8'><style>{DOC_CSS % {'header': 'Guió de la presentació'}} h1 {{ page-break-before: auto; }} h1:nth-of-type(n+3) {{ page-break-before: always; }} h2 {{ page-break-after: avoid; }}</style>{html}", encoding="utf-8")
    chrome_pdf(page, out / "Guio-i-preguntes-WattPerWeather.pdf")


def connector(match):
    attrs = dict(re.findall(r'(\w[\w-]*)="([^"]*)"', match.group(0)))
    style = match.group(0)
    colour = re.search(r"color:\s*(#[0-9a-fA-F]{3,6})", style)
    width = re.search(r"border-width:\s*(\d+)px", style)
    c = colour.group(1) if colour else "#14232c"
    w = width.group(1) if width else "5"
    x1, y1, x2, y2 = (float(attrs[k]) for k in ("x1", "y1", "x2", "y2"))
    pts = [(x1, y1), (x1, y2), (x2, y2)] if attrs.get("route") == "vh" else [(x1, y1), (x2, y2)]
    both = attrs.get("head") == "both"
    d = " ".join(f"{x},{y}" for x, y in pts)
    return (f'<svg style="position:absolute;left:0;top:0;pointer-events:none" width="1920" height="1080"><defs>'
            f'<marker id="m{abs(hash(d))}" markerWidth="8" markerHeight="8" refX="6" refY="4" orient="auto-start-reverse"><path d="M0 0L8 4L0 8Z" fill="{c}"/></marker></defs>'
            f'<polyline points="{d}" fill="none" stroke="{c}" stroke-width="{w}" marker-end="url(#m{abs(hash(d))})"'
            f'{f" marker-start=\"url(#m{abs(hash(d))})\"" if both else ""}/></svg>')


def slides(out: Path, src: Path):
    css = (src / "project" / "deck.css").read_text(encoding="utf-8")
    order = ["cover", "idea", "dades", "calcul", "demo", "arquitectura", "ingestio", "fallada", "carrega", "qualitat", "conclusions", "preguntes"]
    pages = []
    for name in order:
        h = (src / "project" / "slides" / f"{name}.html").read_text(encoding="utf-8")
        h = re.sub(r"<aside>.*?</aside>", "", h, flags=re.S)
        h = re.sub(r"<x-connector[^>]*></x-connector>", connector, h)
        h = re.sub(r'src="/_blob/[0-9a-f]+"', f'src="file://{ROOT}/docs/informe/img/slide-atles-fosc.png"', h)
        pages.append(h)
    fonts = f"""@font-face{{font-family:'Bricolage Grotesque';src:url('file://{FONTS}/BricolageGrotesque-Variable.woff2');font-weight:200 800}}
@font-face{{font-family:'Instrument Sans';src:url('file://{FONTS}/InstrumentSans-Variable.woff2');font-weight:400 700}}"""
    page = out / "slides.html"
    page.write_text(f"""<!doctype html><meta charset='utf-8'><style>{fonts}{css}
@page {{ size: 1920px 1080px; margin: 0 }} html, body {{ margin: 0 }}
section {{ position: relative; width: 1920px; height: 1080px; overflow: hidden; page-break-after: always; break-after: page; }}
x-connector {{ display: none }}</style>{''.join(pages)}""", encoding="utf-8")
    chrome_pdf(page, out / "Presentacio-WattPerWeather.pdf")


if __name__ == "__main__":
    out = Path(sys.argv[1]).resolve()
    out.mkdir(parents=True, exist_ok=True)
    report(out)
    notes(out)
    if len(sys.argv) > 2:
        slides(out, Path(sys.argv[2]).resolve())
    print("ok", [p.name for p in out.glob("*.pdf")])
