"""Build the intern handover PDF from docs/HANDOVER.md (a small Markdown subset).

Usage (from the repo root, needs `pip install reportlab`; uses Windows Arial/Consolas fonts):
    python docs/build_handover_pdf.py docs/HANDOVER.md docs/Safar-Intern-Handover.pdf
"""

import re
import sys
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    KeepTogether,
    NextPageTemplate,
    PageBreak,
    PageTemplate,
    Paragraph,
    Preformatted,
    Spacer,
    Table,
    TableStyle,
)
from reportlab.platypus.tableofcontents import TableOfContents

SRC = Path(sys.argv[1])
OUT = Path(sys.argv[2])
REPO = "https://github.com/swatiXO/learning-ecosystem"

F = "C:/Windows/Fonts/"
pdfmetrics.registerFont(TTFont("Body", F + "arial.ttf"))
pdfmetrics.registerFont(TTFont("Body-Bold", F + "arialbd.ttf"))
pdfmetrics.registerFont(TTFont("Body-Italic", F + "ariali.ttf"))
pdfmetrics.registerFont(TTFont("Body-BoldItalic", F + "arialbi.ttf"))
pdfmetrics.registerFont(TTFont("Mono", F + "consola.ttf"))
pdfmetrics.registerFont(TTFont("Mono-Bold", F + "consolab.ttf"))
from reportlab.pdfbase.pdfmetrics import registerFontFamily  # noqa: E402

registerFontFamily("Body", normal="Body", bold="Body-Bold", italic="Body-Italic",
                   boldItalic="Body-BoldItalic")
registerFontFamily("Mono", normal="Mono", bold="Mono-Bold", italic="Mono", boldItalic="Mono-Bold")

INK = colors.HexColor("#1F2933")
MUTED = colors.HexColor("#5F6B7A")
ACCENT = colors.HexColor("#1D6F72")
ACCENT_SOFT = colors.HexColor("#E6F2F2")
RULE = colors.HexColor("#D5DBE1")
CODE_BG = colors.HexColor("#F4F6F8")
WARN_BG = colors.HexColor("#FFF6E0")
WARN_EDGE = colors.HexColor("#D99A00")

body = ParagraphStyle("body", fontName="Body", fontSize=10, leading=14.5, textColor=INK,
                      spaceAfter=6, alignment=TA_LEFT)
h1 = ParagraphStyle("h1", parent=body, fontName="Body-Bold", fontSize=17, leading=22,
                    textColor=ACCENT, spaceBefore=18, spaceAfter=8, keepWithNext=1)
toc_title = ParagraphStyle("toctitle", parent=h1, spaceBefore=4)
h2 = ParagraphStyle("h2", parent=body, fontName="Body-Bold", fontSize=12.5, leading=17,
                    textColor=INK, spaceBefore=10, spaceAfter=4, keepWithNext=1)
bullet = ParagraphStyle("bullet", parent=body, spaceAfter=3)
cell = ParagraphStyle("cell", parent=body, fontSize=8.8, leading=12, spaceAfter=0)
cell_head = ParagraphStyle("cellh", parent=cell, fontName="Body-Bold", textColor=colors.white)
code = ParagraphStyle("code", fontName="Mono", fontSize=8.3, leading=11.2, textColor=INK)
warn = ParagraphStyle("warn", parent=body, spaceAfter=0)
toc_l0 = ParagraphStyle("toc0", parent=body, fontSize=10.5, leading=17, leftIndent=0)
toc_l1 = ParagraphStyle("toc1", parent=body, fontSize=9.5, leading=14, leftIndent=14,
                        textColor=MUTED)


def inline(text: str) -> str:
    text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    parts = re.split(r"(`[^`]+`)", text)
    out = []
    for p in parts:
        if p.startswith("`") and p.endswith("`") and len(p) > 1:
            out.append(f'<font name="Mono" size="8.8" color="#0F4C5C">{p[1:-1]}</font>')
        else:
            p = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", p)
            p = re.sub(r"(https?://[^\s,;)]+)",
                       r'<link href="\1" color="#1D6F72"><u>\1</u></link>', p)
            out.append(p)
    return "".join(out)


class Doc(BaseDocTemplate):
    def afterFlowable(self, flowable):
        if isinstance(flowable, Paragraph) and flowable.style.name in ("h1", "h2"):
            level = 0 if flowable.style.name == "h1" else 1
            text = flowable.getPlainText()
            key = f"h{id(flowable)}"
            self.canv.bookmarkPage(key)
            self.canv.addOutlineEntry(text, key, level=level, closed=level > 0)
            if level == 0:
                self.notify("TOCEntry", (level, text, self.page, key))


def cover(canvas, doc):
    w, h = A4
    canvas.saveState()
    canvas.setFillColor(ACCENT)
    canvas.rect(0, h - 120 * mm, w, 120 * mm, stroke=0, fill=1)
    canvas.setFillColor(colors.white)
    canvas.setFont("Body", 12)
    canvas.drawString(22 * mm, h - 40 * mm, "LEARNING ECOSYSTEM")
    canvas.setFont("Body-Bold", 34)
    canvas.drawString(22 * mm, h - 62 * mm, "Safar")
    canvas.setFont("Body-Bold", 22)
    canvas.drawString(22 * mm, h - 76 * mm, "Intern Handover Guide")
    canvas.setFont("Body", 11.5)
    canvas.drawString(22 * mm, h - 90 * mm,
                      "Project documentation, working guidelines and current status")
    canvas.setFillColor(INK)
    canvas.setFont("Body-Bold", 11)
    canvas.drawString(22 * mm, h - 140 * mm, "Repository")
    canvas.setFont("Body", 11)
    canvas.setFillColor(ACCENT)
    canvas.drawString(22 * mm, h - 147 * mm, REPO)
    tw = canvas.stringWidth(REPO, "Body", 11)
    canvas.linkURL(REPO, (22 * mm, h - 149 * mm, 22 * mm + tw, h - 143 * mm), relative=0)
    canvas.setFillColor(INK)
    canvas.setFont("Body-Bold", 11)
    canvas.drawString(22 * mm, h - 162 * mm, "Handover date")
    canvas.setFont("Body", 11)
    canvas.drawString(22 * mm, h - 169 * mm, "30 November 2026")
    canvas.setFont("Body-Bold", 11)
    canvas.drawString(22 * mm, h - 184 * mm, "Read first")
    canvas.setFont("Body", 11)
    canvas.drawString(22 * mm, h - 191 * mm,
                      "Section 1 (where the code is) and section 3 (the ten rules).")
    canvas.setFillColor(MUTED)
    canvas.setFont("Body", 8.5)
    canvas.drawString(22 * mm, 18 * mm,
                      "Source: docs/HANDOVER.md in the repository. Update that file, then "
                      "rebuild this PDF.")
    canvas.restoreState()


def page(canvas, doc):
    w, h = A4
    canvas.saveState()
    canvas.setStrokeColor(RULE)
    canvas.setLineWidth(0.6)
    canvas.line(20 * mm, h - 14 * mm, w - 20 * mm, h - 14 * mm)
    canvas.line(20 * mm, 14 * mm, w - 20 * mm, 14 * mm)
    canvas.setFont("Body", 8)
    canvas.setFillColor(MUTED)
    canvas.drawString(20 * mm, h - 11.5 * mm, "Safar · Intern Handover Guide")
    canvas.drawRightString(w - 20 * mm, h - 11.5 * mm, "30 November 2026")
    canvas.drawString(20 * mm, 9.5 * mm, REPO)
    canvas.linkURL(REPO, (20 * mm, 8.5 * mm, 90 * mm, 12.5 * mm), relative=0)
    canvas.drawRightString(w - 20 * mm, 9.5 * mm, f"Page {doc.page}")
    canvas.restoreState()


def make_table(rows: list[list[str]], width: float) -> Table:
    ncol = len(rows[0])
    lengths = [max(len(r[i]) for r in rows) for i in range(ncol)]
    total = sum(min(x, 90) for x in lengths) or 1
    widths = [max(width * min(x, 90) / total, 22 * mm) for x in lengths]
    scale = width / sum(widths)
    widths = [x * scale for x in widths]
    data = [[Paragraph(inline(c), cell_head if i == 0 else cell) for c in r]
            for i, r in enumerate(rows)]
    t = Table(data, colWidths=widths, repeatRows=1)
    style = [
        ("BACKGROUND", (0, 0), (-1, 0), ACCENT),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LINEBELOW", (0, 0), (-1, -1), 0.4, RULE),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 3.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
    ]
    for r in range(2, len(rows), 2):
        style.append(("BACKGROUND", (0, r), (-1, r), colors.HexColor("#F7F9FA")))
    t.setStyle(TableStyle(style))
    return t


def build() -> None:
    lines = SRC.read_text(encoding="utf-8").splitlines()
    W = A4[0] - 40 * mm
    story: list = [NextPageTemplate("content"), PageBreak()]
    toc = TableOfContents()
    toc.levelStyles = [toc_l0, toc_l1]
    story += [Paragraph("Contents", toc_title), toc, PageBreak()]

    i = 0
    first_h1_seen = False
    para: list[str] = []

    def flush():
        if para:
            story.append(Paragraph(inline(" ".join(para)), body))
            para.clear()

    while i < len(lines):
        line = lines[i]
        s = line.strip()
        if s.startswith("```"):
            flush()
            i += 1
            buf = []
            while i < len(lines) and not lines[i].strip().startswith("```"):
                buf.append(lines[i])
                i += 1
            pre = Preformatted("\n".join(buf), code)
            t = Table([[pre]], colWidths=[W])
            t.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, -1), CODE_BG),
                ("BOX", (0, 0), (-1, -1), 0.4, RULE),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]))
            story += [t, Spacer(1, 6)]
            i += 1
            continue
        if s.startswith("# "):
            flush()  # document title: shown on the cover instead
            i += 1
            continue
        if s.startswith("## "):
            flush()
            if s[3:5] in ("4.", "7.", "9."):
                story.append(PageBreak())
            first_h1_seen = True
            story.append(Paragraph(inline(s[3:]), h1))
            i += 1
            continue
        if s.startswith("### "):
            flush()
            story.append(Paragraph(inline(s[4:]), h2))
            i += 1
            continue
        if s.startswith(">"):
            flush()
            buf = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                buf.append(lines[i].strip().lstrip(">").strip())
                i += 1
            t = Table([[Paragraph(inline(" ".join(buf)), warn)]], colWidths=[W])
            t.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, -1), WARN_BG),
                ("LINEBEFORE", (0, 0), (0, -1), 3, WARN_EDGE),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
            ]))
            story += [t, Spacer(1, 8)]
            continue
        if s.startswith("|"):
            flush()
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-{2,}:?", c) for c in cells):
                    rows.append(cells)
                i += 1
            story += [make_table(rows, W), Spacer(1, 8)]
            continue
        m = re.match(r"^(\s*)([-*]|\d+\.)\s+(.*)$", line)
        if m:
            flush()
            indent = len(m.group(1)) // 2
            marker = m.group(2)
            text = m.group(3)
            i += 1
            while i < len(lines) and lines[i].startswith(" " * (2 * indent + 3)) and \
                    not re.match(r"^\s*([-*]|\d+\.)\s+", lines[i]):
                text += " " + lines[i].strip()
                i += 1
            sym = "•" if marker in "-*" else marker
            if indent:
                sym = "–" if marker in "-*" else marker
            st = ParagraphStyle("b", parent=bullet, leftIndent=14 + 14 * indent,
                                bulletIndent=2 + 14 * indent)
            story.append(Paragraph(inline(text), st, bulletText=sym))
            continue
        if not s:
            flush()
            i += 1
            continue
        para.append(s)
        i += 1
    flush()

    doc = Doc(str(OUT), pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm,
              topMargin=20 * mm, bottomMargin=20 * mm,
              title="Safar - Intern Handover Guide",
              author="Learning Ecosystem project", subject="Intern handover")
    frame = Frame(20 * mm, 20 * mm, W, A4[1] - 40 * mm, id="f")
    doc.addPageTemplates([
        PageTemplate(id="cover", frames=[frame], onPage=cover),
        PageTemplate(id="content", frames=[frame], onPage=page),
    ])
    doc.multiBuild(story)


build()
print("wrote", OUT)
