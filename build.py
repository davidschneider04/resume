# /// script
# requires-python = ">=3.11"
# dependencies = ["python-docx>=1.1"]
# ///
"""Build DavidSchneiderResume.docx, .pdf and .svg from resume.toml.

The .docx is the only layout. LibreOffice renders it to PDF and pdftocairo
turns the PDF's page into SVG, so all three look alike. Arial is used because
LibreOffice substitutes Liberation Sans, which has the same character widths:
lines break in the same places in Word as in the PDF.
"""

import argparse
import re
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "DavidSchneiderResume"
SOURCE = ROOT / "resume.toml"

FONT = "Arial"
BODY_PT = 9.5
MARGIN = Inches(0.5)
PAGE_W, PAGE_H = Inches(8.5), Inches(11)  # US Letter
TEXT_W = PAGE_W - 2 * MARGIN
BAND = "E7E6E6"  # section header shading
SEP = " · "  # middle dot between inline items

# Elements that must follow <w:shd> inside <w:pPr>; Word rejects a document
# whose paragraph properties are out of schema order.
AFTER_SHD = (
    "w:tabs", "w:suppressAutoHyphens", "w:kinsoku", "w:wordWrap", "w:overflowPunct",
    "w:topLinePunct", "w:autoSpaceDE", "w:autoSpaceDN", "w:bidi", "w:adjustRightInd",
    "w:snapToGrid", "w:spacing", "w:ind", "w:contextualSpacing", "w:mirrorIndents",
    "w:suppressOverlap", "w:jc", "w:textDirection", "w:textAlignment",
    "w:textboxTightWrap", "w:outlineLvl", "w:divId", "w:cnfStyle", "w:rPr",
    "w:sectPr", "w:pPrChange",
)


class Resume:
    def __init__(self):
        self.doc = Document()
        section = self.doc.sections[0]
        section.page_width, section.page_height = PAGE_W, PAGE_H
        for side in ("left", "right", "top", "bottom"):
            setattr(section, f"{side}_margin", MARGIN)
        normal = self.doc.styles["Normal"]
        normal.font.name = FONT
        normal.font.size = Pt(BODY_PT)
        # Without eastAsia, Word falls back to the theme font for some text.
        normal.element.get_or_add_rPr().get_or_add_rFonts().set(qn("w:eastAsia"), FONT)
        normal.paragraph_format.space_after = Pt(0)
        normal.paragraph_format.line_spacing = 1.0
        # The template's bullet is U+F0B7 in the Symbol font, a private-use
        # character that an ATS reads out of the PDF as junk.
        for lvl_text in self.doc.part.numbering_part.element.iter(qn("w:lvlText")):
            if lvl_text.get(qn("w:val")) == "":
                lvl_text.set(qn("w:val"), "•")
                for fonts in lvl_text.getparent().iter(qn("w:rFonts")):
                    fonts.set(qn("w:ascii"), FONT)
                    fonts.set(qn("w:hAnsi"), FONT)

    def para(self, *, before=0, after=0, align=None, tab=False, style=None):
        p = self.doc.add_paragraph(style=style)
        p.paragraph_format.space_before = Pt(before)
        p.paragraph_format.space_after = Pt(after)
        if align is not None:
            p.alignment = align
        if tab:  # dates and years sit against the right margin
            p.paragraph_format.tab_stops.add_tab_stop(TEXT_W, WD_TAB_ALIGNMENT.RIGHT)
        return p

    @staticmethod
    def run(p, text, *, size=BODY_PT, bold=False, italic=False, caps=False):
        r = p.add_run(text)
        r.font.size = Pt(size)
        r.bold, r.italic, r.font.small_caps = bold, italic, caps
        return r

    def heading(self, text):
        p = self.para(before=7, after=3)
        p.paragraph_format.keep_with_next = True
        shd = OxmlElement("w:shd")
        shd.set(qn("w:val"), "clear")
        shd.set(qn("w:color"), "auto")
        shd.set(qn("w:fill"), BAND)
        p._p.get_or_add_pPr().insert_element_before(shd, *AFTER_SHD)
        self.run(p, text, size=11, bold=True, caps=True)

    def bullet(self, text):
        p = self.para(style="List Bullet")
        p.paragraph_format.left_indent = Inches(0.2)
        p.paragraph_format.first_line_indent = Inches(-0.14)
        self.run(p, text)

    def save(self, path, title):
        self.doc.core_properties.title = title
        self.doc.core_properties.author = title.split(" Resume")[0]
        self.doc.save(path)


def pick(items, variant):
    """The text of each item that belongs in this variant.

    An item is a plain string (in every variant) or {text, only}, which is
    in only the variants that `only` names.
    """
    for item in items:
        if isinstance(item, str):
            yield item
        elif variant in item.get("only", []):
            yield item["text"]


def build_docx(data, path, variant):
    r = Resume()

    p = r.para(align=WD_ALIGN_PARAGRAPH.CENTER)
    r.run(p, data["name"], size=18, bold=True, caps=True)
    lines = data["contact"]
    for i, line in enumerate(lines):
        p = r.para(after=2 if i == len(lines) - 1 else 0, align=WD_ALIGN_PARAGRAPH.CENTER)
        r.run(p, SEP.join(line), size=9)

    r.heading("Summary")
    r.run(r.para(), " ".join(data["summary"].split()))

    r.heading("Work Experience")
    for i, job in enumerate(data["jobs"]):
        roles = job["roles"]
        p = r.para(before=0 if i == 0 else 5, tab=True)
        p.paragraph_format.keep_with_next = True
        r.run(p, job["company"], size=BODY_PT + 1, bold=True)
        r.run(p, f", {job['location']}")
        r.run(p, f"\t{job['dates']}")
        # One line per role, so an ATS can pair each title with its dates.
        for j, role in enumerate(roles):
            p = r.para(after=1 if j == len(roles) - 1 else 0, tab=True)
            p.paragraph_format.keep_with_next = True
            r.run(p, role["title"], italic=True)
            if "dates" in role:
                r.run(p, f"\t{role['dates']}")
        for text in pick(job["bullets"], variant):
            r.bullet(text)

    r.heading("Skills")
    for skill in data["skills"]:
        p = r.para()
        r.run(p, f"{skill['label']}: ", bold=True)
        r.run(p, skill["items"])

    r.heading("Certifications")
    r.run(r.para(), SEP.join(pick(data["certifications"]["items"], variant)))

    r.heading("Education")
    for school in data["education"]:
        p = r.para(tab=True)
        r.run(p, school["school"], bold=True)
        r.run(p, f", {school['degree']}\t{school['years']}")

    r.save(path, f"{data['name']} Resume")


def run(*cmd):
    try:
        subprocess.run(cmd, check=True, capture_output=True, text=True)
    except subprocess.CalledProcessError as e:
        sys.exit(f"{cmd[0]} failed:\n{e.stderr or e.stdout}")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument(
        "--variant",
        help="also include items marked only = [VARIANT], writing DavidSchneiderResume-VARIANT.*",
    )
    args = ap.parse_args()

    text = SOURCE.read_text()
    data = tomllib.loads(text)
    out = OUT.with_name(f"{OUT.name}-{args.variant}") if args.variant else OUT
    docx, pdf, svg = (out.with_suffix(ext) for ext in (".docx", ".pdf", ".svg"))

    build_docx(data, docx, args.variant)

    office = shutil.which("soffice") or shutil.which("libreoffice")
    if not office:
        sys.exit("LibreOffice (soffice or libreoffice) is needed to make the PDF")
    # A profile of its own, so a LibreOffice window that is already open
    # doesn't swallow the conversion. Not a hidden directory: the snap build
    # of LibreOffice can't read those.
    profile = ROOT / "build" / "libreoffice-profile"
    run(office, f"-env:UserInstallation={profile.as_uri()}", "--headless",
        "--convert-to", "pdf", "--outdir", str(ROOT), str(docx))
    run("pdftocairo", "-svg", "-f", "1", "-l", "1", str(pdf), str(svg))

    info = subprocess.run(["pdfinfo", str(pdf)], capture_output=True, text=True).stdout
    pages = int(re.search(r"^Pages:\s+(\d+)", info, re.M).group(1))
    print(f"wrote {docx.name}, {pdf.name}, {svg.name}")
    if pages > 1:
        print(f"warning: the PDF runs to {pages} pages; the SVG shows only the first", file=sys.stderr)
    if missing := text.count("<MISSING>"):
        print(f"note: {missing} <MISSING> placeholders still in {SOURCE.name}", file=sys.stderr)


if __name__ == "__main__":
    main()
