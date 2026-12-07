#!/usr/bin/env python3
"""Rebuild Feature_Backlog_RICE.xlsx from the CSV companion.

Uses only the Python standard library (no openpyxl / pip required), which makes it
usable in locked-down portfolio environments. The workbook contains:
  Sheet 1 "Feature Backlog"  - the 12 RICE-scored items from PRD section 11
  Sheet 2 "Scoring Guide"    - RICE formula, scales and decision notes

Run:  python scripts/generate_rice_xlsx.py
"""
from __future__ import annotations

import csv
import datetime as _dt
import os
import zipfile
from xml.sax.saxutils import escape

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.dirname(HERE)
CSV_PATH = os.path.join(WORK, "Feature_Backlog_RICE.csv")
XLSX_PATH = os.path.join(WORK, "Feature_Backlog_RICE.xlsx")

NS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
REL_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PKG_REL_NS = "http://schemas.openxmlformats.org/package/2006/relationships"


def _col(n: int) -> str:
    """1 -> A, 27 -> AA."""
    s = ""
    while n:
        n, rem = divmod(n - 1, 26)
        s = chr(65 + rem) + s
    return s


def _cell_text(ref: str, value: object, style: int) -> str:
    text = escape(str(value))
    return (
        f'<c r="{ref}" s="{style}" t="inlineStr">'
        f'<is><t xml:space="preserve">{text}</t></is></c>'
    )


def _cell_num(ref: str, value: object, style: int) -> str:
    return f'<c r="{ref}" s="{style}"><v>{value}</v></c>'


def _sheet_xml(rows: list[list[tuple[object, str]]], widths: list[int],
               freeze: bool = True, autofilter: str | None = None) -> str:
    """rows: list of rows; each cell is (value, kind) with kind in {'t','n','h','n2','c'}."""
    style_for = {"t": 2, "n": 4, "h": 1, "n2": 3, "c": 4}
    out = [
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
        f'<worksheet xmlns="{NS}">',
    ]
    if freeze:
        out.append(
            '<sheetViews><sheetView workbookViewId="0">'
            '<pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/>'
            '</sheetView></sheetViews>'
        )
    out.append('<sheetFormatPr defaultRowHeight="15"/>')
    out.append("<cols>")
    for i, width in enumerate(widths, start=1):
        out.append(f'<col min="{i}" max="{i}" width="{width}" customWidth="1"/>')
    out.append("</cols><sheetData>")
    for r_idx, row in enumerate(rows, start=1):
        height = ' ht="30" customHeight="1"' if r_idx == 1 else ""
        out.append(f'<row r="{r_idx}"{height}>')
        for c_idx, (value, kind) in enumerate(row, start=1):
            ref = f"{_col(c_idx)}{r_idx}"
            if kind in ("n", "n2"):
                out.append(_cell_num(ref, value, style_for[kind]))
            else:
                out.append(_cell_text(ref, value, style_for[kind]))
        out.append("</row>")
    out.append("</sheetData>")
    if autofilter:
        out.append(f'<autoFilter ref="{autofilter}"/>')
    out.append("</worksheet>")
    return "".join(out)


def _styles_xml() -> str:
    return f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<styleSheet xmlns="{NS}">
  <fonts count="3">
    <font><sz val="11"/><color theme="1"/><name val="Calibri"/><family val="2"/></font>
    <font><b/><sz val="11"/><color rgb="FFFFFFFF"/><name val="Calibri"/><family val="2"/></font>
    <font><b/><sz val="11"/><color theme="1"/><name val="Calibri"/><family val="2"/></font>
  </fonts>
  <fills count="4">
    <fill><patternFill patternType="none"/></fill>
    <fill><patternFill patternType="gray125"/></fill>
    <fill><patternFill patternType="solid"><fgColor rgb="FF1F3864"/><bgColor indexed="64"/></patternFill></fill>
    <fill><patternFill patternType="solid"><fgColor rgb="FFDCE6F1"/><bgColor indexed="64"/></patternFill></fill>
  </fills>
  <borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders>
  <cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>
  <cellXfs count="5">
    <xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>
    <xf numFmtId="0" fontId="1" fillId="2" borderId="0" xfId="0" applyFont="1" applyFill="1" applyAlignment="1"><alignment horizontal="center" vertical="center" wrapText="1"/></xf>
    <xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0" applyAlignment="1"><alignment vertical="top" wrapText="1"/></xf>
    <xf numFmtId="2" fontId="2" fillId="0" borderId="0" xfId="0" applyNumberFormat="1" applyFont="1" applyAlignment="1"><alignment horizontal="center" vertical="top"/></xf>
    <xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0" applyAlignment="1"><alignment horizontal="center" vertical="top"/></xf>
  </cellXfs>
  <cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles>
  <dxfs count="0"/><tableStyles count="0" defaultTableStyle="TableStyleMedium2"/>
</styleSheet>'''


def _load_csv() -> list[dict[str, str]]:
    with open(CSV_PATH, "r", encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def build_backlog_sheet(records: list[dict[str, str]]) -> str:
    headers = ["Rank", "Feature", "Reach", "Impact", "Confidence",
               "Effort (person-weeks)", "RICE Score", "Priority", "Notes", "Formula Check"]
    rows = [[(h, "h") for h in headers]]
    for rec in records:
        expected = (float(rec["Reach"]) * float(rec["Impact"]) *
                    float(rec["Confidence"])) / float(rec["Effort (person-weeks)"])
        stated = float(rec["RICE Score"])
        check = ("OK" if abs(expected - stated) <= 0.011
                 else f"PRD value retained; formula = {expected:.2f} — PM correction needed")
        rows.append([
            (int(rec["Rank"]), "n"),
            (rec["Feature"], "t"),
            (int(rec["Reach"]), "n"),
            (int(rec["Impact"]), "n"),
            (float(rec["Confidence"]), "n2"),
            (float(rec["Effort (person-weeks)"]), "n2"),
            (stated, "n2"),
            (rec["Priority"], "t"),
            (rec["Notes"], "t"),
            (check, "t"),
        ])
    return _sheet_xml(
        rows,
        widths=[7, 32, 8, 8, 11, 12, 11, 16, 70, 34],
        autofilter=f"A1:J{len(rows)}",
    )


def build_guide_sheet() -> str:
    rows: list[list[tuple[object, str]]] = [
        [("P-01 · Feature Backlog — RICE Scoring Guide", "h"),
         ("", "h"), ("", "h")],
        [("Formula", "t"), ("RICE = (Reach × Impact × Confidence) / Effort", "t"), ("", "t")],
        [("Reach", "t"), ("Agents affected per month; 10 = 100 % of the pilot population.", "t"), ("", "t")],
        [("Impact", "t"), ("1 minimal · 2 low · 3 medium · 4 high · 5 massive", "t"), ("", "t")],
        [("Confidence", "t"), ("0.5 low · 0.7 medium · 0.9 high · 1.0 certain (evidence strength)", "t"), ("", "t")],
        [("Effort", "t"), ("Estimated person-weeks; 1 = one week of one engineer.", "t"), ("", "t")],
        [("Priority", "t"), ("P0 MVP · P1 MVP/stretch · P2 stretch · P3 deferred", "t"), ("", "t")],
        [("", "t"), ("", "t"), ("", "t")],
        [("Decision note", "h"), ("Rationale", "h"), ("", "h")],
        [("Approval gate is #1", "t"),
         ("Lowest effort (1 wk) and 100 % confidence — a pure gating mechanism, not an ML bet. "
          "Without it the product cannot ship safely.", "t"), ("", "t")],
        [("Auto-close is last", "t"),
         ("Impact 5 but confidence 0.3. A wrong auto-closed policy answer carries regulatory and "
          "reputational risk; re-evaluate after 90 days of calibration data.", "t"), ("", "t")],
        [("DATA CHECK — PII redaction", "t"),
         ("PRD §11 states RICE 20.0, but (10 × 3 × 0.9) / 1.5 = 18.0. The PRD-stated value is "
          "retained as source of truth and flagged in the Formula Check column. Resolve before "
          "publishing v1.1 — either correct the score to 18.0 or document the effort as 1.35 weeks.", "t"),
         ("", "t")],
        [("Multilingual excluded", "t"),
         ("Separate workstream: different evaluation, embeddings and Legal review. Not a backlog item.", "t"), ("", "t")],
        [("", "t"), ("", "t"), ("", "t")],
        [("Source", "t"), ("PRD-P01-v1.0 §11 — Feature Backlog & RICE Prioritisation", "t"), ("", "t")],
        [("Generated", "t"),
         (_dt.date.today().isoformat(), "t"), ("", "t")],
    ]
    return _sheet_xml(rows, widths=[24, 86, 4], freeze=False)


def main() -> None:
    records = _load_csv()
    warnings = []
    for rec in records:
        expected = (float(rec["Reach"]) * float(rec["Impact"]) *
                    float(rec["Confidence"])) / float(rec["Effort (person-weeks)"])
        actual = float(rec["RICE Score"])
        if abs(expected - actual) > 0.011:
            warnings.append(f"{rec['Feature']}: PRD states {actual}, formula gives {expected:.2f}")

    sheet1 = build_backlog_sheet(records)
    sheet2 = build_guide_sheet()
    content_types = f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>
  <Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>
  <Override PartName="/xl/worksheets/sheet2.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>
  <Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>
  <Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>
  <Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/>
</Types>'''
    root_rels = f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="{PKG_REL_NS}">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>
  <Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>
  <Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/extended-properties" Target="docProps/app.xml"/>
</Relationships>'''
    workbook = f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<workbook xmlns="{NS}" xmlns:r="{REL_NS}">
  <sheets>
    <sheet name="Feature Backlog" sheetId="1" r:id="rId1"/>
    <sheet name="Scoring Guide" sheetId="2" r:id="rId2"/>
  </sheets>
</workbook>'''
    workbook_rels = f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="{PKG_REL_NS}">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>
  <Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet2.xml"/>
  <Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>
</Relationships>'''
    stamp = _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    core = f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties"
 xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/"
 xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
  <dc:title>P-01 Feature Backlog — RICE Prioritisation</dc:title>
  <dc:subject>Enterprise Customer Support AI Copilot</dc:subject>
  <dc:creator>AI Product Manager</dc:creator>
  <dcterms:created xsi:type="dcterms:W3CDTF">{stamp}</dcterms:created>
  <dcterms:modified xsi:type="dcterms:W3CDTF">{stamp}</dcterms:modified>
</cp:coreProperties>'''
    app = f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties">
  <Application>P-01 stdlib workbook generator</Application>
</Properties>'''

    with zipfile.ZipFile(XLSX_PATH, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", content_types)
        z.writestr("_rels/.rels", root_rels)
        z.writestr("xl/workbook.xml", workbook)
        z.writestr("xl/_rels/workbook.xml.rels", workbook_rels)
        z.writestr("xl/styles.xml", _styles_xml())
        z.writestr("xl/worksheets/sheet1.xml", sheet1)
        z.writestr("xl/worksheets/sheet2.xml", sheet2)
        z.writestr("docProps/core.xml", core)
        z.writestr("docProps/app.xml", app)

    print(f"Wrote {XLSX_PATH} ({len(records)} RICE items, 2 sheets)")
    for warning in warnings:
        print(f"  DATA CHECK: {warning}")


if __name__ == "__main__":
    main()
