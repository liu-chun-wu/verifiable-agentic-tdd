#!/usr/bin/env python3
"""Build the Word version of a Markdown report (for example doc/final-report.md).

The Markdown file stays the only source. The script:
  1. renders every Mermaid block to PNG with the same Mermaid version and
     configuration as operator/build-docs.py (headless Chrome; needs network
     for mermaid.js), and replaces the block with the image;
  2. turns the first heading into the title and the bold line under it into
     the subtitle, and puts a page break after the cover table;
  3. sets table column widths from the length of each column's text;
  4. converts with pandoc and applies the Word defaults of the student's
     document guidelines: A4, 12 pt, 1.5 line spacing, Times New Roman for
     English and DFKai-SB for Chinese text (code stays in Consolas).

Usage (from the repository root):
    operator/build-report-docx.py doc/final-report.md doc/Group_5_FinalReport.docx [--line-spacing 1.5]

Requires pandoc 3.x and Google Chrome or Chromium on PATH.
"""

import argparse
import importlib.util
import os
import re
import subprocess
import sys
import tempfile
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT_EN = "Times New Roman"
FONT_ZH = "DFKai-SB"
FONT_CODE = "Consolas"
TEXT_WIDTH_CM = 15.9   # A4 with 2.54 cm margins
MAX_FIG_HEIGHT_CM = 17.0


def load_build_docs():
    spec = importlib.util.spec_from_file_location("build_docs", os.path.join(ROOT, "operator", "build-docs.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def svg_to_png(bd, svg, png, tmp):
    m = re.search(r'viewBox="([-\d.]+) ([-\d.]+) ([\d.]+) ([\d.]+)"', svg)
    width, height = float(m.group(3)), float(m.group(4))
    w, h = int(width) + 2, int(height) + 2
    svg = re.sub(r'<svg ', '<svg style="width:%dpx;height:%dpx;max-width:none" ' % (width, height), svg, count=1)
    svg = re.sub(r'(<svg [^>]*?)\swidth="100%"', r"\1", svg, count=1)
    page = os.path.join(tmp, os.path.basename(png) + ".html")
    with open(page, "w", encoding="utf-8") as handle:
        handle.write('<!doctype html><html><head><meta charset="utf-8"></head>'
                     '<body style="margin:0;background:#fff">%s</body></html>' % svg)
    subprocess.run([bd.find_chrome(), "--headless=new", "--disable-gpu", "--hide-scrollbars", "--password-store=basic",
                    "--user-data-dir=" + os.path.join(tmp, "profile"), "--force-device-scale-factor=3",
                    "--window-size=%d,%d" % (w, h), "--screenshot=" + png, "file://" + page],
                   check=True, capture_output=True, timeout=120)
    return width, height


def figure_width_cm(width, height):
    return round(min(TEXT_WIDTH_CM, MAX_FIG_HEIGHT_CM * width / height), 2)


def replace_diagrams(bd, text, tmp):
    blocks = bd.MERMAID_BLOCK.findall(text)
    if not blocks:
        return text
    jobs = {"d%02d" % i: bd.normalize(b) for i, b in enumerate(blocks)}
    svgs = bd.render_svgs(jobs)
    counter = iter(sorted(jobs))

    def repl(_match):
        key = next(counter)
        png = os.path.join(tmp, key + ".png")
        width, height = svg_to_png(bd, svgs[key], png, tmp)
        return "![](%s){width=%scm}\n" % (png, figure_width_cm(width, height))

    return bd.MERMAID_BLOCK.sub(repl, text)


def cell_text(cell):
    return re.sub(r"[`*]", "", cell).strip()


LINE_CHARS = 80  # characters of 12 pt Times New Roman that fit across the text width, cell margins included


def column_dashes(cols):
    """Give each column room for its longest word, then share the rest by how much text it holds."""
    need = [max(4, max((len(w) for c in col for w in c.split()), default=0) + 3) for col in cols]
    mean = [sum(len(c) for c in col) / len(col) for col in cols]
    if sum(mean) <= LINE_CHARS:
        return [max(n, round(m) + 3) for n, m in zip(need, mean)]
    spare = max(0, LINE_CHARS - sum(need))
    extra = [max(0.0, m - n) for n, m in zip(need, mean)]
    total = sum(extra) or 1.0
    return [n + round(spare * e / total) for n, e in zip(need, extra)]


def set_column_widths(text):
    """Rewrite each pipe-table separator so its dash counts follow the column text length."""
    lines = text.split("\n")
    out, i = [], 0
    while i < len(lines):
        line = lines[i]
        if (i + 1 < len(lines) and line.startswith("|") and re.match(r"^\|(\s*:?-{3,}:?\s*\|)+\s*$", lines[i + 1])):
            j = i + 2
            while j < len(lines) and lines[j].startswith("|"):
                j += 1
            rows = [lines[i]] + lines[i + 2:j]
            split = [[c for c in re.split(r"(?<!\\)\|", r.strip())[1:-1]] for r in rows]
            ncol = len(split[0])
            cols = [[cell_text(r[k]) if k < len(r) else "" for r in split] for k in range(ncol)]
            dashes = column_dashes(cols)
            out.append(line)
            out.append("|" + "|".join(" " + "-" * d + " " for d in dashes) + "|")
            out.extend(lines[i + 2:j])
            i = j
            continue
        out.append(line)
        i += 1
    return "\n".join(out)


def prepare(text):
    lines = text.split("\n")
    title = re.match(r"^#\s+(.+)$", lines[0]).group(1)
    body = "\n".join(lines[1:]).lstrip("\n")
    subtitle = ""
    m = re.match(r"^\*\*(.+?)\*\*\s*\n", body)
    if m:
        subtitle, body = m.group(1), body[m.end():].lstrip("\n")
    first_heading = re.search(r"^## ", body, re.M)
    page_break = '\n```{=openxml}\n<w:p><w:r><w:br w:type="page"/></w:r></w:p>\n```\n\n'
    body = body[:first_heading.start()] + page_break + body[first_heading.start():]
    return title, subtitle, body


def fonts(xml, size_half_points):
    def font_repl(match):
        tag = match.group(0)
        code = "Consolas" in tag or "Courier" in tag
        if code:
            return '<w:rFonts w:ascii="%s" w:hAnsi="%s" w:eastAsia="%s" w:cs="%s" />' % (FONT_CODE, FONT_CODE, FONT_ZH, FONT_CODE)
        return '<w:rFonts w:ascii="%s" w:hAnsi="%s" w:eastAsia="%s" w:cs="%s" />' % (FONT_EN, FONT_EN, FONT_ZH, FONT_EN)

    xml = re.sub(r"<w:rFonts\b[^>]*/>", font_repl, xml, flags=re.S)
    xml = re.sub(r'<w:color w:val="[0-9A-Fa-f]{6}"[^>]*/>', '<w:color w:val="000000" />', xml)
    # Body size everywhere except headings, title, and subtitle, which keep their larger sizes.
    def style_repl(match):
        style = match.group(0)
        if re.search(r'w:styleId="(Heading\d|Title|Subtitle)"', style):
            return style
        style = re.sub(r'<w:sz w:val="\d+" />', '<w:sz w:val="%d" />' % size_half_points, style)
        return re.sub(r'<w:szCs w:val="\d+" />', '<w:szCs w:val="%d" />' % size_half_points, style)

    return re.sub(r"<w:style\b.*?</w:style>", style_repl, xml, flags=re.S)


def adjust_styles(xml, line):
    xml = fonts(xml, 24)
    xml = re.sub(r"<w:pPrDefault>.*?</w:pPrDefault>",
                 '<w:pPrDefault><w:pPr><w:spacing w:after="120" w:line="%d" w:lineRule="auto" /></w:pPr></w:pPrDefault>' % line,
                 xml, flags=re.S)
    # Body Text: keep 1.5 spacing, smaller gaps between paragraphs.
    xml = re.sub(r'(w:styleId="BodyText".*?)<w:spacing w:before="180" w:after="180" />',
                 r'\1<w:spacing w:before="60" w:after="120" />', xml, flags=re.S)
    # Table style: borders on every cell.
    borders = ('<w:tblBorders><w:top w:val="single" w:sz="4" w:space="0" w:color="808080" />'
               '<w:left w:val="single" w:sz="4" w:space="0" w:color="808080" />'
               '<w:bottom w:val="single" w:sz="4" w:space="0" w:color="808080" />'
               '<w:right w:val="single" w:sz="4" w:space="0" w:color="808080" />'
               '<w:insideH w:val="single" w:sz="4" w:space="0" w:color="808080" />'
               '<w:insideV w:val="single" w:sz="4" w:space="0" w:color="808080" /></w:tblBorders>')
    xml = re.sub(r'(w:styleId="Table".*?<w:tblPr>)', r"\1" + borders, xml, count=1, flags=re.S)
    xml = re.sub(r'(w:styleId="Table".*?<w:tblStylePr w:type="firstRow">\s*)',
                 r'\1<w:rPr><w:b /></w:rPr>', xml, count=1, flags=re.S)
    return xml


def adjust_document(xml):
    """A4 page with 2.54 cm margins (pandoc's section properties carry no page size)."""
    page = ('<w:pgSz w:w="11906" w:h="16838" />'
            '<w:pgMar w:top="1440" w:right="1440" w:bottom="1440" w:left="1440" w:header="720" w:footer="720" w:gutter="0" />')
    xml = re.sub(r"<w:pgSz\b[^>]*/>|<w:pgMar\b[^>]*/>", "", xml)
    return re.sub(r"</w:sectPr>", page + "</w:sectPr>", xml)


def rewrite_docx(path, edits):
    tmp_path = path + ".tmp"
    with zipfile.ZipFile(path) as src, zipfile.ZipFile(tmp_path, "w", zipfile.ZIP_DEFLATED) as dst:
        for item in src.infolist():
            if item.filename.endswith("/"):
                continue
            data = src.read(item.filename)
            if item.filename in edits:
                data = edits[item.filename](data.decode("utf-8")).encode("utf-8")
            dst.writestr(item, data)
    os.replace(tmp_path, path)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("source")
    parser.add_argument("output")
    parser.add_argument("--line-spacing", type=float, default=1.5, help="line spacing in lines (default 1.5)")
    args = parser.parse_args()
    line = int(round(240 * args.line_spacing))
    args.output = os.path.abspath(args.output)
    bd = load_build_docs()
    with open(args.source, encoding="utf-8") as handle:
        text = handle.read()
    with tempfile.TemporaryDirectory(prefix="report-docx-") as tmp:
        title, subtitle, body = prepare(text)
        body = set_column_widths(replace_diagrams(bd, body, tmp))
        md = os.path.join(tmp, "report.md")
        with open(md, "w", encoding="utf-8") as handle:
            handle.write(body)
        ref = os.path.join(tmp, "reference.docx")
        subprocess.run(["pandoc", "-o", ref, "--print-default-data-file", "reference.docx"], check=True)
        rewrite_docx(ref, {"word/styles.xml": lambda x: adjust_styles(x, line)})
        cmd = ["pandoc", md, "-f", "markdown-smart",
               "-t", "docx", "--reference-doc", ref, "--shift-heading-level-by=-1",
               "--syntax-highlighting=none", "-M", "title=" + title, "-o", args.output]
        if subtitle:
            cmd[-2:-2] = ["-M", "subtitle=" + subtitle]
        subprocess.run(cmd, check=True, cwd=tmp)
        rewrite_docx(args.output, {"word/styles.xml": lambda x: adjust_styles(x, line),
                                   "word/document.xml": adjust_document})
    print("wrote", args.output)


if __name__ == "__main__":
    sys.exit(main())
