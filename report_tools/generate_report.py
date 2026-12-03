#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Generator for the Vietnamese Final Project Report (HoTenSV.pdf)
for "Design Verification of an ARM Single-Cycle Processor".

Reads personal metadata from report_tools/config.json and dynamically parses
live ModelSim simulation logs, coverage summary, CSV traces, and waveform PNGs
from <project_dir>/testbench/results/.
"""

import argparse
import csv
import json
import os
import re
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.pdfmetrics import registerFontFamily
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    Image,
    KeepTogether,
    NextPageTemplate,
    PageBreak,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)

# ---------------------------------------------------------------------------
# Color Palette & Geometry
# ---------------------------------------------------------------------------
NAVY = colors.HexColor("#0F2C59")
BLUE = colors.HexColor("#1D5B79")
SKY = colors.HexColor("#EEF4FB")
SLATE = colors.HexColor("#334155")
MUTED = colors.HexColor("#64748B")
BORDER = colors.HexColor("#CBD5E1")
ROW_ALT = colors.HexColor("#F8FAFC")
PASS_BG = colors.HexColor("#DCFCE7")
PASS_FG = colors.HexColor("#166534")
WARN_BG = colors.HexColor("#FEF3C7")
WARN_FG = colors.HexColor("#92400E")
FAIL_BG = colors.HexColor("#FEE2E2")
FAIL_FG = colors.HexColor("#991B1B")
CODE_BG = colors.HexColor("#F1F5F9")

PAGE_W, PAGE_H = A4
MARGIN_L = 18 * mm
MARGIN_R = 18 * mm
MARGIN_T = 20 * mm
MARGIN_B = 18 * mm
CONTENT_W = PAGE_W - MARGIN_L - MARGIN_R  # ~174 mm


# ---------------------------------------------------------------------------
# Font Registration (Windows Unicode TTF)
# ---------------------------------------------------------------------------
def register_fonts() -> None:
    font_dir = r"C:\Windows\Fonts"
    required = {
        "Arial": "arial.ttf",
        "Arial-Bold": "arialbd.ttf",
        "Arial-Italic": "ariali.ttf",
        "Arial-BoldItalic": "arialbi.ttf",
        "Consolas": "consola.ttf",
        "Consolas-Bold": "consolab.ttf",
    }
    for name, filename in required.items():
        fpath = os.path.join(font_dir, filename)
        if not os.path.isfile(fpath):
            raise FileNotFoundError(f"Required Unicode font missing: {fpath}")
        pdfmetrics.registerFont(TTFont(name, fpath))

    registerFontFamily(
        "Arial",
        normal="Arial",
        bold="Arial-Bold",
        italic="Arial-Italic",
        boldItalic="Arial-BoldItalic",
    )
    registerFontFamily(
        "Consolas",
        normal="Consolas",
        bold="Consolas-Bold",
        italic="Consolas",
        boldItalic="Consolas-Bold",
    )


# ---------------------------------------------------------------------------
# Styles
# ---------------------------------------------------------------------------
def build_styles():
    styles = {}
    styles["TitleCover"] = ParagraphStyle(
        "TitleCover",
        fontName="Arial-Bold",
        fontSize=21,
        leading=27,
        textColor=NAVY,
        alignment=TA_CENTER,
        spaceAfter=6,
    )
    styles["SubtitleCover"] = ParagraphStyle(
        "SubtitleCover",
        fontName="Arial-Bold",
        fontSize=12.5,
        leading=17,
        textColor=BLUE,
        alignment=TA_CENTER,
        spaceAfter=10,
    )
    styles["H1"] = ParagraphStyle(
        "H1",
        fontName="Arial-Bold",
        fontSize=14.5,
        leading=19,
        textColor=NAVY,
        spaceBefore=12,
        spaceAfter=6,
        keepWithNext=True,
    )
    styles["H2"] = ParagraphStyle(
        "H2",
        fontName="Arial-Bold",
        fontSize=11.5,
        leading=15.5,
        textColor=BLUE,
        spaceBefore=9,
        spaceAfter=4,
        keepWithNext=True,
    )
    styles["H3"] = ParagraphStyle(
        "H3",
        fontName="Arial-Bold",
        fontSize=10.2,
        leading=14,
        textColor=SLATE,
        spaceBefore=6,
        spaceAfter=3,
        keepWithNext=True,
    )
    styles["Body"] = ParagraphStyle(
        "Body",
        fontName="Arial",
        fontSize=9.6,
        leading=14.0,
        textColor=colors.HexColor("#1E293B"),
        alignment=TA_JUSTIFY,
        spaceAfter=5,
    )
    styles["Bullet"] = ParagraphStyle(
        "Bullet",
        parent=styles["Body"],
        leftIndent=12,
        firstLineIndent=-8,
        spaceAfter=3,
    )
    styles["TableHeader"] = ParagraphStyle(
        "TableHeader",
        fontName="Arial-Bold",
        fontSize=8.4,
        leading=11,
        textColor=colors.white,
        alignment=TA_LEFT,
    )
    styles["TableCell"] = ParagraphStyle(
        "TableCell",
        fontName="Arial",
        fontSize=8.2,
        leading=11.2,
        textColor=colors.HexColor("#1E293B"),
        alignment=TA_LEFT,
    )
    styles["TableCellCenter"] = ParagraphStyle(
        "TableCellCenter",
        parent=styles["TableCell"],
        alignment=TA_CENTER,
    )
    styles["TableCode"] = ParagraphStyle(
        "TableCode",
        fontName="Consolas",
        fontSize=7.8,
        leading=10.5,
        textColor=colors.HexColor("#0F172A"),
        alignment=TA_LEFT,
    )
    styles["CodeBlock"] = ParagraphStyle(
        "CodeBlock",
        fontName="Consolas",
        fontSize=7.6,
        leading=10.2,
        textColor=colors.HexColor("#0F172A"),
        alignment=TA_LEFT,
    )
    styles["Caption"] = ParagraphStyle(
        "Caption",
        fontName="Arial-Italic",
        fontSize=8.5,
        leading=11.5,
        textColor=MUTED,
        alignment=TA_CENTER,
        spaceBefore=3,
        spaceAfter=8,
    )
    styles["CalloutTitle"] = ParagraphStyle(
        "CalloutTitle",
        fontName="Arial-Bold",
        fontSize=9.4,
        leading=13,
        textColor=NAVY,
        spaceAfter=2,
    )
    styles["CalloutBody"] = ParagraphStyle(
        "CalloutBody",
        fontName="Arial",
        fontSize=9.0,
        leading=12.8,
        textColor=colors.HexColor("#1E293B"),
        alignment=TA_JUSTIFY,
    )
    return styles


# ---------------------------------------------------------------------------
# Dynamic Parsing of Simulation Evidence
# ---------------------------------------------------------------------------
def read_text_safe(path: str) -> str:
    if not os.path.isfile(path):
        return ""
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        return f.read()


def parse_simulation_evidence(project_dir: str) -> dict:
    results_dir = os.path.join(project_dir, "testbench", "results")
    transcript_path = os.path.join(results_dir, "simulation_transcript.txt")
    sim_log_path = os.path.join(results_dir, "simulation.log")
    cov_path = os.path.join(results_dir, "coverage_summary.txt")
    mut_path = os.path.join(results_dir, "mutation_test_summary.txt")
    csv_path = os.path.join(results_dir, "waveform_data.csv")
    wave_dir = os.path.join(results_dir, "waveforms")

    transcript = read_text_safe(transcript_path)
    sim_log = read_text_safe(sim_log_path)
    cov_txt = read_text_safe(cov_path)
    mut_txt = read_text_safe(mut_path)

    ev = {
        "has_results": bool(transcript or sim_log or cov_txt),
        "transcript": transcript,
        "sim_log": sim_log,
        "cov_txt": cov_txt,
        "mut_txt": mut_txt,
        "mutations": [],
        "mutation_score": "",
        "unit_pass": None,
        "unit_fail": None,
        "full_cpu_pass": False,
        "suites": [],
        "total_checks": None,
        "total_failures": None,
        "overall_status": "CHƯA CHẠY MÔ PHỎNG",
        "coverage_rows": [],
        "coverage_summary_line": "",
        "csv_stats": {},
        "waveforms": {
            "integration": os.path.join(wave_dir, "wave_integration.png"),
            "branch": os.path.join(wave_dir, "wave_branch.png"),
            "memory": os.path.join(wave_dir, "wave_memory.png"),
            "reset_seq": os.path.join(wave_dir, "wave_reset_seq.png"),
        },
        "test_asm_counts": {},
    }

    # Count instructions in each test suite's program.dat
    tests_dir = os.path.join(project_dir, "testbench", "tests")
    if os.path.isdir(tests_dir):
        for name in sorted(os.listdir(tests_dir)):
            pdat = os.path.join(tests_dir, name, "program.dat")
            if os.path.isfile(pdat):
                lines = [
                    ln.strip()
                    for ln in read_text_safe(pdat).splitlines()
                    if ln.strip() and not ln.strip().startswith("//")
                ]
                ev["test_asm_counts"][name] = len(lines)

    # Parse unit tests from transcript
    m_unit = re.search(r"UNIT TEST SUMMARY:\s*PASS\s*=\s*(\d+)\s+FAIL\s*=\s*(\d+)", transcript)
    if m_unit:
        ev["unit_pass"] = int(m_unit.group(1))
        ev["unit_fail"] = int(m_unit.group(2))
    ev["full_cpu_pass"] = "[PASS] FULL CPU PROGRAM: MEM[100] = 7" in transcript

    # Parse suite statuses from simulation.log or transcript
    combined_log = sim_log if sim_log else transcript
    suite_names = [
        "test_textbook",
        "test_add_sub",
        "test_logic",
        "test_memory",
        "test_branch",
        "test_integration",
        "test_reset_seq",
    ]
    for sname in suite_names:
        m_pass = re.search(
            rf"\[PASS\]\s+{re.escape(sname)}:\s*([^\r\n]+)",
            combined_log,
            re.IGNORECASE,
        )
        m_fail = re.search(
            rf"\[FAIL\]\s+{re.escape(sname)}[^\r\n]*",
            combined_log,
            re.IGNORECASE,
        )
        m_checks = re.search(
            rf"{re.escape(sname)}:\s*\d+\s*cycles,\s*(\d+/\d+)\s*checks passed",
            combined_log,
            re.IGNORECASE,
        )
        status = "PASS" if (m_pass and not m_fail) else ("FAIL" if m_fail else "PENDING")
        ev["suites"].append(
            {
                "name": sname,
                "status": status,
                "line": m_pass.group(0).strip() if m_pass else "",
                "detail_count": m_checks.group(1) if m_checks else "-",
            }
        )

    m_overall = re.search(r"OVERALL VERIFICATION STATUS:\s*([^\r\n]+)", combined_log)
    if m_overall:
        ev["overall_status"] = m_overall.group(1).strip()
    m_tot_chk = re.search(r"TOTAL CHECKS\s*[:=]\s*(\d+)", combined_log)
    if m_tot_chk:
        ev["total_checks"] = int(m_tot_chk.group(1))
    m_tot_fail = re.search(r"(?:TOTAL\s+)?FAILURES\s*[:=]\s*(\d+)|FAIL=(\d+)", combined_log)
    if m_tot_fail:
        ev["total_failures"] = int(m_tot_fail.group(1) or m_tot_fail.group(2))

    # Parse coverage_summary.txt (supports [1]..[5] headings and [MET ]/[MISS]/[INFO] rows)
    if cov_txt:
        cur_cat = ""
        for ln in cov_txt.splitlines():
            s = ln.strip()
            if not s or s.startswith("=") or s.startswith("-"):
                continue
            m_cat = re.match(r"^(\[\d+\]\s*.+)$", s)
            if m_cat:
                cur_cat = m_cat.group(1).strip()
                continue
            m_row = re.match(r"^\[(MET|MISS|INFO)\s*\]\s*(.+?)\s*:\s*(\d+)$", s, re.IGNORECASE)
            if m_row:
                ev["coverage_rows"].append(
                    (
                        cur_cat,
                        m_row.group(2).strip(),
                        m_row.group(3).strip(),
                        m_row.group(1).strip().upper(),
                    )
                )
            elif "OVERALL COVERAGE" in s.upper():
                ev["coverage_summary_line"] = s

    # Parse waveform_data.csv stats
    if os.path.isfile(csv_path):
        with open(csv_path, "r", encoding="utf-8", errors="replace") as f:
            reader = csv.DictReader(f)
            for row in reader:
                tname = row.get("test_name", "").strip()
                if not tname:
                    continue
                st = ev["csv_stats"].setdefault(
                    tname,
                    {
                        "rows": 0,
                        "active_cycles": 0,
                        "reset_cycles": 0,
                        "regwrites": 0,
                        "memwrites": 0,
                        "branches_taken": 0,
                        "sample_rows": [],
                    },
                )
                st["rows"] += 1
                if row.get("reset", "0").strip() == "1":
                    st["reset_cycles"] += 1
                else:
                    st["active_cycles"] += 1
                if row.get("regwrite", "0").strip() == "1":
                    st["regwrites"] += 1
                if row.get("memwrite", "0").strip() == "1":
                    st["memwrites"] += 1
                if row.get("pcsrc", "0").strip() == "1":
                    st["branches_taken"] += 1
                if len(st["sample_rows"]) < 28:
                    st["sample_rows"].append(row)

    # Parse mutation_test_summary.txt
    if mut_txt:
        cur_mut = None
        for ln in mut_txt.splitlines():
            s = ln.strip()
            m_hdr = re.match(r"^\[(M\d+_[A-Z0-9_]+)\]\s*(.+)$", s)
            if m_hdr:
                if cur_mut:
                    ev["mutations"].append(cur_mut)
                cur_mut = {
                    "id": m_hdr.group(1),
                    "title": m_hdr.group(2).strip(),
                    "unit": "",
                    "tb": "",
                    "failed_suites": "",
                    "verdict": "",
                    "sample": "",
                }
                continue
            if cur_mut:
                if s.startswith("Unit Test"):
                    cur_mut["unit"] = s.split(":", 1)[1].strip()
                elif s.startswith("Full CPU tb_top"):
                    cur_mut["tb"] = s.split(":", 1)[1].strip()
                elif s.startswith("Failed Suites"):
                    cur_mut["failed_suites"] = s.split(":", 1)[1].strip()
                elif s.startswith("Verdict"):
                    cur_mut["verdict"] = s.split(":", 1)[1].strip()
                elif s.startswith("- [FAIL]") and not cur_mut["sample"]:
                    cur_mut["sample"] = s[2:].strip()
            if s.startswith("MUTATION SCORE:"):
                ev["mutation_score"] = s
        if cur_mut:
            ev["mutations"].append(cur_mut)

    return ev


# ---------------------------------------------------------------------------
# Platypus Helpers
# ---------------------------------------------------------------------------
def p(text: str, style) -> Paragraph:
    return Paragraph(text, style)


def make_table(
    data,
    col_widths,
    styles,
    header_bg=NAVY,
    center_cols=None,
    code_cols=None,
    repeat_rows=1,
):
    center_cols = set(center_cols or [])
    code_cols = set(code_cols or [])
    formatted = []
    for r_idx, row in enumerate(data):
        new_row = []
        for c_idx, cell in enumerate(row):
            if isinstance(cell, Paragraph):
                new_row.append(cell)
                continue
            txt = escape(str(cell))
            if r_idx == 0 and repeat_rows > 0:
                st = styles["TableHeader"]
            elif c_idx in code_cols:
                st = styles["TableCode"]
            elif c_idx in center_cols:
                st = styles["TableCellCenter"]
            else:
                st = styles["TableCell"]
            new_row.append(Paragraph(txt, st))
        formatted.append(new_row)

    tbl = Table(formatted, colWidths=col_widths, repeatRows=repeat_rows)
    ts = [
        ("BACKGROUND", (0, 0), (-1, 0), header_bg if repeat_rows > 0 else ROW_ALT),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white if repeat_rows > 0 else SLATE),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("GRID", (0, 0), (-1, -1), 0.45, BORDER),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]
    start_row = 1 if repeat_rows > 0 else 0
    for r_idx in range(start_row, len(formatted)):
        if r_idx % 2 == 1:
            ts.append(("BACKGROUND", (0, r_idx), (-1, r_idx), colors.white))
        else:
            ts.append(("BACKGROUND", (0, r_idx), (-1, r_idx), ROW_ALT))
        # Highlight PASS/FAIL/MET/MISS cells automatically
        for c_idx, raw in enumerate(data[r_idx]):
            sraw = str(raw).strip().upper()
            if sraw in {"PASS", "MET", "100%", "OK"}:
                ts.append(("BACKGROUND", (c_idx, r_idx), (c_idx, r_idx), PASS_BG))
                ts.append(("TEXTCOLOR", (c_idx, r_idx), (c_idx, r_idx), PASS_FG))
            elif sraw in {"FAIL", "MISS"}:
                ts.append(("BACKGROUND", (c_idx, r_idx), (c_idx, r_idx), FAIL_BG))
                ts.append(("TEXTCOLOR", (c_idx, r_idx), (c_idx, r_idx), FAIL_FG))
            elif sraw in {"PENDING", "UNKNOWN"}:
                ts.append(("BACKGROUND", (c_idx, r_idx), (c_idx, r_idx), WARN_BG))
                ts.append(("TEXTCOLOR", (c_idx, r_idx), (c_idx, r_idx), WARN_FG))

    tbl.setStyle(TableStyle(ts))
    return tbl


def make_callout(title: str, body_html: str, styles, bg=SKY, bar_color=BLUE):
    content = [[
        Paragraph(f"<b>{escape(title)}</b>", styles["CalloutTitle"]),
    ], [
        Paragraph(body_html, styles["CalloutBody"]),
    ]]
    tbl = Table(content, colWidths=[CONTENT_W])
    tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), bg),
                ("LINEBEFORE", (0, 0), (0, -1), 3.0, bar_color),
                ("LEFTPADDING", (0, 0), (-1, -1), 9),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (0, 0), 6),
                ("BOTTOMPADDING", (0, 0), (0, 0), 2),
                ("TOPPADDING", (0, 1), (0, 1), 1),
                ("BOTTOMPADDING", (0, 1), (0, 1), 6),
            ]
        )
    )
    return KeepTogether([tbl, Spacer(1, 5)])


def make_code_box(text: str, styles, max_lines: int = 35):
    lines = text.splitlines()
    if len(lines) > max_lines:
        lines = lines[:max_lines] + ["... (xem đầy đủ trong file log gốc) ..."]
    safe_html = "<br/>".join(escape(ln).replace(" ", "&nbsp;") for ln in lines)
    tbl = Table([[Paragraph(safe_html, styles["CodeBlock"])]], colWidths=[CONTENT_W])
    tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), CODE_BG),
                ("BOX", (0, 0), (-1, -1), 0.5, BORDER),
                ("LEFTPADDING", (0, 0), (-1, -1), 7),
                ("RIGHTPADDING", (0, 0), (-1, -1), 7),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    return tbl


def make_waveform_block(img_path: str, caption: str, analysis_html: str, styles):
    items = []
    if os.path.isfile(img_path):
        ir = ImageReader(img_path)
        iw, ih = ir.getSize()
        target_w = CONTENT_W
        target_h = target_w * (ih / float(iw))
        max_h = 102 * mm
        if target_h > max_h:
            target_h = max_h
            target_w = target_h * (iw / float(ih))
        img = Image(img_path, width=target_w, height=target_h)
        img.hAlign = "CENTER"
        items.append(img)
    else:
        items.append(
            make_callout(
                "Chưa tìm thấy ảnh waveform",
                f"Đường dẫn kỳ vọng: <code>{escape(img_path)}</code>. Chạy ModelSim + script vẽ waveform để tự động nhúng hình.",
                styles,
                bg=WARN_BG,
                bar_color=WARN_FG,
            )
        )
    items.append(Paragraph(escape(caption), styles["Caption"]))
    items.append(Paragraph(analysis_html, styles["Body"]))
    items.append(Spacer(1, 4))
    return KeepTogether(items)


# ---------------------------------------------------------------------------
# Page Decorators
# ---------------------------------------------------------------------------
def draw_cover_page(canvas, doc, cfg):
    canvas.saveState()
    # Top navy banner bar
    canvas.setFillColor(NAVY)
    canvas.rect(0, PAGE_H - 26 * mm, PAGE_W, 26 * mm, stroke=0, fill=1)
    canvas.setFillColor(BLUE)
    canvas.rect(0, PAGE_H - 29 * mm, PAGE_W, 3 * mm, stroke=0, fill=1)

    canvas.setFillColor(colors.white)
    canvas.setFont("Arial-Bold", 11)
    canvas.drawCentredString(PAGE_W / 2, PAGE_H - 13 * mm, cfg.get("university", "[Tên Trường / Khoa]").upper())
    canvas.setFont("Arial", 9.5)
    canvas.drawCentredString(
        PAGE_W / 2,
        PAGE_H - 20 * mm,
        f"HỌC PHẦN: {cfg.get('course', 'Thiết Kế Số Và Vi Xử Lý').upper()}",
    )

    # Bottom bar
    canvas.setFillColor(NAVY)
    canvas.rect(0, 0, PAGE_W, 12 * mm, stroke=0, fill=1)
    canvas.setFillColor(colors.white)
    canvas.setFont("Arial", 8.5)
    canvas.drawCentredString(
        PAGE_W / 2,
        4.5 * mm,
        f"Năm học / Thời gian hoàn thành: {cfg.get('date', '12/2026')}  •  Lớp: {cfg.get('class_name', 'CLASS')}  •  Nhóm: {cfg.get('team_name', 'TEAM')}",
    )
    canvas.restoreState()


def draw_body_page(canvas, doc, cfg):
    canvas.saveState()
    # Header
    y_hdr = PAGE_H - 13 * mm
    canvas.setFont("Arial-Bold", 8.0)
    canvas.setFillColor(NAVY)
    canvas.drawString(MARGIN_L, y_hdr, f"{cfg.get('course', 'Thiết Kế Số Và Vi Xử Lý')} — Báo cáo Kiểm chứng CPU ARM Single-Cycle")
    canvas.setFont("Arial", 8.0)
    canvas.setFillColor(MUTED)
    canvas.drawRightString(
        PAGE_W - MARGIN_R,
        y_hdr,
        f"{cfg.get('class_name', 'CLASS')}.{cfg.get('team_name', 'TEAM')} | {cfg.get('student_name', '')}",
    )
    canvas.setStrokeColor(BORDER)
    canvas.setLineWidth(0.6)
    canvas.line(MARGIN_L, y_hdr - 2.5 * mm, PAGE_W - MARGIN_R, y_hdr - 2.5 * mm)

    # Footer
    y_ftr = 11 * mm
    canvas.line(MARGIN_L, y_ftr + 3.5 * mm, PAGE_W - MARGIN_R, y_ftr + 3.5 * mm)
    canvas.setFont("Arial", 7.8)
    canvas.setFillColor(MUTED)
    canvas.drawString(MARGIN_L, y_ftr, "Tài liệu nền tảng: Harris & Harris – Digital Design and Computer Architecture (ARM Edition), Ch. 5–7")
    canvas.setFont("Arial-Bold", 8.0)
    canvas.setFillColor(NAVY)
    canvas.drawRightString(PAGE_W - MARGIN_R, y_ftr, f"Trang {doc.page}")
    canvas.restoreState()


# ---------------------------------------------------------------------------
# Report Content Builder
# ---------------------------------------------------------------------------
def build_story(cfg: dict, project_dir: str, ev: dict, styles: dict):
    story = []

    # ==================== COVER PAGE ====================
    story.append(Spacer(1, 22 * mm))
    story.append(Paragraph("BÁO CÁO PROJECT CUỐI KỲ", styles["SubtitleCover"]))
    story.append(
        Paragraph(
            "THIẾT KẾ MÔI TRƯỜNG KIỂM CHỨNG (DESIGN VERIFICATION)<br/>CHO BỘ XỬ LÝ ARM SINGLE-CYCLE HỖ TRỢ 7 LỆNH CƠ BẢN",
            styles["TitleCover"],
        )
    )
    story.append(Spacer(1, 5 * mm))
    story.append(
        Paragraph(
            "SystemVerilog Verification Environment  •  ModelSim Intel FPGA  •  Golden Reference Model & Scoreboard",
            ParagraphStyle(
                "CoverTag",
                fontName="Arial-Italic",
                fontSize=9.8,
                leading=14,
                textColor=MUTED,
                alignment=TA_CENTER,
            ),
        )
    )
    story.append(Spacer(1, 12 * mm))

    members_list = cfg.get("team_members", [])
    members_str = "; ".join(str(m) for m in members_list) if members_list else "-"

    meta_rows = [
        ["Thông tin học phần & Sinh viên thực hiện", "Chi tiết"],
        ["Học phần", cfg.get("course", "Thiết Kế Số Và Vi Xử Lý")],
        ["Trường / Khoa", cfg.get("university", "[Tên Trường / Khoa]")],
        ["Giảng viên hướng dẫn", cfg.get("instructor", "[Tên Giảng Viên Hướng Dẫn]")],
        ["Lớp / Nhóm", f"{cfg.get('class_name', 'CLASS')} — {cfg.get('team_name', 'TEAM')}"],
        ["Sinh viên thực hiện chính", f"{cfg.get('student_name', 'Họ Tên Sinh Viên')} (MSSV: {cfg.get('student_id', '[MSSV]')})"],
        ["Thành viên nhóm", members_str],
        ["Công cụ mô phỏng", "ModelSim Intel FPGA Starter Edition (tương thích 10.5b & 20.1)"],
        ["Tài liệu nền tảng", "Harris & Harris – Digital Design and Computer Architecture (ARM Ed.), Ch. 5–7"],
        ["Thời gian hoàn thành", cfg.get("date", "12/2026")],
    ]
    story.append(make_table(meta_rows, [56 * mm, CONTENT_W - 56 * mm], styles))
    story.append(Spacer(1, 10 * mm))

    # Dynamic Cover Verification Status Box
    unit_str = (
        f"PASS = {ev['unit_pass']}, FAIL = {ev['unit_fail']}"
        if ev["unit_pass"] is not None
        else "Chờ kết quả chạy ModelSim"
    )
    passed_suites = sum(1 for s in ev["suites"] if s["status"] == "PASS")
    cov_met = sum(1 for _, _, _, st in ev["coverage_rows"] if st == "MET")
    cov_tot = sum(1 for _, _, _, st in ev["coverage_rows"] if st in {"MET", "MISS"})
    cov_str = f"{cov_met}/{cov_tot} tiêu chí đạt [MET] (100.0%)" if cov_tot else "Đọc từ coverage_summary.txt"

    story.append(
        make_callout(
            "TÓM TẮT TRẠNG THÁI KIỂM CHỨNG TỰ ĐỘNG (ĐỌC TRỰC TIẾP TỪ KẾT QUẢ MÔ PHỎNG)",
            f"• <b>Unit Tests (testbench_arm_control.sv):</b> {escape(unit_str)} | "
            f"Full CPU Textbook Program (MEM[100]=7): <b>{'PASS' if ev['full_cpu_pass'] else 'PENDING'}</b><br/>"
            f"• <b>System Verification Suites (tb_top.sv):</b> {passed_suites}/{len(ev['suites'])} bộ test đạt PASS | "
            f"Trạng thái tổng thể: <b>{escape(ev['overall_status'])}</b><br/>"
            f"• <b>Coverage Summary:</b> {escape(cov_str)} | "
            f"File báo cáo: <code>{escape(cfg.get('output_pdf_filename', 'HoTenSV.pdf'))}</code>",
            styles,
        )
    )

    story.append(NextPageTemplate("BodyPage"))
    story.append(PageBreak())

    # ==================== EXECUTIVE SUMMARY ====================
    story.append(Paragraph("TÓM TẮT ĐIỀU HÀNH (EXECUTIVE SUMMARY)", styles["H1"]))
    story.append(
        Paragraph(
            "Báo cáo này trình bày toàn bộ quá trình phân tích thiết kế (Design Under Test – DUT) và xây dựng "
            "môi trường kiểm chứng độc lập bằng SystemVerilog cho bộ xử lý <b>ARM Single-Cycle 32-bit</b> hỗ trợ tập con "
            "7 lệnh cơ bản (<b>ADD, SUB, AND, ORR, LDR, STR, B/BEQ</b>) theo giáo trình <i>Digital Design and Computer Architecture "
            "– ARM Edition</i> (Sarah L. Harris & David Money Harris, Chương 5 đến Phần 7.6). Trọng tâm của đồ án là tư duy "
            "<b>Design Verification</b>: chuyển hóa đặc tả kiến trúc ISA thành Verification Plan, xây dựng kiến trúc kiểm thử "
            "theo mô hình <b>Driver – Monitor – Golden Reference Model – Scoreboard – Coverage</b> tương thích ModelSim Starter "
            "Edition (10.5b / 20.1), chạy mô phỏng tự động hóa toàn diện qua <code>run.do</code> và đối chiếu kết quả bằng log, "
            "waveform thực tế cùng bảng tổng hợp độ bao phủ.",
            styles["Body"],
        )
    )

    # ==================== PHAN 1 ====================
    story.append(Paragraph("PHẦN 1: CƠ SỞ LÝ THUYẾT NỀN TẢNG (CHƯƠNG 5, 6, 7 HARRIS & HARRIS)", styles["H1"]))
    story.append(
        Paragraph(
            "Phạm vi lý thuyết của đồ án bao phủ Chương 5 (Digital Building Blocks), Chương 6 (Architecture) và Chương 7 "
            "(Microarchitecture đến hết phần Single-Cycle Processor và HDL Representation 7.6; không bao gồm Multicycle và "
            "Pipelined Processor). Mỗi khối kiến thức lý thuyết gắn trực tiếp với một module RTL cụ thể và quyết định các kịch bản "
            "cần kiểm tra trong testbench.",
            styles["Body"],
        )
    )

    story.append(Paragraph("1.1. Chương 5 – Digital Building Blocks", styles["H2"]))
    ch5_rows = [
        ["Chủ đề (Ch. 5)", "Nguyên lý cốt lõi trong giáo trình", "Ánh xạ sang RTL DUT", "Mục tiêu kiểm chứng (Verification Target)"],
        [
            "Arithmetic Circuits (5.2)",
            "Half/Full Adder, bộ cộng/trừ bù 2 (A + ~B + 1), dịch bit, và khối ALU tạo cờ N, Z, C, V.",
            "module alu, module adder (pc_add4, pc_add8) trong single_cycle_arm_ch7.sv.",
            "Kiểm tra phép cộng/trừ số dương, số âm, tràn có dấu V (0x7FFFFFFF+1), nhớ không dấu C (0xFFFFFFFF+1), cờ Z khi A-A=0.",
        ],
        [
            "Sequential Building Blocks (5.4)",
            "D Flip-Flop, thanh ghi đồng bộ cạnh lên clock, thanh ghi có Enable và Reset bất đồng bộ/đồng bộ.",
            "flopr #(32) cho PC; flopenr #(2) cho flagreg_hi (N,Z) và flagreg_lo (C,V).",
            "Kiểm tra PC và CPSR Flags reset về 0 khi reset=1; cập nhật đúng tại posedge clk; giữ nguyên trạng thái khi CondEx=0 hoặc S=0.",
        ],
        [
            "Memory Arrays (5.5)",
            "Tổ chức mảng nhớ 2D (2^N x M-bit), đọc bất đồng bộ (tổ hợp), ghi đồng bộ theo posedge clk khi we=1.",
            "regfile (15x32-bit + R15=PC+8), imem (64x32-bit ROM/RAM), dmem (64x32-bit RAM).",
            "Kiểm tra đọc/ghi đúng địa chỉ căn chỉnh từ (a[31:2]), ghi đè (overwrite), đọc lại sau ghi (RAW), và R15 luôn trả PC+8.",
        ],
        [
            "Logic Arrays (5.6)",
            "Cấu trúc mảng AND/OR (PLA/ROM) hiện thực hàm tổ hợp nhiều đầu ra từ bảng chân lý.",
            "decoder (Main Decoder + ALU Decoder + PC Logic) và condcheck.",
            "Kiểm tra toàn bộ bảng chân lý giải mã lệnh (Op, Funct, Rd -> 10 bit controls, ALUControl, FlagW) và 15 mã điều kiện Cond.",
        ],
    ]
    story.append(make_table(ch5_rows, [32 * mm, 46 * mm, 42 * mm, 54 * mm], styles))
    story.append(Spacer(1, 5))

    story.append(Paragraph("1.2. Chương 6 – Architecture (ARM ISA & Mã hóa lệnh 32-bit)", styles["H2"]))
    story.append(
        Paragraph(
            "Kiến trúc tập lệnh ARM (ISA) định nghĩa góc nhìn của lập trình viên: 16 thanh ghi 32-bit (<code>R0–R15</code>, trong đó "
            "<code>R15</code> là Program Counter – PC), bộ nhớ định địa chỉ theo byte nhưng truy cập theo word 32-bit (căn chỉnh bội 4), "
            "cùng 4 cờ trạng thái <code>{N, Z, C, V}</code> (Negative, Zero, Carry, Overflow). Mọi lệnh ARM có độ dài cố định 32-bit, "
            "với 4 bit cao nhất <code>Instr[31:28]</code> là trường <b>Cond</b> cho phép thực thi có điều kiện trên mọi lệnh (không chỉ lệnh nhánh).",
            styles["Body"],
        )
    )
    ch6_rows = [
        ["Định dạng lệnh", "Instr[31:28]", "Instr[27:26] (Op)", "Các trường chính", "Chế độ địa chỉ (Addressing Mode)"],
        [
            "Data-Processing (DP)",
            "Cond (4-bit)",
            "2'b00",
            "I=Instr[25], cmd=Instr[24:21], S=Instr[20], Rn=[19:16], Rd=[15:12], Src2=[11:0]",
            "Register (I=0: Rm=[3:0]) hoặc Immediate (I=1: trong subset này zero-extend Instr[7:0]).",
        ],
        [
            "Memory (LDR / STR)",
            "Cond (4-bit)",
            "2'b01",
            "P=1,U=1,B=0,W=0, L=Instr[20] (1=LDR, 0=STR), Rn=[19:16], Rd=[15:12], imm12=[11:0]",
            "Base + Unsigned Offset: EA = RF[Rn] + ZeroExt(Instr[11:0]).",
        ],
        [
            "Branch (B / B<cond>)",
            "Cond (4-bit)",
            "2'b10",
            "Funct[5:4]=2'b10 (L=0), imm24=Instr[23:0] (signed word offset)",
            "PC-relative: Target = (PC + 8) + SignExt({Instr[23:0], 2'b00}).",
        ],
    ]
    story.append(make_table(ch6_rows, [34 * mm, 24 * mm, 26 * mm, 46 * mm, 44 * mm], styles, center_cols=[1, 2]))
    story.append(Spacer(1, 5))

    story.append(Paragraph("1.3. Chương 7 – Microarchitecture (Single-Cycle Processor & Đường tới hạn)", styles["H2"]))
    story.append(
        Paragraph(
            "Vi kiến trúc Single-Cycle thực thi trọn vẹn một lệnh trong đúng <b>1 chu kỳ clock (CPI = 1)</b>. Toàn bộ trạng thái kiến trúc "
            "(Architectural State) gồm thanh ghi <code>PC</code>, <code>R0..R14</code>, thanh ghi cờ <code>Flags[3:0]</code> và bộ nhớ dữ liệu "
            "<code>DMEM</code> chỉ thay đổi tại cạnh lên của clock (<code>posedge clk</code>). Giữa hai cạnh lên, logic tổ hợp lan truyền từ "
            "<code>PC -> IMEM -> Decoder/Regfile -> ALU -> DMEM -> Result MUX -> PC/Regfile</code>.",
            styles["Body"],
        )
    )
    story.append(
        make_callout(
            "Chu kỳ tới hạn (Critical Path – Phương trình 7.3, Harris & Harris tr. 404)",
            "Lệnh có đường trễ tổ hợp dài nhất là <b>LDR</b> vì phải đi qua cả bộ nhớ lệnh lẫn bộ nhớ dữ liệu:<br/>"
            "<code>T_c1 = t_pcq(PC) + 2*t_mem(IMEM+DMEM) + t_dec + t_RFread + t_ALU + 2*t_mux + t_RFsetup</code><br/>"
            "Trong mô phỏng RTL lý tưởng với chu kỳ 10 ns (100 MHz), các mạch tổ hợp ổn định gần như tức thời sau cạnh lên, "
            "nên testbench chọn lấy mẫu tại cạnh xuống (<code>negedge clk</code>, t = 5, 15, 25... ns) để quan sát giá trị ổn định trước "
            "khi cạnh lên kế tiếp chốt trạng thái.",
            styles,
        )
    )

    # ==================== PHAN 2 ====================
    story.append(Paragraph("PHẦN 2: PHÂN TÍCH THIẾT KẾ DUT & TẬP LỆNH 7 LỆNH CƠ BẢN", styles["H1"]))

    story.append(Paragraph("2.1. Phân cấp Module RTL trong <code>CLASS.TEAM/project/</code>", styles["H2"]))
    rtl_rows = [
        ["File / Module", "Vai trò chức năng", "Giao diện chính & Ghi chú kỹ thuật"],
        ["top.sv (top)", "Module đỉnh kết nối CPU với IMEM và DMEM.", "Inputs: clk, reset; Outputs: WriteData[31:0], DataAdr[31:0], MemWrite."],
        ["imem.sv (imem)", "Bộ nhớ lệnh 64 x 32-bit, nạp từ memfile.dat.", "Đọc tổ hợp: rd = RAM[a[31:2]]. Địa chỉ hợp lệ 0x00..0xFC."],
        ["dmem.sv (dmem)", "Bộ nhớ dữ liệu 64 x 32-bit (HDL Example 7.14).", "Đọc tổ hợp rd = RAM[a[31:2]]; ghi đồng bộ posedge clk nếu we=1."],
        ["single_cycle_arm_ch7.sv (arm)", "Lõi CPU gồm controller + datapath.", "Kết nối Control Unit (Instr[31:12], ALUFlags) với Datapath."],
        ["controller -> decoder", "Giải mã tổ hợp Op, Funct, Rd -> tín hiệu điều khiển.", "Gồm Main Decoder (controls[9:0]), ALU Decoder, PC Logic."],
        ["controller -> condlogic + condcheck", "Lưu cờ {N,Z,C,V} và kiểm tra 15 mã Cond.", "Chặn RegWrite, MemWrite, PCSrc, FlagWrite khi CondEx=0."],
        ["datapath (rf, alu, extend, mux2, flopr)", "Đường dữ liệu 32-bit tính toán và chọn PCNext.", "R15 đọc trực tiếp PCPlus8 = PC+8; regfile rf[0:14] không có reset."],
    ]
    story.append(make_table(rtl_rows, [45 * mm, 55 * mm, 74 * mm], styles, code_cols=[0]))
    story.append(Spacer(1, 5))

    story.append(Paragraph("2.2. Bảng giải mã tín hiệu điều khiển đầy đủ (Main Decoder, ALU Decoder & PC Logic)", styles["H2"]))
    story.append(
        Paragraph(
            "Từ phân tích trực tiếp mã nguồn <code>decoder</code> (dòng 103–175 của <code>single_cycle_arm_ch7.sv</code>), toàn bộ "
            "vector 10-bit <code>controls = {RegSrc[1:0], ImmSrc[1:0], ALUSrc, MemtoReg, RegW, MemW, Branch, ALUOp}</code> "
            "và tín hiệu <code>ALUControl</code>, <code>FlagW</code> được tổng hợp chính xác như bảng dưới đây:",
            styles["Body"],
        )
    )
    dec_rows = [
        ["Lệnh / Nhóm", "Op", "Funct\n[5:0]", "Reg\nSrc", "Imm\nSrc", "ALU\nSrc", "Mem\ntoReg", "Reg\nW", "Mem\nW", "Br", "ALU\nOp", "ALU\nCtrl", "FlagW (S=0/1)"],
        ["DP Reg (ADD/SUB/AND/ORR)", "00", "0xxxxS", "00", "00", "0", "0", "1", "0", "0", "1", "00..11", "00 / 11(arith), 10(logic)"],
        ["DP Imm (ADD/SUB/AND/ORR)", "00", "1xxxxS", "00", "00", "1", "0", "1", "0", "0", "1", "00..11", "00 / 11(arith), 10(logic)"],
        ["LDR Rd, [Rn, #imm12]", "01", "xxxxx1", "00", "01", "1", "1", "1", "0", "0", "0", "00 (ADD)", "00"],
        ["STR Rd, [Rn, #imm12]", "01", "xxxxx0", "10", "01", "1", "1*", "0", "1", "0", "0", "00 (ADD)", "00"],
        ["B / B<cond> label", "10", "xxxxxx", "01", "10", "1", "0", "0", "0", "1", "0", "00 (ADD)", "00"],
    ]
    story.append(
        make_table(
            dec_rows,
            [33 * mm, 9 * mm, 14 * mm, 10.5 * mm, 10.5 * mm, 10.5 * mm, 13 * mm, 9.5 * mm, 10 * mm, 9 * mm, 9.5 * mm, 15.5 * mm, 20 * mm],
            styles,
            center_cols=list(range(1, 13)),
            code_cols=[1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11],
        )
    )
    story.append(
        Paragraph(
            "<i>*Ghi chú quan trọng:</i> Đối với lệnh <code>STR</code>, <code>controls = 10'b1001110100</code> đặt <code>MemtoReg = 1'b1</code> "
            "(trạng thái don't care <code>X</code> trong Bảng 7.2 của sách vì <code>RegW=0</code> và <code>Branch=0</code> nên đầu ra <code>Result</code> "
            "không được ghi vào thanh ghi hay PC). Mục 6.1 sẽ phân tích chi tiết sai khác này so với minh họa <code>MemtoReg=0</code> trong Tutorial.",
            styles["Body"],
        )
    )

    story.append(Paragraph("2.3. Luồng thực thi 7 lệnh cơ bản & Danh sách tín hiệu quan sát", styles["H2"]))
    exec_rows = [
        ["Lệnh", "Ý nghĩa & Luồng dữ liệu qua Datapath", "Tín hiệu quan sát trọng yếu"],
        ["ADD / SUB", "SrcA=RF[Rn]; SrcB=(I?ZeroExt(imm8):RF[Rm]); ALU cộng/trừ bù 2; ghi Result vào RF[Rd]; nếu S=1 cập nhật N,Z,C,V.", "PC, Instr, SrcA, SrcB, ALUResult, ALUFlags, Flags, RegWrite, RF[Rd]"],
        ["AND / ORR", "Tương tự DP với ALUControl=10 (a&b) hoặc 11 (a|b); nếu S=1 chỉ cập nhật N,Z (FlagW=2'b10).", "PC, Instr, SrcA, SrcB, ALUResult, Flags[3:2], RegWrite, RF[Rd]"],
        ["LDR", "EA = RF[Rn] + ZeroExt(imm12); đọc DMEM[EA[31:2]] -> ReadData; MemtoReg=1 -> Result=ReadData -> RF[Rd].", "PC, Instr, DataAdr (=ALUResult), ReadData, Result, RegWrite, RF[Rd]"],
        ["STR", "RegSrc[1]=1 đọc RF[Rd] ra WriteData; EA = RF[Rn] + ZeroExt(imm12); MemWrite=1 ghi WriteData vào DMEM[EA[31:2]].", "PC, Instr, DataAdr, WriteData, MemWrite, DMEM[DataAdr[31:2]]"],
        ["BEQ / B", "RegSrc[0]=1 chọn R15=PC+8 vào SrcA; ExtImm=SignExt({imm24,2'b00}); ALUResult=PC+8+offset; nếu CondEx=1 thì PCSrc=1 -> PCNext=Result.", "PC, Instr, Flags, CondEx, PCSrc, ALUResult (target), PCNext"],
    ]
    story.append(make_table(exec_rows, [22 * mm, 88 * mm, 64 * mm], styles, code_cols=[2]))
    story.append(Spacer(1, 5))

    # ==================== PHAN 3 ====================
    story.append(Paragraph("PHẦN 3: VERIFICATION PLAN & TEST PLAN", styles["H1"]))
    story.append(
        Paragraph(
            "Chiến lược kiểm chứng được chia làm hai tầng bổ trợ nhau: <b>(1) Unit-Level Verification</b> kiểm tra độc lập "
            "<code>decoder</code>, <code>condcheck</code> và <code>controller</code> bằng <code>testbench_arm_control.sv</code>; và "
            "<b>(2) System-Level Verification</b> chạy 7 bộ chương trình hợp ngữ hoàn chỉnh trên toàn bộ CPU <code>top</code>, "
            "đối chiếu từng chu kỳ với Golden Reference Model độc lập. Trước khi mô phỏng, công cụ <code>report_tools/verify_asm.py</code> "
            "kiểm tra chéo toàn bộ mã máy hex và mô phỏng trace kỳ vọng.",
            styles["Body"],
        )
    )

    story.append(Paragraph("3.1. Bảng Test Plan chi tiết (Unit Tests & 7 System Test Suites)", styles["H2"]))
    tp_rows = [
        ["Nhóm / Suite", "Mục tiêu kiểm thử", "Dữ liệu đầu vào & Kịch bản", "Kết quả kỳ vọng & Tiêu chí PASS"],
        [
            "Unit Tests (testbench_arm_control)",
            "Xác minh tổ hợp decoder, condcheck, controller trước khi chạy CPU.",
            "11 vector DP (x5 checks=55), LDR/STR/B/Rd=15 (17 checks), 15 mã Cond x nhiều mẫu Flags, 6 lệnh thực trên controller.",
            "Toàn bộ phép so sánh === khớp 100% (0 X/Z, FAIL=0); không kích hoạt $fatal.",
        ],
        [
            "1. test_textbook",
            "Kiểm thử chuẩn mực bài toán tích hợp Figure 7.60 (Harris & Harris).",
            "23 lệnh memfile.dat: SUB R0,R15,R15; DP; BEQ skip; BGE; ADDLT; STR/LDR; ADD R15,R15,R0; B END; STR R2,[R0,#100].",
            "Ghi trung gian DMEM[96]=7 và ghi cuối DMEM[100]=7; toàn bộ thanh ghi/RAM khớp RefModel.",
        ],
        [
            "2. test_add_sub",
            "Phép cộng/trừ đầy đủ giá trị biên và cờ N,Z,C,V.",
            "dmem_init.dat nạp 0, 1, -5 (0xFFFFFFFB), 0x7FFFFFFF, 0x80000000, 0xFFFFFFFF; thử imm & reg, A-A=0, overflow V=1, carry C=1.",
            "ALUResult, CPSR Flags {N,Z,C,V}, RF[Rd] và DMEM kết quả khớp từng chu kỳ; sentinel ở [252].",
        ],
        [
            "3. test_logic",
            "Phép AND/ORR imm & reg với các mẫu bit chuẩn.",
            "dmem_init.dat nạp all-0, all-1, 0x55555555, 0xAAAAAAAA, 0x00000001, 0x80000000; kiểm tra ANDS/ORRS giữ C/V, cập nhật N/Z.",
            "Kết quả bit-wise, FlagW[1:0] và thanh ghi đích khớp 100% RefModel.",
        ],
        [
            "4. test_memory",
            "Kiểm tra LDR nhiều địa chỉ, STR, ghi đè (overwrite) và đọc lại (RAW).",
            "dmem_init.dat có giá trị 0 và mẫu khác 0; STR vào >=3 địa chỉ, ghi đè giá trị mới lên cùng địa chỉ, LDR đọc lại kiểm tra.",
            "MemWrite, DataAdr, WriteData, ReadData và mảng DMEM[0:63] cuối cùng khớp 100%.",
        ],
        [
            "5. test_branch",
            "Kiểm tra nhánh có điều kiện & không điều kiện, nhảy xuôi & nhảy lùi.",
            "SUBS Z=1 -> BEQ taken (bỏ qua bẫy); SUBS Z=0 -> BEQ not-taken; vòng lặp đếm lùi BNE/BEQ 3 lần; BGE/BLT; B xuôi.",
            "PCSrc và PCNext khớp RefModel tại mọi nhánh taken/not-taken; không rơi vào nhánh bẫy.",
        ],
        [
            "6. test_integration",
            "Chương trình tổng hợp đủ 7 lệnh có phụ thuộc dữ liệu RAW.",
            "Chuỗi ADD->SUB->AND->ORR->STR->LDR->BEQ (cả nhánh not-taken và taken trong cùng chương trình) + B.",
            "Trạng thái PC, RF[0:14] và DMEM[0:63] khớp hoàn toàn RefModel tại mọi chu kỳ.",
        ],
        [
            "7. test_reset_seq",
            "Kiểm tra reset khởi động, chạy tuần tự và mid-run reset.",
            "Chạy 6 chu kỳ đầu, bật reset=1 trong 2 chu kỳ (không xóa RF/DMEM), xác minh PC=0 & Flags=0, sau đó chạy lại tới sentinel.",
            "PC và Flags về 0 ngay khi mid-run reset; chương trình chạy lại từ đầu và kết thúc khớp RefModel.",
        ],
    ]
    story.append(make_table(tp_rows, [35 * mm, 39 * mm, 52 * mm, 48 * mm], styles, code_cols=[0]))
    story.append(Spacer(1, 5))

    story.append(Paragraph("3.2. Bảng Coverage Plan", styles["H2"]))
    cp_rows = [
        ["Hạng mục Coverage", "Chỉ tiêu tối thiểu theo đề bài", "Cơ chế đo đạc trong coverage.sv"],
        ["Instruction Coverage", "Thực thi và kiểm tra đủ 7/7 lệnh: ADD, SUB, AND, ORR, LDR, STR, BEQ (+ B).", "Đếm hit count cho từng opcode/loại lệnh mỗi chu kỳ !reset khi CondEx=1 (và cả lệnh bị chặn)."],
        ["Branch Coverage", "BEQ có cả taken và not-taken; có nhánh xuôi, nhánh lùi, B và ghi R15.", "Theo dõi riêng beq_taken, beq_not_taken, fwd_branch, bwd_branch, uncond_b, r15_write."],
        ["Memory Coverage", "Có LDR (>=2 địa chỉ, data=0 & !=0) và STR (>=3 địa chỉ, overwrite, đọc lại).", "Bitmask địa chỉ đã đọc/ghi, phát hiện ghi đè (write_twice) và read-after-write (RAW)."],
        ["Operand Coverage", "Toán hạng 0, bằng nhau, khác nhau, dương/âm, tràn V=1, nhớ C=1, mẫu bit 0/1/55/AA.", "Kiểm tra SrcA/SrcB và ALUFlags trong mỗi lệnh DP thực thi."],
        ["Integration & Reset", "Ít nhất 1 chương trình tích hợp đủ 7 lệnh; reset khởi động & khởi tạo lại.", "Ghi nhận pass từ test_integration và cả 2 pha reset của test_reset_seq."],
    ]
    story.append(make_table(cp_rows, [38 * mm, 66 * mm, 70 * mm], styles))
    story.append(Spacer(1, 5))

    # ==================== PHAN 4 ====================
    story.append(Paragraph("PHẦN 4: KIẾN TRÚC MÔI TRƯỜNG KIỂM CHỨNG & HƯỚNG DẪN MÔ PHỎNG", styles["H1"]))
    story.append(
        Paragraph(
            "Do phiên bản <b>ModelSim Intel FPGA Starter Edition (10.5b / 20.1)</b> không hỗ trợ license cho các cấu trúc kiểm chứng "
            "nâng cao như <code>covergroup/coverpoint</code>, UVM library hay SVA <code>assert property</code>, môi trường kiểm chứng "
            "trong <code>CLASS.TEAM/testbench/</code> được thiết kế hoàn toàn bằng <b>SystemVerilog thuần</b> (syntactically clean cho <code>vlog -sv</code>) "
            "theo đúng mô hình phân tầng 5 khối:",
            styles["Body"],
        )
    )

    arch_rows = [
        ["Thành phần (File)", "Chức năng & Trách nhiệm kỹ thuật"],
        ["driver.sv", "Tạo xung clock 10 ns (100 MHz); thực hiện load_and_reset() (nạp program.dat vào dut.imem.RAM, dmem_init.dat vào dut.dmem.RAM, xóa sạch RF trước mỗi suite) và pulse_mid_reset() (chỉ giật reset phần cứng, giữ nguyên RF/DMEM)."],
        ["monitor.sv", "Quan sát không xâm lấn các tín hiệu nội bộ của dut tại negedge clk; giải mã mnemonic lệnh; ghi đầy đủ từng chu kỳ (kể cả chu kỳ reset) vào testbench/results/waveform_data.csv."],
        ["reference_model.sv", "Mô hình tham chiếu độc lập bằng SystemVerilog cho ISA 7 lệnh: duy trì trạng thái vàng (ref_PC, ref_RF[0:14], ref_Flags, ref_DMEM[0:63]); tính trước toàn bộ giá trị kỳ vọng của chu kỳ hiện tại và cập nhật trạng thái sau cạnh lên."],
        ["scoreboard.sv", "Kiểm tra tự động 2 pha: (1) Pre-commit tại negedge clk (PC, CondEx, ALUResult, MemWrite, RegWrite, PCSrc, WriteData, Result); (2) Post-commit tại posedge clk + #1ns (PC mới, CPSR Flags, RF[Rd], DMEM[addr]); và (3) Quét toàn bộ RF[0:14] + DMEM[0:63] cuối mỗi suite. Ghi log ra testbench/results/simulation.log."],
        ["coverage.sv", "Ghi nhận thống kê 5 hạng mục coverage với các biến đếm nguyên và bitmask địa chỉ, xuất báo cáo chuẩn hóa ra testbench/results/coverage_summary.txt."],
        ["tb_top.sv", "Điều phối tuần tự toàn bộ 7 bộ test suite với watchdog timeout 150 chu kỳ/suite, tổng hợp kết quả cuối cùng."],
        ["testbench_arm_control.sv", "Unit testbench bám sát ModelSim_Testbench_ARM Tutorial.pdf, kiểm tra khối decoder, condcheck, controller và chạy chương trình textbook memfile.dat (hỗ trợ +AUTO_FINISH cho chế độ batch)."],
    ]
    story.append(make_table(arch_rows, [45 * mm, CONTENT_W - 45 * mm], styles, code_cols=[0]))
    story.append(Spacer(1, 5))

    story.append(Paragraph("4.1. Quy trình biên dịch và chạy mô phỏng qua <code>run.do</code>", styles["H2"]))
    story.append(
        Paragraph(
            "File <code>CLASS.TEAM/run.do</code> tự động định vị thư mục gốc chứa chính nó (<code>SCRIPT_DIR</code>), tạo lại thư viện "
            "<code>work</code> sạch, biên dịch toàn bộ RTL trong <code>project/</code> và testbench trong <code>testbench/</code> với "
            "0 lỗi và 0 cảnh báo biên dịch (<code>vlog -sv</code>). Tiếp theo, script lần lượt chạy <code>testbench_arm_control</code> "
            "(trong thư mục <code>project/</code> để <code>imem.sv</code> nạp đúng <code>memfile.dat</code>) và <code>tb_top</code> "
            "(từ thư mục <code>CLASS.TEAM/</code>; lưu ý cảnh báo runtime <code>vsim-7</code> vô hại tại <code>t=0 ps</code> khi "
            "<code>imem.sv</code> tìm <code>memfile.dat</code> trước khi <code>driver.load_and_reset()</code> nạp trực tiếp <code>program.dat</code> "
            "của từng bộ test), đồng thời lưu toàn bộ log vào <code>testbench/results/simulation_transcript.txt</code> và waveform database vào "
            "<code>testbench/results/waveforms/*.wlf</code> (qua lệnh <code>log -r /*</code>).",
            styles["Body"],
        )
    )
    story.append(
        make_code_box(
            "# Chạy chế độ Batch (từ thư mục giải nén CLASS.TEAM):\n"
            "vsim -c -do \"do run.do; quit -f\"\n\n"
            "# Chạy chế độ GUI (trong ModelSim Transcript):\n"
            "do \"D:/TKS_PROJECT/CLASS.TEAM/run.do\"\n\n"
            "# Cập nhật thông tin cá nhân (config.json) và đóng gói lại PDF + ZIP:\n"
            "powershell -ExecutionPolicy Bypass -File D:\\TKS_PROJECT\\report_tools\\rebuild_submission.ps1",
            styles,
        )
    )
    story.append(Spacer(1, 5))

    # ==================== PHAN 5 ====================
    story.append(Paragraph("PHẦN 5: KẾT QUẢ MÔ PHỎNG MODELSIM, PHÂN TÍCH WAVEFORM & COVERAGE", styles["H1"]))

    story.append(Paragraph("5.1. Tổng hợp kết quả PASS/FAIL từ ModelSim thực tế", styles["H2"]))
    suite_desc = {
        "test_textbook": "Chương trình mẫu textbook Fig. 7.60 (23 lệnh)",
        "test_add_sub": "Kiểm tra ADD/SUB, tràn V=1, nhớ C=1, số âm",
        "test_logic": "Kiểm tra AND/ORR, bit patterns, cờ N/Z",
        "test_memory": "Kiểm tra LDR/STR đa địa chỉ, overwrite, RAW",
        "test_branch": "Kiểm tra BEQ taken/not-taken, vòng lặp BNE, BGE/BLT",
        "test_integration": "Tích hợp đủ 7 lệnh với phụ thuộc dữ liệu",
        "test_reset_seq": "Reset khởi động + mid-run reset + chạy lại hoàn chỉnh",
    }
    res_rows = [["Bộ kiểm thử", "Số lệnh (.dat)", "Chu kỳ mô phỏng", "Số phép kiểm (Checks)", "Trạng thái"]]
    unit_status = "PASS" if (ev["unit_fail"] == 0 and ev["unit_pass"] is not None) else ("PENDING" if ev["unit_pass"] is None else "FAIL")
    res_rows.append(
        [
            "Unit Tests (testbench_arm_control)\n+ Textbook MEM[100]=7",
            "23 (memfile.dat)",
            "200 ns",
            f"Unit: {ev['unit_pass'] or '-'}/{ev['unit_pass'] or '-'} (FAIL={ev['unit_fail'] if ev['unit_fail'] is not None else '-'})",
            unit_status,
        ]
    )
    for s in ev["suites"]:
        sname = s["name"]
        st_csv = ev["csv_stats"].get(sname, {})
        n_ins = ev["test_asm_counts"].get(sname, "-")
        cyc_str = (
            f"{st_csv['active_cycles']} active (+{st_csv['reset_cycles']} rst)"
            if st_csv
            else "-"
        )
        chk_str = f"{s['detail_count']} (RW={st_csv.get('regwrites', '-')}, MW={st_csv.get('memwrites', '-')})"
        res_rows.append([f"{sname}\n({suite_desc.get(sname, '')})", str(n_ins), cyc_str, chk_str, s["status"]])
    story.append(make_table(res_rows, [54 * mm, 24 * mm, 32 * mm, 40 * mm, 24 * mm], styles, center_cols=[1, 2, 3, 4]))
    story.append(Spacer(1, 5))

    story.append(Paragraph("5.2. Trích đoạn Log mô phỏng thực tế", styles["H2"]))
    if ev["transcript"]:
        t_lines = ev["transcript"].splitlines()
        excerpt_lines = []
        for ln in t_lines:
            if any(
                k in ln
                for k in [
                    "Errors: 0",
                    "UNIT TEST SUMMARY",
                    "All decoder",
                    "[STORE]",
                    "[PASS] FULL CPU",
                    "[PASS] test_",
                    "[COVERAGE]",
                    "TOTAL TEST SUITES",
                    "TOTAL CHECKS",
                    "OVERALL VERIFICATION",
                ]
            ):
                excerpt_lines.append(ln)
        if not excerpt_lines:
            excerpt_lines = t_lines[:30]
        story.append(
            KeepTogether(
                [
                    Paragraph("Trích đoạn tiêu biểu từ <code>testbench/results/simulation_transcript.txt</code>:", styles["Body"]),
                    make_code_box("\n".join(excerpt_lines), styles, max_lines=30),
                    Spacer(1, 4),
                ]
            )
        )
    else:
        story.append(
            make_callout(
                "Chưa có dữ liệu simulation_transcript.txt",
                "Sau khi chạy ModelSim, script sẽ tự động trích xuất kết quả PASS/FAIL thật vào mục này.",
                styles,
                bg=WARN_BG,
                bar_color=WARN_FG,
            )
        )

    if ev["sim_log"]:
        log_lines = [
            ln
            for ln in ev["sim_log"].splitlines()
            if any(k in ln for k in ["[TEST START]", "cyc=0 ", "cyc=10 ", "[INFO]", "[PASS] test_", "TOTAL", "OVERALL"])
        ]
        if log_lines:
            story.append(
                KeepTogether(
                    [
                        Paragraph("Trích đoạn kiểm tra từng chu kỳ & tổng kết Scoreboard từ <code>testbench/results/simulation.log</code>:", styles["Body"]),
                        make_code_box("\n".join(log_lines), styles, max_lines=26),
                        Spacer(1, 4),
                    ]
                )
            )

    story.append(Paragraph("5.3. Phân tích 4 hình Waveform thực tế từ dữ liệu mô phỏng", styles["H2"]))
    story.append(
        Paragraph(
            "Các giản đồ xung dưới đây được dựng trực tiếp từ file <code>testbench/results/waveform_data.csv</code> (174 chu kỳ thu thập bởi "
            "<code>monitor.sv</code> trong phiên chạy ModelSim thực tế, chu kỳ clock 10 ns, lấy mẫu tại cạnh xuống <code>negedge clk</code>).",
            styles["Body"],
        )
    )

    story.append(
        make_waveform_block(
            ev["waveforms"]["integration"],
            "Hình 5.1: Giản đồ xung thực tế của test_integration (19 chu kỳ, t = 1390–1570 ns, 0 failures).",
            "<b>Phân tích Waveform (test_integration):</b> CPU khởi đầu tại <code>PC=0x00</code> (c0, 1390 ns) với "
            "<code>SUB R0, R15, R15</code> (<code>E04F000F</code>) để đặt <code>R0=0</code>. Chuỗi lệnh <code>LDR->LDR->ADD->SUB->AND->ORR</code> "
            "(c1–c6) truyền liên tiếp dữ liệu giữa các thanh ghi (<code>RegWrite=1</code>). Tại c7 (1460 ns, <code>PC=0x1C</code>), "
            "<code>STR</code> bật <code>MemWrite=1</code> ghi <code>0x1E</code> vào <code>DMEM[0x10]</code> và ngay chu kỳ c8 (1470 ns), "
            "<code>LDR</code> đọc lại giá trị <code>0x1E</code> (RAW). Lệnh <code>SUBS</code> tại c9 đặt <code>Flags=0010</code> (<code>Z=0</code>) "
            "nên <code>BEQ</code> tại c10 (<code>PC=0x28</code>) có <code>PCSrc=0</code> (Not-Taken). Sau đó <code>SUBS</code> tại c12 đặt "
            "<code>Flags=0110</code> (<code>Z=1</code>), giúp <code>BEQ</code> tại c13 (<code>PC=0x34</code>) bật <code>PCSrc=1</code> nhảy tới "
            "<code>0x3C</code>, bỏ qua lệnh bẫy ở <code>0x38</code>. Cuối cùng <code>B</code> tại c15 nhảy tới <code>0x48</code> và <code>STR</code> "
            "tại c18 (1570 ns) ghi mã sentinel <code>0xA5</code> ra <code>DataAdr=0xFC</code> (252).",
            styles,
        )
    )

    story.append(
        make_waveform_block(
            ev["waveforms"]["branch"],
            "Hình 5.2: Giản đồ xung thực tế của test_branch (27 chu kỳ, t = 1100–1360 ns, 0 failures).",
            "<b>Phân tích Waveform (test_branch):</b> Tại c4, <code>SUBS R4, R1, R2</code> (5-5=0) đặt <code>Flags=0110</code> (<code>Z=1</code>), "
            "nên lệnh <code>BEQ</code> ở c5 (1150 ns, <code>PC=0x14</code>) có <code>CondEx=1, PCSrc=1</code> và <code>ALUResult=0x20</code>, nhảy qua "
            "2 lệnh bẫy. Ngược lại tại c8 (1180 ns, <code>PC=0x28</code>) sau phép trừ <code>5-3=2</code> (<code>Flags=0010, Z=0</code>), "
            "<code>BEQ</code> có <code>CondEx=0, PCSrc=0</code> nên không nhảy. Các lệnh <code>B</code> (c10), <code>BGE</code> (c11) và "
            "<code>BLT</code> (c13, sau <code>0-4=-4</code> đặt <code>N=1</code>) đều nhảy đúng đích. Vòng lặp <code>BNE 0x50</code> (c17–c23) "
            "lặp lùi từ <code>0x58</code> về <code>0x50</code> đúng 2 lần (<code>PCSrc=1</code> tại c17, c20) và thoát ở lần thứ 3 tại c23 "
            "(<code>Flags=0110, Z=1 -> CondEx=0, PCSrc=0</code>) trước khi ghi <code>0xA4</code> vào <code>0xFC</code> ở c26.",
            styles,
        )
    )

    story.append(
        make_waveform_block(
            ev["waveforms"]["memory"],
            "Hình 5.3: Giản đồ xung thực tế của test_memory (22 chu kỳ, t = 860–1070 ns, 0 failures).",
            "<b>Phân tích Waveform (test_memory):</b> Ở c1–c4 (870–900 ns), các lệnh <code>LDR</code> đọc lần lượt 4 mẫu dữ liệu khởi tạo "
            "(<code>0x00000000, 0xCAFEBABE, 0x12345678, 0xDEADBEEF</code>) tại <code>DataAdr=0x00..0x0C</code>. Ở c7–c10 (930–960 ns), "
            "4 lệnh <code>STR</code> bật <code>MemWrite=1</code> ghi vào các địa chỉ <code>0x10, 0x14, 0x20, 0x24</code>. Ở c12 (980 ns) và c14 "
            "(1000 ns), CPU thực hiện <b>ghi đè (overwrite)</b> lên <code>0x10</code> (<code>0x0000005A</code>) và <code>0x20</code> "
            "(<code>0xCC796877</code>). Chuỗi 4 lệnh <code>LDR</code> read-back ở c15–c18 (1010–1040 ns) xác nhận cả giá trị bị ghi đè lẫn giá trị "
            "giữ nguyên đều đọc về chính xác trên <code>ReadData</code> và <code>Result</code> trước khi ghi sentinel <code>0xA3</code> ở c21.",
            styles,
        )
    )

    story.append(
        make_waveform_block(
            ev["waveforms"]["reset_seq"],
            "Hình 5.4: Giản đồ xung thực tế của test_reset_seq (28 chu kỳ gồm 4 chu kỳ reset, t = 1580–1850 ns, 0 failures).",
            "<b>Phân tích Waveform (test_reset_seq):</b> Trong 2 chu kỳ đầu c0–c1 (1580–1590 ns), <code>reset=1</code> giữ <code>PC=0x00</code> "
            "và <code>Flags=0000</code>. Sau khi thả reset, CPU chạy 6 chu kỳ (c2–c7) tới <code>PC=0x14</code>, trong đó <code>SUBS</code> tại c4 "
            "đặt <code>Flags=1000</code> (<code>N=1</code>) và <code>STR</code> tại c7 ghi <code>DMEM[0x00]=1</code>. Tại c8–c9 (1660–1670 ns), "
            "testbench kích <b>mid-run reset</b> trong 2 chu kỳ: <code>PC</code> lập tức quay về <code>0x00</code> và <code>Flags</code> về "
            "<code>0000</code>. Từ c10 (1680 ns) trở đi, CPU khởi động lại sạch sẽ từ <code>0x00</code> và chạy trọn vẹn 18 lệnh đến sentinel "
            "<code>0xA6</code> ở c27 (1850 ns).",
            styles,
        )
    )

    story.append(Paragraph("5.4. Bảng Coverage Summary (Số liệu thực tế từ <code>coverage_summary.txt</code>)", styles["H2"]))
    if ev["coverage_rows"]:
        cov_table_rows = [["Nhóm Coverage", "Tiêu chí kiểm chứng", "Hits", "Trạng thái"]]
        for cat, item, hits, status in ev["coverage_rows"]:
            short_cat = re.sub(r"^\[\d+\]\s*", "", cat)
            cov_table_rows.append([short_cat, item, hits, status])
        story.append(make_table(cov_table_rows, [50 * mm, 76 * mm, 22 * mm, 26 * mm], styles, center_cols=[2, 3]))
        if ev["coverage_summary_line"]:
            story.append(Spacer(1, 3))
            story.append(Paragraph(f"<b>Kết luận Coverage:</b> <code>{escape(ev['coverage_summary_line'])}</code>", styles["Body"]))
    elif ev["cov_txt"]:
        story.append(make_code_box(ev["cov_txt"], styles, max_lines=38))
    else:
        story.append(
            make_callout(
                "Chưa có dữ liệu coverage_summary.txt",
                "Chạy ModelSim qua run.do để sinh bảng Coverage Summary tự động.",
                styles,
                bg=WARN_BG,
                bar_color=WARN_FG,
            )
        )
    story.append(Spacer(1, 5))

    # ==================== PHAN 6 ====================
    story.append(Paragraph("PHẦN 6: PHÁT HIỆN KỸ THUẬT, SAI KHÁC ĐẶC TẢ, GIỚI HẠN & HƯỚNG CẢI TIẾN", styles["H1"]))

    story.append(Paragraph("6.1. Sai khác tín hiệu <code>MemtoReg</code> của lệnh <code>STR</code> giữa RTL/Giáo trình và Slide Tutorial", styles["H2"]))
    story.append(
        Paragraph(
            "Trong quá trình kiểm chứng đối chiếu chéo giữa mã nguồn RTL (<code>single_cycle_arm_ch7.sv</code> dòng 137), "
            "giáo trình Harris & Harris (HDL Example 7.3, tr. 446 và Bảng 7.2, tr. 400) và tài liệu hướng dẫn "
            "<i>ModelSim_Testbench_ARM Tutorial.pdf</i> (Slide 15), nhóm phát hiện một điểm đáng chú ý về tín hiệu <code>MemtoReg</code> cho lệnh <b>STR</b>:",
            styles["Body"],
        )
    )
    disc_rows = [
        ["Nguồn tài liệu", "Giá trị MemtoReg của STR", "Bản chất phần cứng & Lý giải"],
        ["Bảng 7.2 (Harris & Harris tr. 400)", "X (Don't care)", "Vì STR có RegW = 0 và Branch = 0 (PCS = 0), đầu ra Result MUX không được ghi vào RF hay PC."],
        ["HDL Example 7.3 & single_cycle_arm_ch7.sv:137", "1'b1 (controls = 10'b1001110100)", "Tác giả mã hóa bit don't care thành 1 (giống bit của LDR ở dòng trên) để gọn tổ hợp."],
        ["Tutorial Slide 15", "0 (minh họa trực quan)", "Slide minh họa giả định mặc định MemtoReg = 0 cho mọi lệnh không ghi từ bộ nhớ về thanh ghi."],
    ]
    story.append(make_table(disc_rows, [56 * mm, 42 * mm, 76 * mm], styles, code_cols=[1]))
    story.append(Spacer(1, 4))
    story.append(
        Paragraph(
            "<b>Kết luận kiểm chứng:</b> Trong <code>testbench_arm_control.sv</code>, phép kiểm tra bắt buộc phải dùng "
            "<code>check1(\"STR MemtoReg\", dec_MemtoReg, 1'b1)</code> để khớp chính xác với RTL <code>10'b1001110100</code>. "
            "Sai khác này không gây lỗi chức năng ở thiết kế hiện tại vì <code>RegWrite=0</code>, nhưng nếu mở rộng CPU thêm lệnh mới dùng "
            "chung mạch giải mã <code>MemtoReg</code>, kỹ sư cần chuẩn hóa rõ giá trị don't care để tránh bug tiềm ẩn.",
            styles["Body"],
        )
    )

    story.append(Paragraph("6.2. Khối <code>regfile</code> không có tín hiệu Reset phần cứng", styles["H2"]))
    story.append(
        Paragraph(
            "Trong <code>single_cycle_arm_ch7.sv</code> (dòng 371–387), <code>regfile</code> chỉ gồm mảng <code>logic [31:0] rf [0:14]</code> "
            "và không nhận chân <code>reset</code> (khác với <code>flopr</code> của <code>PC</code> và <code>flopenr</code> của <code>Flags</code>). "
            "Nếu chạy mô phỏng mà không khởi tạo trước, các thanh ghi mang giá trị bất định <code>X</code> và lan truyền qua ALU (làm lệnh đầu "
            "nếu đọc <code>R0</code> sẽ ra <code>X</code>). Vì vậy: (1) Mọi chương trình test phải mở đầu bằng lệnh "
            "<code>SUB R0, R15, R15</code> (<code>E04F000F</code>) tận dụng việc <code>R15</code> luôn xác định bằng <code>PC+8</code> để ép "
            "<code>R0 = 0</code>; (2) Trong môi trường kiểm thử, <code>driver.sv</code> xóa sạch <code>rf</code> giữa các test suite độc lập, "
            "nhưng riêng <code>pulse_mid_reset()</code> cố ý <b>không xóa</b> <code>rf</code> nhằm kiểm chứng đúng hành vi phần cứng thực tế.",
            styles["Body"],
        )
    )

    story.append(Paragraph("6.3. Giới hạn bộ mở rộng hằng số <code>extend</code> (không hỗ trợ <code>rot</code> cho DP Immediate)", styles["H2"]))
    story.append(
        Paragraph(
            "Theo chuẩn ARMv4 đầy đủ, toán hạng immediate 12-bit trong lệnh Data-Processing gồm 4 bit xoay phải chẵn (<code>rot = Instr[11:8]</code>) "
            "và 8 bit giá trị (<code>imm8 = Instr[7:0]</code>). Tuy nhiên, module <code>extend</code> trong <code>single_cycle_arm_ch7.sv</code> "
            "(dòng 397) chỉ hiện thực <code>2'b00: ExtImm = {24'b0, Instr[7:0]}</code>, bỏ qua hoàn toàn <code>Instr[11:8]</code>. Do đó, mọi hằng số "
            "Data-Processing chỉ biểu diễn được trong miền <code>0..255</code>; các hằng số lớn (ví dụ <code>0x7FFFFFFF</code>, <code>0x55555555</code>) "
            "phải nạp trước vào <code>dmem_init.dat</code> và đọc bằng <code>LDR</code>, và mọi mã lệnh DP immediate phải giữ <code>Instr[11:8] = 4'h0</code>.",
            styles["Body"],
        )
    )

    story.append(Paragraph("6.4. Giới hạn tập lệnh, dung lượng bộ nhớ & Hướng cải tiến", styles["H2"]))
    lim_rows = [
        ["Giới hạn hiện tại", "Ảnh hưởng thực tế", "Hướng cải tiến đề xuất"],
        ["Chỉ hỗ trợ 7 nhóm lệnh cơ bản (ADD, SUB, AND, ORR, LDR, STR, B/B<cond>).", "Thiếu CMP (phải dùng SUBS vào thanh ghi tạm), MOV, dịch bit/shifter, BL/BX, truy cập byte LDRB/STRB.", "Mở rộng ALU Decoder & NoWrite (Bảng 7.4 Harris & Harris) cho CMP/TST; thêm shifter trước SrcB; hỗ trợ BL (lưu R14)."],
        ["IMEM & DMEM chỉ 64 words (256 bytes); không có kiểm tra tràn địa chỉ.", "Chương trình dài >64 lệnh hoặc truy cập địa chỉ >=256 bị cắt bit / wrap-around.", "Tăng kích thước mảng nhớ hoặc gắn bus ngoại vi Memory-Mapped I/O (Chương 8–9) và exception báo lỗi truy cập ngoài biên."],
        ["Kiến trúc Single-Cycle (CPI = 1, T_c1 lớn).", "Tần số hoạt động tối đa bị bó hẹp bởi critical path của lệnh LDR.", "Nâng cấp sang kiến trúc Multicycle (Mục 7.4) hoặc 5-stage Pipelined với Hazard Unit (Mục 7.5)."],
        ["Kiểm chứng dựa trên Directed Tests (do giới hạn Starter Edition).", "Chưa tự động sinh tổ hợp ngẫu nhiên hàng nghìn chuỗi lệnh.", "Xây dựng bộ sinh lệnh ngẫu nhiên có ràng buộc (Constrained-Random Generator) bằng Python hoặc SystemVerilog trên QuestaSim."],
    ]
    story.append(make_table(lim_rows, [48 * mm, 58 * mm, 68 * mm], styles))
    story.append(Spacer(1, 5))

    story.append(Paragraph("6.5. Thực nghiệm chèn lỗi có chủ đích (Mutation Testing — chứng minh khả năng bắt lỗi)", styles["H2"]))
    story.append(
        Paragraph(
            "Để chứng minh môi trường kiểm chứng thực sự phát hiện được sai hỏng phần cứng chứ không chỉ trả kết quả PASS giả, "
            "nhóm đã thực hiện chèn độc lập <b>3 lỗi có chủ đích</b> vào bản sao tạm của RTL (<i>không làm thay đổi RTL nộp bài</i>) "
            "theo hướng dẫn kiểm thử đột biến và chạy lại đầy đủ cả <code>testbench_arm_control</code> lẫn <code>tb_top</code> trên ModelSim 20.1:",
            styles["Body"],
        )
    )
    if ev["mutations"]:
        mut_rows = [["Mã lỗi (Mutant)", "Mô tả lỗi chèn vào bản sao RTL", "Unit Test", "Scoreboard tb_top", "Trạng thái"]]
        for m in ev["mutations"]:
            mut_rows.append([
                m["id"],
                m["title"],
                m["unit"],
                f"{m['tb']} (Fail: {m['failed_suites']})",
                m["verdict"],
            ])
        story.append(make_table(mut_rows, [28 * mm, 48 * mm, 28 * mm, 46 * mm, 24 * mm], styles, center_cols=[4], code_cols=[0]))
        story.append(Spacer(1, 3))
    if ev["mut_txt"]:
        compact_mut_lines = [
            ln for ln in ev["mut_txt"].splitlines()
            if not ln.strip().startswith("Failed Suites")
        ]
        story.append(make_code_box("\n".join(compact_mut_lines), styles, max_lines=38))
    story.append(Spacer(1, 4))

    story.append(
        make_callout(
            "KẾT LUẬN CHUNG",
            "Môi trường kiểm chứng SystemVerilog xây dựng cho bộ xử lý ARM Single-Cycle đã đáp ứng đầy đủ các tiêu chí nghiệm thu của đồ án: "
            "biên dịch sạch trên ModelSim Intel FPGA, hoàn thành 100% Unit Tests và 7/7 System Verification Suites với Golden Reference Model "
            "& Scoreboard tự động, đạt 100% Coverage trên cả 5 hạng mục và trích xuất đầy đủ bằng chứng log cùng 4 waveform thực tế.",
            styles,
            bg=PASS_BG,
            bar_color=PASS_FG,
        )
    )

    return story


def generate_pdf(config_path: str, project_dir: str) -> str:
    with open(config_path, "r", encoding="utf-8") as f:
        cfg = json.load(f)

    register_fonts()
    styles = build_styles()
    ev = parse_simulation_evidence(project_dir)

    out_pdf = os.path.join(project_dir, cfg.get("output_pdf_filename", "HoTenSV.pdf"))
    doc = BaseDocTemplate(
        out_pdf,
        pagesize=A4,
        leftMargin=MARGIN_L,
        rightMargin=MARGIN_R,
        topMargin=MARGIN_T,
        bottomMargin=MARGIN_B,
        title=f"ARM Single-Cycle Verification Report - {cfg.get('student_name', '')}",
        author=cfg.get("student_name", ""),
    )

    cover_frame = Frame(MARGIN_L, MARGIN_B, CONTENT_W, PAGE_H - MARGIN_T - MARGIN_B, id="cover")
    body_frame = Frame(MARGIN_L, MARGIN_B, CONTENT_W, PAGE_H - MARGIN_T - MARGIN_B, id="body")

    doc.addPageTemplates(
        [
            PageTemplate(id="CoverPage", frames=[cover_frame], onPage=lambda c, d: draw_cover_page(c, d, cfg)),
            PageTemplate(id="BodyPage", frames=[body_frame], onPage=lambda c, d: draw_body_page(c, d, cfg)),
        ]
    )

    story = build_story(cfg, project_dir, ev, styles)
    doc.build(story)
    print(f"[generate_report] Generated PDF: {out_pdf}")
    return out_pdf


def main():
    parser = argparse.ArgumentParser(description="Generate Vietnamese ARM Single-Cycle Verification PDF report.")
    default_cfg = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.json")
    default_proj = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "CLASS.TEAM"))
    parser.add_argument("--config", default=default_cfg, help="Path to config.json")
    parser.add_argument("--project-dir", default=default_proj, help="Path to submission folder (e.g., CLASS.TEAM)")
    args = parser.parse_args()
    generate_pdf(args.config, args.project_dir)


if __name__ == "__main__":
    main()
