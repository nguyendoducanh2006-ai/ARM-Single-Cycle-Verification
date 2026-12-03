#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
Tạo báo cáo đồ án UET: D:\TKS_PROJECT\NguyenDoDucAnh.pdf
Giữ nguyên toàn bộ điểm mạnh từ bản dự thảo của người dùng (thông tin UET,
bố cục 6 chương, phân tích Input-Control-Output, ảnh chụp ModelSim GUI thật,
số liệu Quartus Prime 20.1), đồng thời khắc phục triệt để các điểm yếu:
  - Mục lục tự động phân cấp (multiBuild + TableOfContents), không dính header.
  - Thay 2 sơ đồ ASCII vỡ bằng sơ đồ vector sắc nét (Hình 1.1 & Hình 3.1).
  - Sửa lỗi gãy từ / tách cột ở Bảng 1.2, 2.1, 3.1, 4.2.
  - Khớp chú thích ảnh chụp ModelSim GUI + kèm bảng giá trị Hex từng chu kỳ
    trọng tâm đọc trực tiếp từ waveform_data.csv để giải quyết tình trạng 000...
  - Sửa đồng nhất mô tả test_reset_seq (PC=0x14 đã chạy, PC tiến tới 0x18).
  - Bổ sung chú thích arm 259 registers (Bảng 4.3) và lệnh B . (Bảng 4.1).
  - Bổ sung Mục 5.5 Thực nghiệm Mutation Testing (3/3 KILLED — Slide 34).
"""

import argparse
import csv
import json
import os
import re
from xml.sax.saxutils import escape

from reportlab.graphics.shapes import Drawing, Line, Polygon, Rect, String
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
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
from reportlab.platypus.tableofcontents import TableOfContents


# ---------------------------------------------------------------------------
# Color Palette & Page Geometry
# ---------------------------------------------------------------------------
NAVY = colors.HexColor("#0F2C59")
BLUE = colors.HexColor("#1D5B79")
TEAL = colors.HexColor("#0F766E")
SKY = colors.HexColor("#EEF4FB")
SLATE = colors.HexColor("#334155")
MUTED = colors.HexColor("#64748B")
BORDER = colors.HexColor("#CBD5E1")
ROW_ALT = colors.HexColor("#F8FAFC")
PASS_BG = colors.HexColor("#DCFCE7")
PASS_FG = colors.HexColor("#166534")
WARN_BG = colors.HexColor("#FEF3C7")
WARN_FG = colors.HexColor("#92400E")
CODE_BG = colors.HexColor("#F1F5F9")

PAGE_W, PAGE_H = A4
MARGIN_L = 17 * mm
MARGIN_R = 17 * mm
MARGIN_T = 19 * mm
MARGIN_B = 17 * mm
CONTENT_W = PAGE_W - MARGIN_L - MARGIN_R  # 176 mm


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
    for name, fname in required.items():
        fpath = os.path.join(font_dir, fname)
        if not os.path.isfile(fpath):
            raise FileNotFoundError(f"Missing required font: {fpath}")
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


def build_styles():
    s = {}
    s["CoverSchool"] = ParagraphStyle(
        "CoverSchool", fontName="Arial-Bold", fontSize=11.5, leading=15,
        textColor=NAVY, alignment=TA_CENTER, spaceAfter=2,
    )
    s["CoverCourse"] = ParagraphStyle(
        "CoverCourse", fontName="Arial-Bold", fontSize=10.5, leading=14,
        textColor=BLUE, alignment=TA_CENTER, spaceAfter=12,
    )
    s["CoverTitle"] = ParagraphStyle(
        "CoverTitle", fontName="Arial-Bold", fontSize=17.5, leading=23,
        textColor=NAVY, alignment=TA_CENTER, spaceAfter=6,
    )
    s["CoverSub"] = ParagraphStyle(
        "CoverSub", fontName="Arial-Bold", fontSize=11.2, leading=15.5,
        textColor=BLUE, alignment=TA_CENTER, spaceAfter=10,
    )
    s["H1"] = ParagraphStyle(
        "H1", fontName="Arial-Bold", fontSize=13.5, leading=18,
        textColor=NAVY, spaceBefore=10, spaceAfter=5, keepWithNext=True,
    )
    s["H2"] = ParagraphStyle(
        "H2", fontName="Arial-Bold", fontSize=11.0, leading=15,
        textColor=BLUE, spaceBefore=8, spaceAfter=3.5, keepWithNext=True,
    )
    s["H3"] = ParagraphStyle(
        "H3", fontName="Arial-Bold", fontSize=9.8, leading=13.5,
        textColor=SLATE, spaceBefore=5, spaceAfter=2.5, keepWithNext=True,
    )
    s["Body"] = ParagraphStyle(
        "Body", fontName="Arial", fontSize=9.3, leading=13.6,
        textColor=colors.HexColor("#1E293B"), alignment=TA_JUSTIFY, spaceAfter=4.5,
    )
    s["Bullet"] = ParagraphStyle(
        "Bullet", parent=s["Body"], alignment=TA_LEFT, leftIndent=11, firstLineIndent=-7,
        leading=13.0, spaceAfter=2.4,
    )
    s["TableHeader"] = ParagraphStyle(
        "TableHeader", fontName="Arial-Bold", fontSize=7.9, leading=10.4,
        textColor=colors.white, alignment=TA_LEFT,
    )
    s["TableHeaderCenter"] = ParagraphStyle(
        "TableHeaderCenter", parent=s["TableHeader"], alignment=TA_CENTER,
    )
    s["TableCell"] = ParagraphStyle(
        "TableCell", fontName="Arial", fontSize=7.8, leading=10.6,
        textColor=colors.HexColor("#1E293B"), alignment=TA_LEFT,
    )
    s["TableCellCenter"] = ParagraphStyle(
        "TableCellCenter", parent=s["TableCell"], alignment=TA_CENTER,
    )
    s["TableCode"] = ParagraphStyle(
        "TableCode", fontName="Consolas", fontSize=7.4, leading=10.0,
        textColor=colors.HexColor("#0F172A"), alignment=TA_LEFT,
    )
    s["TableCodeCenter"] = ParagraphStyle(
        "TableCodeCenter", parent=s["TableCode"], alignment=TA_CENTER,
    )
    s["CodeBlock"] = ParagraphStyle(
        "CodeBlock", fontName="Consolas", fontSize=7.3, leading=10.0,
        textColor=colors.HexColor("#0F172A"), alignment=TA_LEFT,
    )
    s["CmdTitle"] = ParagraphStyle(
        "CmdTitle", fontName="Arial", fontSize=8.6, leading=12.0,
        textColor=colors.HexColor("#1E293B"), alignment=TA_LEFT,
    )
    s["CmdHighlight"] = ParagraphStyle(
        "CmdHighlight", fontName="Consolas-Bold", fontSize=8.8, leading=13.0,
        textColor=NAVY, alignment=TA_CENTER,
    )
    s["Caption"] = ParagraphStyle(
        "Caption", fontName="Arial-Italic", fontSize=8.2, leading=11,
        textColor=MUTED, alignment=TA_CENTER, spaceBefore=2, spaceAfter=6,
    )
    s["CalloutTitle"] = ParagraphStyle(
        "CalloutTitle", fontName="Arial-Bold", fontSize=9.2, leading=12.5,
        textColor=NAVY, spaceAfter=2,
    )
    s["CalloutBody"] = ParagraphStyle(
        "CalloutBody", fontName="Arial", fontSize=8.7, leading=12.3,
        textColor=colors.HexColor("#1E293B"), alignment=TA_LEFT,
    )
    s["TOC1"] = ParagraphStyle(
        "TOC1", fontName="Arial-Bold", fontSize=9.5, leading=14,
        textColor=NAVY, leftIndent=0, spaceBefore=3, spaceAfter=1,
    )
    s["TOC2"] = ParagraphStyle(
        "TOC2", fontName="Arial", fontSize=8.8, leading=12.5,
        textColor=SLATE, leftIndent=14, spaceAfter=0.5,
    )
    return s


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def read_text_safe(path: str) -> str:
    if not os.path.isfile(path):
        return ""
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        return f.read()


def add_bullets(story, items, styles):
    for item in items:
        story.append(Paragraph(f"• {item}", styles["Bullet"]))


def make_callout(title: str, body_html: str, styles, bg=SKY, border_col=BLUE):
    content = [
        Paragraph(title, styles["CalloutTitle"]),
        Paragraph(body_html, styles["CalloutBody"]),
    ]
    tbl = Table([[content]], colWidths=[CONTENT_W])
    tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), bg),
        ("LINEBEFORE", (0, 0), (0, -1), 3.0, border_col),
        ("BOX", (0, 0), (-1, -1), 0.5, BORDER),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING", (0, 0), (-1, -1), 9),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
    ]))
    return tbl


def make_code_box(text: str, styles, max_lines=None):
    lines = text.splitlines()
    if max_lines is not None and len(lines) > max_lines:
        lines = lines[:max_lines] + ["..."]
    formatted = "<br/>".join(escape(ln).replace(" ", "&nbsp;") for ln in lines)
    tbl = Table([[Paragraph(formatted, styles["CodeBlock"])]], colWidths=[CONTENT_W])
    tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), CODE_BG),
        ("BOX", (0, 0), (-1, -1), 0.5, BORDER),
        ("LINEBEFORE", (0, 0), (0, -1), 2.5, SLATE),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
    ]))
    return tbl


def make_command_card(step_title_html: str, cmd_lines, styles):
    cmd_html = "<br/>".join(escape(ln) for ln in cmd_lines)
    tbl = Table(
        [
            [Paragraph(step_title_html, styles["CmdTitle"])],
            [Paragraph(cmd_html, styles["CmdHighlight"])],
        ],
        colWidths=[CONTENT_W],
    )
    tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), ROW_ALT),
        ("BACKGROUND", (0, 1), (-1, 1), colors.HexColor("#E0F2FE")),
        ("BOX", (0, 0), (-1, -1), 0.6, colors.HexColor("#93C5FD")),
        ("LINEBELOW", (0, 0), (-1, 0), 0.5, BORDER),
        ("LINEBEFORE", (0, 0), (0, -1), 3.0, BLUE),
        ("ALIGN", (0, 1), (-1, 1), "CENTER"),
        ("TOPPADDING", (0, 0), (-1, 0), 4),
        ("BOTTOMPADDING", (0, 0), (-1, 0), 4),
        ("TOPPADDING", (0, 1), (-1, 1), 5),
        ("BOTTOMPADDING", (0, 1), (-1, 1), 5.5),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
    ]))
    return tbl


def make_table(headers, rows, col_widths, styles, center_cols=None, code_cols=None, compact=False):
    center_cols = set(center_cols or [])
    code_cols = set(code_cols or [])
    if compact:
        h_left = ParagraphStyle("THCompact", parent=styles["TableHeader"], fontSize=6.8, leading=9.0)
        h_cent = ParagraphStyle("THCompactC", parent=styles["TableHeaderCenter"], fontSize=6.8, leading=9.0)
        c_left = ParagraphStyle("TCCompact", parent=styles["TableCell"], fontSize=7.2, leading=9.6)
        c_cent = ParagraphStyle("TCCompactC", parent=styles["TableCellCenter"], fontSize=7.2, leading=9.6)
        k_left = ParagraphStyle("TKCompact", parent=styles["TableCode"], fontSize=6.9, leading=9.4)
        k_cent = ParagraphStyle("TKCompactC", parent=styles["TableCodeCenter"], fontSize=6.9, leading=9.4)
    else:
        h_left, h_cent = styles["TableHeader"], styles["TableHeaderCenter"]
        c_left, c_cent = styles["TableCell"], styles["TableCellCenter"]
        k_left, k_cent = styles["TableCode"], styles["TableCodeCenter"]

    hdr_row = [
        Paragraph(h, h_cent if idx in center_cols else h_left)
        for idx, h in enumerate(headers)
    ]
    data = [hdr_row]
    for r in rows:
        row_cells = []
        for idx, val in enumerate(r):
            if idx in code_cols:
                st = k_cent if idx in center_cols else k_left
            else:
                st = c_cent if idx in center_cols else c_left
            row_cells.append(Paragraph(val, st))
        data.append(row_cells)

    pad = 2.2 if compact else 4.0
    tbl = Table(data, colWidths=col_widths, repeatRows=1)
    tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("GRID", (0, 0), (-1, -1), 0.45, BORDER),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, ROW_ALT]),
        ("TOPPADDING", (0, 0), (-1, -1), 3.0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3.0),
        ("LEFTPADDING", (0, 0), (-1, -1), pad),
        ("RIGHTPADDING", (0, 0), (-1, -1), pad),
    ]))
    return tbl


def scaled_image(img_path: str, max_w: float, max_h: float) -> Image:
    ir = ImageReader(img_path)
    iw, ih = ir.getSize()
    scale = min(max_w / iw, max_h / ih)
    return Image(img_path, width=iw * scale, height=ih * scale)


# ---------------------------------------------------------------------------
# Vector Diagrams (Replacing broken ASCII boxes)
# ---------------------------------------------------------------------------
def _arrow_h(d: Drawing, x1: float, y: float, x2: float, col=SLATE, lw=1.0):
    d.add(Line(x1, y, x2, y, strokeColor=col, strokeWidth=lw))
    s = 3.5 if x2 > x1 else -3.5
    d.add(Polygon([x2, y, x2 - s, y + 2.2, x2 - s, y - 2.2], fillColor=col, strokeColor=col, strokeWidth=0.2))


def _arrow_v(d: Drawing, x: float, y1: float, y2: float, col=SLATE, lw=1.0):
    d.add(Line(x, y1, x, y2, strokeColor=col, strokeWidth=lw))
    s = 3.5 if y2 > y1 else -3.5
    d.add(Polygon([x, y2, x - 2.2, y2 - s, x + 2.2, y2 - s], fillColor=col, strokeColor=col, strokeWidth=0.2))


def _box(d: Drawing, x: float, y: float, w: float, h: float, title: str, sub: str = "",
         fill=colors.HexColor("#EFF6FF"), stroke=NAVY, title_col=NAVY):
    d.add(Rect(x, y, w, h, rx=3, ry=3, fillColor=fill, strokeColor=stroke, strokeWidth=1.0))
    if sub:
        d.add(String(x + w / 2, y + h * 0.58, title, fontName="Arial-Bold", fontSize=7.4,
                     fillColor=title_col, textAnchor="middle"))
        d.add(String(x + w / 2, y + h * 0.24, sub, fontName="Consolas", fontSize=6.2,
                     fillColor=SLATE, textAnchor="middle"))
    else:
        d.add(String(x + w / 2, y + h / 2 - 2.5, title, fontName="Arial-Bold", fontSize=7.4,
                     fillColor=title_col, textAnchor="middle"))


def draw_top_architecture() -> Drawing:
    W, H = 496, 178
    d = Drawing(W, H)
    d.add(Rect(2, 2, W - 4, H - 4, rx=4, ry=4, fillColor=colors.HexColor("#FAFCFF"),
               strokeColor=BORDER, strokeWidth=0.8))
    d.add(String(12, H - 14, "TOP MODULE: top (top.sv) — Giao tiếp giữa CPU ARM và Bộ nhớ ngoài",
                 fontName="Arial-Bold", fontSize=8.3, fillColor=NAVY))

    # Inputs on left
    d.add(String(12, 118, "clk", fontName="Consolas-Bold", fontSize=6.5, fillColor=NAVY))
    d.add(String(12, 98, "reset", fontName="Consolas-Bold", fontSize=6.5, fillColor=NAVY))
    _arrow_h(d, 38, 120, 62)
    _arrow_h(d, 38, 100, 62)

    # Outer ARM box
    d.add(Rect(62, 60, 212, 92, rx=4, ry=4, fillColor=colors.HexColor("#EFF6FF"),
               strokeColor=NAVY, strokeWidth=1.2))
    d.add(String(168, 140, "arm (single_cycle_arm_ch7.sv)", fontName="Arial-Bold",
                 fontSize=7.6, fillColor=NAVY, textAnchor="middle"))

    _box(d, 74, 72, 82, 58, "controller", "decoder + condlogic",
         fill=colors.HexColor("#ECFDF5"), stroke=TEAL, title_col=TEAL)
    _box(d, 178, 72, 84, 58, "datapath", "PC, RF, ALU, Extend",
         fill=colors.HexColor("#DBEAFE"), stroke=NAVY)
    _arrow_h(d, 156, 108, 178, col=TEAL)
    d.add(String(167, 113, "Ctrl", fontName="Consolas", fontSize=5.8, fillColor=TEAL, textAnchor="middle"))
    _arrow_h(d, 178, 86, 156, col=NAVY)
    d.add(String(167, 78, "Flags", fontName="Consolas", fontSize=5.8, fillColor=NAVY, textAnchor="middle"))

    # IMEM and DMEM on right
    _box(d, 326, 108, 92, 44, "imem (imem.sv)", "64x32 ROM (memfile.dat)",
         fill=colors.HexColor("#E0F2FE"), stroke=BLUE)
    _box(d, 326, 40, 92, 54, "dmem (dmem.sv)", "64x32 RAM (sync write)",
         fill=colors.HexColor("#E0F2FE"), stroke=BLUE)

    # Connections ARM <-> IMEM
    _arrow_h(d, 274, 136, 326, col=NAVY)
    d.add(String(300, 140, "PC[31:0]", fontName="Consolas", fontSize=5.9, fillColor=NAVY, textAnchor="middle"))
    _arrow_h(d, 326, 118, 274, col=BLUE)
    d.add(String(300, 122, "Instr[31:0]", fontName="Consolas", fontSize=5.9, fillColor=BLUE, textAnchor="middle"))

    # Connections ARM <-> DMEM
    _arrow_h(d, 274, 82, 326, col=NAVY)
    d.add(String(300, 86, "DataAdr", fontName="Consolas", fontSize=5.8, fillColor=NAVY, textAnchor="middle"))
    _arrow_h(d, 274, 68, 326, col=SLATE)
    d.add(String(300, 72, "WriteData", fontName="Consolas", fontSize=5.8, fillColor=SLATE, textAnchor="middle"))
    _arrow_h(d, 326, 48, 274, col=TEAL)
    d.add(String(300, 52, "ReadData", fontName="Consolas", fontSize=5.8, fillColor=TEAL, textAnchor="middle"))

    # MemWrite wire to DMEM & Top outputs
    d.add(Line(218, 60, 218, 22, strokeColor=TEAL, strokeWidth=1.0))
    d.add(Line(218, 22, 372, 22, strokeColor=TEAL, strokeWidth=1.0))
    _arrow_v(d, 372, 22, 40, col=TEAL)
    _arrow_h(d, 372, 22, 434, col=TEAL)

    # Top-level external observation outputs
    _arrow_h(d, 418, 82, 434, col=NAVY)
    _arrow_h(d, 418, 68, 434, col=SLATE)
    d.add(String(438, 80, "DataAdr[31:0]", fontName="Consolas", fontSize=6.0, fillColor=NAVY))
    d.add(String(438, 66, "WriteData[31:0]", fontName="Consolas", fontSize=6.0, fillColor=SLATE))
    d.add(String(438, 20, "MemWrite", fontName="Consolas", fontSize=6.0, fillColor=TEAL))
    return d


def draw_tb_architecture() -> Drawing:
    W, H = 496, 178
    d = Drawing(W, H)
    d.add(Rect(2, 2, W - 4, H - 4, rx=4, ry=4, fillColor=colors.HexColor("#FAFCFF"),
               strokeColor=BORDER, strokeWidth=0.8))
    d.add(String(12, H - 14, "KIẾN TRÚC MÔI TRƯỜNG KIỂM CHỨNG PHÂN TẦNG (tb_top.sv)",
                 fontName="Arial-Bold", fontSize=8.3, fillColor=NAVY))

    _box(d, 14, 96, 86, 48, "Test Suites (7)", "tests/<suite>/*.dat",
         fill=colors.HexColor("#F1F5F9"), stroke=SLATE)
    _box(d, 14, 24, 86, 48, "driver.sv", "100MHz, reset, loader",
         fill=colors.HexColor("#DBEAFE"), stroke=NAVY)
    _arrow_v(d, 57, 96, 72)

    _box(d, 134, 96, 102, 50, "DUT: top (top.sv)", "arm + imem + dmem",
         fill=colors.HexColor("#E0F2FE"), stroke=BLUE)
    _box(d, 134, 24, 102, 48, "reference_model.sv", "Golden ISA (PC,RF,DMEM)",
         fill=colors.HexColor("#ECFDF5"), stroke=TEAL, title_col=TEAL)

    # Driver -> DUT & RefModel
    d.add(Line(100, 56, 116, 56, strokeColor=NAVY, strokeWidth=1.0))
    d.add(Line(116, 56, 116, 120, strokeColor=NAVY, strokeWidth=1.0))
    _arrow_h(d, 116, 120, 134, col=NAVY)
    _arrow_h(d, 100, 40, 134, col=TEAL)
    d.add(String(117, 126, "clk, rst", fontName="Consolas", fontSize=5.6, fillColor=NAVY, textAnchor="middle"))

    # Monitor
    _box(d, 266, 96, 98, 50, "monitor.sv", "Sample @negedge + CSV",
         fill=colors.HexColor("#FEF3C7"), stroke=WARN_FG, title_col=WARN_FG)
    _arrow_h(d, 236, 121, 266)
    d.add(String(251, 126, "19 sigs", fontName="Consolas", fontSize=5.5, fillColor=SLATE, textAnchor="middle"))

    # Scoreboard & Coverage
    _box(d, 392, 92, 90, 56, "scoreboard.sv", "Pre + Post + EndTest ===",
         fill=colors.HexColor("#DCFCE7"), stroke=PASS_FG, title_col=PASS_FG)
    _box(d, 392, 24, 90, 48, "coverage.sv", "33 items -> .txt (100%)",
         fill=colors.HexColor("#F0FDF4"), stroke=TEAL, title_col=TEAL)

    _arrow_h(d, 364, 126, 392)
    # Monitor -> Coverage
    d.add(Line(315, 96, 315, 56, strokeColor=WARN_FG, strokeWidth=0.9))
    _arrow_h(d, 315, 56, 392, col=WARN_FG)
    # RefModel -> Scoreboard
    d.add(Line(236, 40, 376, 40, strokeColor=TEAL, strokeWidth=1.0))
    d.add(Line(376, 40, 376, 106, strokeColor=TEAL, strokeWidth=1.0))
    _arrow_h(d, 376, 106, 392, col=TEAL)
    d.add(String(348, 32, "exp_*", fontName="Consolas", fontSize=5.7, fillColor=TEAL, textAnchor="middle"))

    # Output artifacts
    d.add(String(266, 12, "-> waveform_data.csv (174 chu kỳ)", fontName="Consolas", fontSize=5.8, fillColor=WARN_FG))
    d.add(String(392, 155, "-> simulation.log", fontName="Consolas", fontSize=5.8, fillColor=PASS_FG))
    return d


# ---------------------------------------------------------------------------
# Parse Live Evidence from CLASS.TEAM/testbench/results/
# ---------------------------------------------------------------------------
def load_evidence(project_dir: str):
    res_dir = os.path.join(project_dir, "testbench", "results")
    transcript = read_text_safe(os.path.join(res_dir, "simulation_transcript.txt"))
    cov_txt = read_text_safe(os.path.join(res_dir, "coverage_summary.txt"))
    mut_txt = read_text_safe(os.path.join(res_dir, "mutation_test_summary.txt"))
    csv_path = os.path.join(res_dir, "waveform_data.csv")

    csv_by_test = {}
    if os.path.isfile(csv_path):
        with open(csv_path, "r", encoding="utf-8", errors="replace") as f:
            for row in csv.DictReader(f):
                tname = row.get("test_name", "").strip()
                if tname:
                    csv_by_test.setdefault(tname, []).append(row)

    mutations = []
    cur = None
    for ln in mut_txt.splitlines():
        s = ln.strip()
        m_hdr = re.match(r"^\[(M\d+_[A-Z0-9_]+)\]\s*(.+)$", s)
        if m_hdr:
            if cur:
                mutations.append(cur)
            cur = {"id": m_hdr.group(1), "title": m_hdr.group(2).strip(), "unit": "", "tb": "", "verdict": ""}
            continue
        if cur:
            if s.startswith("Unit Test"):
                cur["unit"] = s.split(":", 1)[1].strip()
            elif s.startswith("Full CPU tb_top"):
                cur["tb"] = s.split(":", 1)[1].strip()
            elif s.startswith("Verdict"):
                cur["verdict"] = s.split(":", 1)[1].strip()
    if cur:
        mutations.append(cur)

    return {
        "transcript": transcript,
        "cov_txt": cov_txt,
        "mut_txt": mut_txt,
        "mutations": mutations,
        "csv_by_test": csv_by_test,
    }


def build_key_cycle_table(rows, pick_indices, styles):
    """Build compact readable 32-bit hex trace table below a ModelSim GUI screenshot."""
    table_rows = []
    for idx in pick_indices:
        if idx < 0 or idx >= len(rows):
            continue
        r = rows[idx]
        ctrl_str = f"R={r['regwrite']} M={r['memwrite']} P={r['pcsrc']}"
        table_rows.append([
            f"c{r['cycle']}",
            f"{r['time_ns']}ns",
            "0x" + r["pc_hex"].upper(),
            r["instr_hex"].upper(),
            r["mnemonic"] if r["reset"] == "0" else "RESET",
            "0x" + r["aluresult_hex"].upper(),
            r["cpsr_flags_bin"],
            ctrl_str,
        ])
    return make_table(
        ["Cyc", "t", "PC", "Instr (Hex)", "Lệnh", "ALUResult / Addr", "Flags", "RegW/MemW/PCS"],
        table_rows,
        [10 * mm, 13 * mm, 21 * mm, 21 * mm, 16 * mm, 28 * mm, 13 * mm, CONTENT_W - 122 * mm],
        styles,
        center_cols=[0, 1, 4, 6, 7],
        code_cols=[0, 1, 2, 3, 5, 6, 7],
    )


# ---------------------------------------------------------------------------
# DocTemplate with Automatic TOC Hooks
# ---------------------------------------------------------------------------
class UETDocTemplate(BaseDocTemplate):
    def afterFlowable(self, flowable):
        if isinstance(flowable, Paragraph):
            text = flowable.getPlainText()
            style_name = flowable.style.name
            if style_name == "H1":
                self.notify("TOCEntry", (0, text, self.page))
            elif style_name == "H2":
                self.notify("TOCEntry", (1, text, self.page))


def draw_cover_page(canvas, doc, cfg):
    canvas.saveState()
    canvas.setStrokeColor(NAVY)
    canvas.setLineWidth(1.5)
    canvas.rect(12 * mm, 12 * mm, PAGE_W - 24 * mm, PAGE_H - 24 * mm)
    canvas.setStrokeColor(BLUE)
    canvas.setLineWidth(0.6)
    canvas.rect(14 * mm, 14 * mm, PAGE_W - 28 * mm, PAGE_H - 28 * mm)
    canvas.setFont("Arial-Italic", 8.0)
    canvas.setFillColor(MUTED)
    folder_name = cfg.get("folder_name", "ELT3103_5_TEAM12")
    canvas.drawCentredString(PAGE_W / 2, 16.5 * mm,
                             f"Báo cáo Kiểm chứng Thiết kế – Gói nộp bài {folder_name}")
    canvas.restoreState()


def draw_body_page(canvas, doc, cfg):
    canvas.saveState()
    canvas.setStrokeColor(BORDER)
    canvas.setLineWidth(0.5)
    canvas.line(MARGIN_L, PAGE_H - 13 * mm, PAGE_W - MARGIN_R, PAGE_H - 13 * mm)
    canvas.line(MARGIN_L, 12 * mm, PAGE_W - MARGIN_R, 12 * mm)
    canvas.setFont("Arial-Italic", 8.0)
    canvas.setFillColor(MUTED)
    canvas.drawString(MARGIN_L, PAGE_H - 11.2 * mm, "Báo cáo Kiểm chứng ARM Single-Cycle (ELT3103 5)")
    canvas.drawRightString(
        PAGE_W - MARGIN_R,
        PAGE_H - 11.2 * mm,
        f"{cfg.get('student_name', 'Nguyễn Đỗ Đức Anh')} ({cfg.get('student_id', '24020383')})",
    )
    canvas.drawString(MARGIN_L, 8.2 * mm, cfg.get("university", "Trường Đại học Công nghệ – ĐHQGHN (UET)"))
    canvas.drawRightString(PAGE_W - MARGIN_R, 8.2 * mm, f"Trang {doc.page}")
    canvas.restoreState()


# ---------------------------------------------------------------------------
# Main Story Builder
# ---------------------------------------------------------------------------
def build_report(config_path: str = "", project_dir: str = "", out_pdf: str = ""):
    register_fonts()
    styles = build_styles()

    script_dir = os.path.dirname(os.path.abspath(__file__))
    root_dir = os.path.abspath(os.path.join(script_dir, ".."))
    if not config_path:
        config_path = os.path.join(script_dir, "config.json")
    with open(config_path, "r", encoding="utf-8") as f:
        cfg = json.load(f)

    folder_name = cfg.get("folder_name", "ELT3103_5_TEAM12")
    if not project_dir:
        project_dir = os.path.join(root_dir, folder_name)
    gui_wave_dir = os.path.join(script_dir, "modelsim_gui_waves")
    if not out_pdf:
        out_pdf = os.path.join(root_dir, cfg.get("output_pdf_filename", "NguyenDoDucAnh.pdf"))

    student_name = cfg.get("student_name", "Nguyễn Đỗ Đức Anh")
    student_id = cfg.get("student_id", "24020383")
    instructor = cfg.get("instructor", "TS. Vũ Quốc Tuấn")
    course = cfg.get("course", "Thiết kế số và Vi xử lý (ELT3103 5)")
    university = cfg.get("university", "Trường Đại học Công nghệ – ĐHQGHN (UET)")

    ev = load_evidence(project_dir)

    doc = UETDocTemplate(
        out_pdf,
        pagesize=A4,
        leftMargin=MARGIN_L,
        rightMargin=MARGIN_R,
        topMargin=MARGIN_T,
        bottomMargin=MARGIN_B,
        title=f"Báo cáo Đồ án Thiết kế số và Vi xử lý - {student_name} ({student_id})",
        author=student_name,
    )
    frame_cover = Frame(MARGIN_L, MARGIN_B, CONTENT_W, PAGE_H - MARGIN_T - MARGIN_B, id="cover")
    frame_body = Frame(MARGIN_L, MARGIN_B, CONTENT_W, PAGE_H - MARGIN_T - MARGIN_B, id="body")
    doc.addPageTemplates([
        PageTemplate(id="Cover", frames=[frame_cover], onPage=lambda c, d: draw_cover_page(c, d, cfg)),
        PageTemplate(id="Body", frames=[frame_body], onPage=lambda c, d: draw_body_page(c, d, cfg)),
    ])

    story = []

    # ==================== TRANG BÌA ====================
    story.append(Spacer(1, 10 * mm))
    story.append(Paragraph("ĐẠI HỌC QUỐC GIA HÀ NỘI<br/>TRƯỜNG ĐẠI HỌC CÔNG NGHỆ", styles["CoverSchool"]))
    story.append(Paragraph(f"HỌC PHẦN: {escape(course.upper())}", styles["CoverCourse"]))
    story.append(Spacer(1, 8 * mm))
    story.append(Paragraph(
        "BÁO CÁO ĐỒ ÁN HỌC PHẦN<br/>THIẾT KẾ MÔI TRƯỜNG KIỂM CHỨNG (DESIGN VERIFICATION)",
        styles["CoverTitle"],
    ))
    story.append(Paragraph(
        "BỘ XỬ LÝ ARM SINGLE-CYCLE 7 LỆNH CƠ BẢN<br/>"
        "<font size='9.5'>SystemVerilog Verification Environment • Golden Reference Model &amp; Scoreboard<br/>"
        "ModelSim Intel FPGA Edition 2020.1 (tương thích 10.5b)</font>",
        styles["CoverSub"],
    ))
    story.append(Spacer(1, 8 * mm))

    cover_rows = [
        ["Trường / Khoa", escape(university)],
        ["Học phần", escape(course)],
        ["Giảng viên hướng dẫn", escape(instructor)],
        ["Sinh viên thực hiện", escape(student_name)],
        ["Mã số sinh viên", escape(student_id)],
        ["Công cụ mô phỏng", "ModelSim Intel FPGA Edition 2020.1 &amp; Intel Quartus Prime 20.1 Lite"],
        ["Tài liệu nền tảng", "Harris & Harris – Digital Design and Computer Architecture (ARM Ed.), Ch. 5–7"],
    ]
    story.append(make_table(["Thông tin đồ án", "Chi tiết"], cover_rows, [54 * mm, CONTENT_W - 54 * mm], styles))
    story.append(Spacer(1, 8 * mm))

    story.append(make_callout(
        "TÓM TẮT KẾT QUẢ KIỂM CHỨNG THỰC TẾ",
        "• <b>Unit Tests (testbench_arm_control.sv):</b> PASS = 120, FAIL = 0 | Full CPU Textbook (MEM[100]=7): <b>PASS</b><br/>"
        "• <b>System Suites (tb_top.sv):</b> 7/7 bộ test PASSED (170 active + 4 reset cycles) | <b>2.238 / 2.238 checks (FAIL = 0)</b><br/>"
        "• <b>Functional Coverage (coverage_summary.txt):</b> 33/33 tiêu chí đạt <b>[MET] (100.0%)</b> trên 5 hạng mục<br/>"
        "• <b>Mutation Testing (Slide 34):</b> 3/3 lỗi đột biến chèn thử bị bắt <b>KILLED (100.0%)</b>",
        styles, bg=PASS_BG, border_col=PASS_FG,
    ))

    story.append(NextPageTemplate("Body"))
    story.append(PageBreak())

    # ==================== MỤC LỤC ====================
    story.append(Paragraph("MỤC LỤC", ParagraphStyle(
        "TOCHead", fontName="Arial-Bold", fontSize=14, leading=18, textColor=NAVY, alignment=TA_CENTER, spaceAfter=8
    )))
    toc = TableOfContents()
    toc.levelStyles = [styles["TOC1"], styles["TOC2"]]
    toc.dotsMinLevel = 0
    story.append(toc)
    story.append(PageBreak())

    # ==================== TÓM TẮT ====================
    story.append(Paragraph("TÓM TẮT (EXECUTIVE SUMMARY)", styles["H1"]))
    add_bullets(story, [
        "<b>Mục tiêu &amp; DUT:</b> Bộ xử lý <b>ARMv4 Single-Cycle 32-bit</b> hỗ trợ 7 lệnh cơ bản "
        "(<code>ADD, SUB, AND, ORR, LDR, STR, B/BEQ</code>) theo giáo trình <i>Harris &amp; Harris</i> (Chương 5–7).",
        "<b>Công cụ thực hiện:</b> Mô phỏng RTL và kiểm chứng tự động trên <b>ModelSim Intel FPGA 2020.1</b> (tương thích 10.5b).",
        "<b>Unit Verification (<code>testbench_arm_control.sv</code>):</b> Kiểm chứng độc lập <code>decoder</code>, "
        "<code>condcheck</code> (15 mã Cond), <code>controller</code> và chương trình giáo trình (<code>memfile.dat</code>, "
        "<code>MEM[100]=7</code>) → đạt <b>120/120 PASS (FAIL = 0)</b>.",
        "<b>System Verification (<code>tb_top.sv</code>):</b> Môi trường 5 khối SystemVerilog thuần "
        "(<code>Driver – Monitor – Golden Reference Model – Scoreboard – Coverage Tracker</code>) chạy 7 bộ test → "
        "biên dịch sạch <b>0 Errors, 0 Warnings</b>, đạt <b>7/7 Suites PASSED</b> (170 active + 4 reset cycles) "
        "và <b>2.238/2.238 checks (FAIL = 0)</b>.",
        "<b>Coverage &amp; Mutation Testing:</b> Functional Coverage đạt <b>33/33 [MET] (100.0%)</b>; "
        "Mutation Testing đạt <b>3/3 KILLED (100.0%)</b>.",
    ], styles)

    # ==================== CHƯƠNG 1 ====================
    story.append(Paragraph("CHƯƠNG 1: GIỚI THIỆU, CƠ SỞ LÝ THUYẾT VÀ KIẾN TRÚC DUT", styles["H1"]))

    story.append(Paragraph("1.1. Đặt vấn đề và mục tiêu", styles["H2"]))
    add_bullets(story, [
        "<b>Bối cảnh kiểm chứng CPU:</b> Xác minh bộ vi xử lý phức tạp hơn mạch tổ hợp/FSM đơn lẻ do hành vi mỗi chu kỳ "
        "phụ thuộc đồng thời vào mã lệnh 32-bit và trạng thái kiến trúc nội tại.",
        "<b>Trạng thái cần đối chiếu:</b> Tập thanh ghi (<code>R0..R14</code>), thanh ghi cờ (<code>Flags = {N, Z, C, V}</code>), "
        "bộ đếm chương trình (<code>PC</code>) và bộ nhớ dữ liệu (<code>DMEM</code>).",
        "<b>Phân tích lý thuyết:</b> Hệ thống hóa Chương 5–7 Harris &amp; Harris, đặc tả 7 lệnh cơ bản, Datapath, Controller và bộ nhớ.",
        "<b>Luồng Input–Control–Output:</b> Chi tiết hóa xử lý cho các nhóm lệnh Data-Processing, Memory và Branch/Conditional Execution.",
        "<b>Kế hoạch kiểm thử:</b> Lập Verification Plan truy vết đầy đủ từ đặc tả tập lệnh tới Unit Tests, 7 System Suites và 33 tiêu chí Coverage.",
        "<b>Kiểm chứng tự động:</b> Xây dựng testbench phân tầng SystemVerilog thuần tự động qua <code>run.do</code>, đối chiếu log, waveform và Mutation Testing.",
        "<b>Đánh giá &amp; cải tiến:</b> Tổng kết các phát hiện kỹ thuật trong RTL, giới hạn hiện tại và đề xuất hướng mở rộng kiến trúc.",
    ], styles)

    story.append(Paragraph("1.2. Cơ sở lý thuyết nền tảng (Chương 5, 6, 7 Harris &amp; Harris)", styles["H2"]))
    story.append(make_table(
        ["Chủ đề (Ch. 5)", "Nguyên lý cốt lõi giáo trình", "Ánh xạ sang RTL DUT", "Mục tiêu kiểm chứng"],
        [
            ["Arithmetic Circuits (5.2)", "Half/Full Adder, cộng/trừ bù 2 (A + ~B + 1), ALU tạo cờ N, Z, C, V.",
             "alu, adder (pc_add4, pc_add8) trong single_cycle_arm_ch7.sv.",
             "Cộng/trừ số dương, âm, tràn có dấu V=1 (0x7FFFFFFF+1), nhớ C=1 (0xFFFFFFFF+1), Z=1 khi A-A=0."],
            ["Sequential Blocks (5.4)", "D Flip-Flop, thanh ghi cạnh lên có Enable và Reset bất đồng bộ.",
             "flopr #(32) cho PC; flopenr #(2) cho flagreg_hi (N,Z) &amp; flagreg_lo (C,V).",
             "PC và Flags reset về 0 khi reset=1; cập nhật tại posedge clk; giữ nguyên khi CondEx=0 hoặc S=0."],
            ["Memory Arrays (5.5)", "Mảng nhớ 2D, đọc bất đồng bộ (tổ hợp), ghi đồng bộ posedge khi we=1.",
             "regfile (15x32 + R15=PC+8), imem (64x32), dmem (64x32).",
             "Đọc/ghi đúng địa chỉ word a[31:2], ghi đè (overwrite), đọc lại sau ghi (RAW), R15 luôn trả PC+8."],
            ["Logic Arrays (5.6)", "Mảng AND/OR hiện thực hàm tổ hợp nhiều đầu ra từ bảng chân lý.",
             "decoder (Main + ALU + PC Logic) và condcheck.",
             "Kiểm tra bảng chân lý giải mã (Op, Funct, Rd -> controls, ALUControl, FlagW) và 15 mã Cond."],
        ],
        [30 * mm, 44 * mm, 44 * mm, CONTENT_W - 118 * mm], styles,
    ))
    story.append(Paragraph("<i>Bảng 1.1: Ánh xạ lý thuyết Chương 5 Harris &amp; Harris sang RTL DUT và mục tiêu kiểm chứng.</i>", styles["Caption"]))

    story.append(make_table(
        ["Định dạng lệnh", "Cond [31:28]", "Op [27:26]", "Các trường chính", "Chế độ địa chỉ (Addressing Mode)"],
        [
            ["Data-Processing", "Cond (4-bit)", "2'b00", "I=[25], cmd=[24:21], S=[20], Rn=[19:16], Rd=[15:12], Src2=[11:0]",
             "Register (I=0: Rm=[3:0]) hoặc Immediate (I=1: zero-extend Instr[7:0])."],
            ["Memory (LDR/STR)", "Cond (4-bit)", "2'b01", "P=1,U=1,B=0,W=0, L=[20] (1=LDR, 0=STR), Rn, Rd, imm12=[11:0]",
             "Base + Unsigned Offset: EA = RF[Rn] + ZeroExt(Instr[11:0])."],
            ["Branch (B / B&lt;cond&gt;)", "Cond (4-bit)", "2'b10", "Funct[5:4]=2'b10 (L=0), imm24=Instr[23:0] (signed word offset)",
             "PC-relative: Target = (PC + 8) + SignExt({Instr[23:0], 2'b00})."],
        ],
        [30 * mm, 21 * mm, 18 * mm, 52 * mm, CONTENT_W - 121 * mm], styles, center_cols=[2], code_cols=[1, 2],
    ))
    story.append(Paragraph("<i>Bảng 1.2: Chuẩn mã hóa lệnh ARM 32-bit (Chương 6 Harris &amp; Harris).</i>", styles["Caption"]))

    story.append(make_callout(
        "Chu kỳ tới hạn (Critical Path – Phương trình 7.3, Harris &amp; Harris tr. 404)",
        "• <b>Đường trễ dài nhất (LDR):</b> Đi qua cả bộ nhớ lệnh (IMEM) lẫn bộ nhớ dữ liệu (DMEM).<br/>"
        "• <b>Công thức:</b> <font name='Consolas'>T_c1 = t_pcq(PC) + 2·t_mem(IMEM+DMEM) + t_dec + t_RFread + t_ALU + 2·t_mux + t_RFsetup</font><br/>"
        "• <b>Quy ước lấy mẫu RTL:</b> Chu kỳ 10 ns (100 MHz); lấy mẫu tổ hợp tại <code>negedge clk + 1ns</code> trước cạnh lên chốt trạng thái.",
        styles,
    ))
    story.append(Spacer(1, 3 * mm))

    story.append(Paragraph("1.3. Tổng quan kiến trúc phần cứng (DUT) và Phân loại tín hiệu", styles["H2"]))
    rtl_img = os.path.join(gui_wave_dir, "quartus_rtl_viewer.png")
    if os.path.isfile(rtl_img):
        story.append(KeepTogether([
            scaled_image(rtl_img, CONTENT_W, 95 * mm),
            Paragraph("<i>Hình 1.1: Sơ đồ khối phần cứng RTL Viewer của module đỉnh top = arm + imem + dmem.</i>", styles["Caption"]),
        ]))
    else:
        story.append(KeepTogether([
            draw_top_architecture(),
            Paragraph("<i>Hình 1.1: Sơ đồ phân cấp và kết nối module đỉnh top = arm + imem + dmem.</i>", styles["Caption"]),
        ]))

    story.append(make_table(
        ["File / Module", "Vai trò chức năng", "Giao diện chính &amp; Ghi chú kỹ thuật"],
        [
            ["top.sv (top)", "Module đỉnh kết nối CPU với IMEM và DMEM.", "Inputs: clk, reset; Outputs: WriteData[31:0], DataAdr[31:0], MemWrite."],
            ["imem.sv (imem)", "Bộ nhớ lệnh 64 x 32-bit, nạp từ memfile.dat.", "Đọc tổ hợp: rd = RAM[a[31:2]]. Địa chỉ hợp lệ 0x00..0xFC."],
            ["dmem.sv (dmem)", "Bộ nhớ dữ liệu 64 x 32-bit (Example 7.14).", "Đọc tổ hợp rd = RAM[a[31:2]]; ghi đồng bộ posedge clk khi we=1."],
            ["single_cycle_arm_ch7.sv (arm)", "Lõi CPU gồm controller và datapath.", "Kết nối Control Unit (Instr[31:12], ALUFlags) với Datapath."],
            ["controller -> decoder", "Giải mã tổ hợp Op, Funct, Rd -> tín hiệu điều khiển.", "Main Decoder (controls[9:0]), ALU Decoder, PC Logic (PCS)."],
            ["controller -> condlogic", "Lưu cờ {N,Z,C,V} và kiểm tra 15 mã Cond.", "Chặn RegWrite, MemWrite, PCSrc, FlagWrite khi CondEx=0."],
            ["datapath (rf, alu, extend)", "Đường dữ liệu 32-bit tính toán &amp; chọn PCNext.", "R15 đọc PCPlus8 = PC+8; regfile rf[0:14] không có reset."],
        ],
        [44 * mm, 58 * mm, CONTENT_W - 102 * mm], styles, code_cols=[0],
    ))
    story.append(Paragraph(f"<i>Bảng 1.3: Phân cấp Module RTL trong {folder_name}/project/.</i>", styles["Caption"]))

    story.append(make_table(
        ["Nhóm tín hiệu", "Tên tín hiệu trên DUT / Monitor", "Vai trò trong chu trình xử lý đơn chu kỳ"],
        [
            ["Đầu vào hệ thống", "clk, reset", "Xung nhịp 100 MHz (10 ns); reset=1 đưa PC và Flags về 0 bất đồng bộ."],
            ["Nạp &amp; Định địa chỉ", "PC, Instr, PCNext", "PC trỏ vào imem đọc mã lệnh 32-bit; PCNext chọn PC+4 hoặc Result."],
            ["Điều khiển &amp; Cờ", "CondEx, PCSrc, MemtoReg, ALUControl, RegWrite, MemWrite, Flags, ALUFlags", "Phản ánh ngõ ra decoder, trạng thái CondEx và 4 bit cờ {N, Z, C, V}."],
            ["Dữ liệu &amp; Bộ nhớ", "SrcA, SrcB, DataAdr, WriteData, ReadData, Result", "Toán hạng vào ALU, địa chỉ RAM, dữ liệu ghi/đọc dmem và kết quả sau mux."],
        ],
        [34 * mm, 64 * mm, CONTENT_W - 98 * mm], styles, code_cols=[1],
    ))
    story.append(Paragraph("<i>Bảng 1.4: Phân loại các nhóm tín hiệu quan sát trong monitor.sv.</i>", styles["Caption"]))

    # ==================== CHƯƠNG 2 ====================
    story.append(Paragraph("CHƯƠNG 2: PHÂN TÍCH LOGIC INPUT – CONTROL – OUTPUT TẬP LỆNH", styles["H1"]))

    story.append(Paragraph("2.1. Bảng giải mã tín hiệu điều khiển đầy đủ", styles["H2"]))
    add_bullets(story, [
        "<b>Nguồn đối chiếu:</b> Trích trực tiếp từ module <code>decoder</code> (dòng 103–175, <code>single_cycle_arm_ch7.sv</code>).",
        "<b>Vector điều khiển 10-bit:</b> <code>controls = {RegSrc[1:0], ImmSrc[1:0], ALUSrc, MemtoReg, RegW, MemW, Branch, ALUOp}</code> "
        "kèm <code>ALUControl</code>, <code>FlagW</code> và <code>PCS</code> (Bảng 2.1).",
    ], styles)
    story.append(make_table(
        ["Nhóm lệnh", "Op", "Funct", "RegSrc", "ImmSrc", "ALUSrc", "M2R", "RegW", "MemW", "Br", "ALUOp", "ALUCtrl", "FlagW (S=0/1)"],
        [
            ["DP Reg", "00", "0xxxxS", "00", "00", "0", "0", "1", "0", "0", "1", "00..11", "00 / 11(ar), 10(lg)"],
            ["DP Imm", "00", "1xxxxS", "00", "00", "1", "0", "1", "0", "0", "1", "00..11", "00 / 11(ar), 10(lg)"],
            ["LDR", "01", "xxxxx1", "00", "01", "1", "1", "1", "0", "0", "0", "00(ADD)", "00"],
            ["STR", "01", "xxxxx0", "10", "01", "1", "1*", "0", "1", "0", "0", "00(ADD)", "00"],
            ["B / B&lt;cond&gt;", "10", "xxxxxx", "01", "10", "1", "0", "0", "0", "1", "0", "00(ADD)", "00"],
        ],
        [20 * mm, 8 * mm, 13 * mm, 12.5 * mm, 12.5 * mm, 12.5 * mm, 8.5 * mm, 10.5 * mm, 11 * mm, 7.5 * mm, 11.5 * mm, 14 * mm, CONTENT_W - 141.5 * mm],
        styles, center_cols=list(range(1, 12)), code_cols=list(range(1, 13)), compact=True,
    ))
    story.append(Paragraph("<i>Bảng 2.1: Bảng giải mã tín hiệu điều khiển đầy đủ của module decoder (*M2R=MemtoReg=1 ở STR là don't-care do RegW=0).</i>", styles["Caption"]))

    story.append(Paragraph("2.2. Nhóm lệnh xử lý dữ liệu (Data-Processing: I=0 và I=1)", styles["H2"]))
    add_bullets(story, [
        "<b>Định dạng (<code>Op = 2'b00</code>):</b> Hỗ trợ 4 phép toán <code>ADD, SUB, AND, ORR</code>.",
        "<b>Chọn toán hạng <code>SrcB</code> (bit <code>I = Instr[25]</code>):</b> Khi <code>I=0</code> lấy thanh ghi <code>RF[Rm]</code> "
        "(<code>ALUSrc=0</code>); khi <code>I=1</code>, <code>extend</code> mở rộng 0 hằng số 8-bit thành <code>{24'b0, Instr[7:0]}</code> "
        "(<code>ImmSrc=2'b00, ALUSrc=1</code>).",
        "<b>Phép trừ trong ALU:</b> Thực hiện <code>{1'b0,a} + {1'b0,~b} + 33'd1</code> để sinh đồng thời kết quả bù 2 và cờ nhớ/tràn.",
        "<b>Quy tắc cập nhật cờ <code>FlagW</code>:</b> <code>FlagW[1] = S</code> và <code>FlagW[0] = S &amp;&amp; (ALUControl==00 || 01)</code> "
        "nhằm bảo đảm <code>ANDS/ORRS</code> chỉ cập nhật <code>N, Z</code> và giữ nguyên <code>C, V</code>.",
    ], styles)
    story.append(make_table(
        ["Thành phần xử lý", "DP dạng Thanh ghi (I = 0)", "DP dạng Immediate (I = 1)"],
        [
            ["Trường mã lệnh Input", "Op=00, I=0, cmd=Instr[24:21], S=Instr[20], Rn, Rd, Rm=Instr[3:0]", "Op=00, I=1, cmd=Instr[24:21], S=Instr[20], Rn, Rd, imm8=Instr[7:0]"],
            ["Tín hiệu Control", "RegSrc=00, ImmSrc=00, ALUSrc=0, MemtoReg=0, RegW=1, MemW=0, Branch=0, ALUOp=1", "RegSrc=00, ImmSrc=00, ALUSrc=1, MemtoReg=0, RegW=1, MemW=0, Branch=0, ALUOp=1"],
            ["Toán hạng vào ALU", "SrcA = RF[Rn] (R15 = PC + 8); SrcB = RF[Rm] (R15 = PC + 8)", "SrcA = RF[Rn]; SrcB = ExtImm = {24'b0, Instr[7:0]}"],
            ["Output &amp; Trạng thái", "Result = ALUResult ghi vào RF[Rd] khi CondEx=1; PCNext=PC+4 (hoặc Result nếu Rd=15)", "Kết quả tính với imm8 ghi vào RF[Rd]; FlagW[1]=S, FlagW[0]=S&(ADD/SUB); PCNext=PC+4"],
        ],
        [34 * mm, 71 * mm, CONTENT_W - 105 * mm], styles,
    ))
    story.append(Paragraph("<i>Bảng 2.2: Ma trận Input – Control – Output cho nhóm lệnh Data-Processing.</i>", styles["Caption"]))

    story.append(make_table(
        ["Mã máy &amp; Lệnh minh họa", "Trạng thái Input đầu vào", "Output logic phần cứng &amp; Cờ trạng thái"],
        [
            ["E04F000F | SUB R0, R15, R15", "PC=0 -> R15=8; SrcA=8, SrcB=8, I=0, S=0", "Result=0x00000000 -> ghi R0=0; Flags giữ 0000 vì S=0."],
            ["E2558002 | SUBS R8, R5, #2", "R5=1, imm8=2, ALUControl=01, S=1", "Result=0xFFFFFFFF (-1) -> ghi R8; Flags=1000 (N=1, Z=C=V=0)."],
            ["E0929005 | ADDS R9, R2, R5", "R2=0x7FFFFFFF (INT_MAX), R5=1, S=1", "Result=0x80000000 (INT_MIN) -> ghi R9; Flags=1001 (N=1, V=1)."],
            ["E053A005 | SUBS R10, R3, R5", "R3=0x80000000 (INT_MIN), R5=1, S=1", "Result=0x7FFFFFFF (INT_MAX) -> ghi R10; Flags=0011 (C=1, V=1)."],
            ["E0948005 | ADDS R8, R4, R5", "R4=0xFFFFFFFF (-1), R5=1, S=1", "Result=0x00000000 -> ghi R8; Flags=0110 (Z=1, C=1)."],
            ["E013A004 | ANDS R10, R3, R4", "R3=0x55555555, R4=0xAAAAAAAA, S=1", "Result=0x00000000 -> ghi R10; FlagW=2'b10 -> Flags=0100 (Z=1), giữ C,V."],
            ["E193B004 | ORRS R11, R3, R4", "R3=0x55555555, R4=0xAAAAAAAA, S=1", "Result=0xFFFFFFFF -> ghi R11; FlagW=2'b10 -> Flags=1000 (N=1), giữ C,V."],
            ["E387B0F0 | ORR R11, R7, #0xF0", "R7=0x0F0F0F0F, ExtImm=0x000000F0, S=0", "Result=0x0F0F0FFF -> ghi R11; Flags giữ nguyên."],
        ],
        [48 * mm, 56 * mm, CONTENT_W - 104 * mm], styles, code_cols=[0],
    ))
    story.append(Paragraph("<i>Bảng 2.3: Ví dụ đối chiếu thực tế trích từ test_add_sub và test_logic.</i>", styles["Caption"]))

    story.append(Paragraph("2.3. Nhóm lệnh truy cập bộ nhớ (Memory: LDR và STR)", styles["H2"]))
    add_bullets(story, [
        "<b>Tính địa chỉ (<code>Op = 2'b01</code>):</b> <code>DataAdr = ALUResult = RF[Rn] + {20'b0, Instr[11:0]}</code> "
        "(<code>ImmSrc=2'b01, ALUSrc=1, ALUControl=00</code>).",
        "<b>Lệnh đọc <code>LDR (L = 1)</code>:</b> <code>RegSrc=00, MemtoReg=1, RegW=1, MemW=0</code> → nạp <code>ReadData</code> từ <code>dmem</code> vào <code>RF[Rd]</code>.",
        "<b>Lệnh ghi <code>STR (L = 0)</code>:</b> <code>RegSrc=2'b10</code> chuyển cổng đọc RA2 sang <code>Rd (Instr[15:12])</code> "
        "để xuất <code>WriteData = RF[Rd]</code> ghi xuống <code>dmem</code> khi <code>MemWrite=1</code>.",
    ], styles)
    story.append(make_table(
        ["Thành phần xử lý", "Lệnh đọc bộ nhớ LDR (L = 1)", "Lệnh ghi bộ nhớ STR (L = 0)"],
        [
            ["Trường mã lệnh", "Op=01, L=1, Rn (nền), Rd (đích), imm12=Instr[11:0]", "Op=01, L=0, Rn (nền), Rd (nguồn ghi), imm12=Instr[11:0]"],
            ["Tín hiệu Control", "RegSrc=00, ImmSrc=01, ALUSrc=1, MemtoReg=1, RegW=1, MemW=0", "RegSrc=10, ImmSrc=01, ALUSrc=1, MemtoReg=1*, RegW=0, MemW=1"],
            ["Tính địa chỉ", "DataAdr = ALUResult = RF[Rn] + {20'b0, imm12}", "DataAdr = ALUResult = RF[Rn] + {20'b0, imm12}"],
            ["Output thực tế", "MemWrite=0; ReadData=dmem.RAM[DataAdr[31:2]] -> Result -> RF[Rd].", "MemWrite=1 (khi CondEx=1); WriteData=RF[Rd] -> dmem.RAM[DataAdr[31:2]]."],
        ],
        [34 * mm, 71 * mm, CONTENT_W - 105 * mm], styles,
    ))
    story.append(Paragraph("<i>Bảng 2.4: So sánh luồng Input – Control – Output giữa LDR và STR.</i>", styles["Caption"]))

    story.append(make_table(
        ["Mã máy &amp; Lệnh minh họa", "Trạng thái Input đầu vào", "Output logic phần cứng"],
        [
            ["E5802010 | STR R2, [R0, #16]", "R0=0, imm12=16, R2=0xCAFEBABE", "DataAdr=0x10, WriteData=0xCAFEBABE, MemWrite=1 -> dmem.RAM[4]."],
            ["E5854000 | STR R4, [R5, #0]", "R5=0x20 (32), imm12=0, R4=0xDEADBEEF", "DataAdr=0x20, WriteData=0xDEADBEEF -> ghi dmem.RAM[8]."],
            ["E5807010 | STR R7, [R0, #16]", "R0=0, imm12=16, R7=0x0000005A", "Ghi đè (overwrite) 0x0000005A vào DataAdr=0x10 thay 0xCAFEBABE."],
            ["E5909010 | LDR R9, [R0, #16]", "Đọc lại dmem[0x10] sau ghi đè (RAW)", "DataAdr=0x10, ReadData=0x0000005A, MemtoReg=1 -> R9=0x0000005A."],
            ["E595B000 | LDR R11, [R5, #0]", "R5=0x20, dmem[0x20]=0xCC796877", "DataAdr=0x20, ReadData=0xCC796877 -> R11=0xCC796877."],
        ],
        [48 * mm, 56 * mm, CONTENT_W - 104 * mm], styles, code_cols=[0],
    ))
    story.append(Paragraph("<i>Bảng 2.5: Ví dụ đối chiếu thực tế trích từ test_memory.</i>", styles["Caption"]))

    story.append(Paragraph("2.4. Nhóm lệnh rẽ nhánh và thực thi có điều kiện (BEQ, B, B&lt;cond&gt;, R15)", styles["H2"]))
    add_bullets(story, [
        "<b>Kiểm tra điều kiện (<code>condcheck</code>):</b> Đối chiếu <code>Cond = Instr[31:28]</code> với thanh ghi cờ <code>Flags = {N,Z,C,V}</code>; "
        "nếu <code>CondEx=0</code> thì chặn toàn bộ <code>RegWrite, MemWrite, PCSrc, FlagWrite</code>.",
        "<b>Tính địa chỉ nhảy (<code>Op = 2'b10</code>):</b> <code>Target = (PC + 8) + (sign_ext(Instr[23:0]) &lt;&lt; 2)</code> "
        "nhờ <code>RegSrc=2'b01</code> (chọn <code>R15=PC+8</code> vào <code>SrcA</code>), <code>ImmSrc=2'b10</code>, <code>ALUSrc=1</code>, <code>Branch=1</code>.",
        "<b>Ghi trực tiếp vào <code>R15 (Rd == 4'hF)</code>:</b> <code>PCS = ((Rd==4'hF) &amp;&amp; RegW) || Branch</code> cho phép lệnh DP ghi <code>Result</code> làm <code>PCNext</code>.",
    ], styles)
    story.append(make_table(
        ["Mã máy &amp; Lệnh minh họa", "Trạng thái Input trước lệnh", "Xử lý &amp; Output thực tế"],
        [
            ["0A000001 | BEQ 0x20 (PC=0x14)", "Sau SUBS R4,R1,R2 (5-5=0 -> Z=1), PC+8=0x1C, ExtImm=4", "CondEx=1 -> PCSrc=1 -> PCNext=0x20 (Taken xuôi, bỏ qua 2 lệnh bẫy)."],
            ["0A000001 | BEQ 0x34 (PC=0x28)", "Sau SUBS R4,R1,#3 (5-3=2 -> Z=0), Flags=0010", "CondEx=0 -> PCSrc=0 -> PCNext=0x2C (Not-Taken, thực thi tuần tự)."],
            ["1AFFFFFC | BNE 0x50 (PC=0x58)", "Vòng lặp 3 lần (R5=3->2->1->0), PC+8=0x60, ExtImm=-16", "Lần 1, 2: PCSrc=1 -> 0x50 (Taken lùi); Lần 3: Z=1 -> PCSrc=0 -> 0x5C."],
            ["B2857001 | ADDLT R7, R5, #1", "Sau SUBS R8,R7,R2 (3-5=-2 -> N=1, V=0 -> N!=V)", "condcheck đánh giá LT=1 -> CondEx=1, RegWrite=1 -> R7 = 11 + 1 = 12."],
            ["E08FF000 | ADD R15, R15, R0", "PC=0x44 -> R15=0x4C, R0=0, Rd=4'hF, RegW=1", "PCS=1, PCSrc=1 -> PCNext=0x4C, nhảy qua lệnh bẫy ở 0x48."],
        ],
        [48 * mm, 60 * mm, CONTENT_W - 108 * mm], styles, code_cols=[0],
    ))
    story.append(Paragraph("<i>Bảng 2.6: Hành vi Input – Control – Output cho nhánh và thực thi có điều kiện (test_branch &amp; test_textbook).</i>", styles["Caption"]))

    # ==================== CHƯƠNG 3 ====================
    story.append(Paragraph("CHƯƠNG 3: KẾ HOẠCH KIỂM THỬ VÀ KIẾN TRÚC TESTBENCH", styles["H1"]))

    story.append(Paragraph("3.1. Verification Plan / Test Plan (Unit Tests &amp; 7 System Suites)", styles["H2"]))
    story.append(make_table(
        ["Nhóm / Suite", "Mục tiêu kiểm thử", "Dữ liệu đầu vào &amp; Kịch bản", "Tiêu chí PASS / FAIL"],
        [
            ["Unit Tests\n(testbench_arm_control)", "Xác minh tổ hợp decoder, condcheck, controller + textbook.",
             "11 vector DP (55 checks), LDR/STR/B/Rd=15 (17 checks), 15 Cond (26+8), 6 lệnh controller (14), memfile.dat.",
             "PASS=120, FAIL=0 (toán tử === phát hiện X/Z) &amp; MEM[100]=7."],
            ["1. test_textbook", "Kiểm thử chuẩn Figure 7.60 Harris &amp; Harris.",
             "23 lệnh: SUB R0,R15,R15; DP; BEQ; BGE; ADDLT; STR/LDR; ADD R15; B; STR.",
             "Ghi trung gian DMEM[96]=7, sentinel DMEM[100]=7; khớp RefModel."],
            ["2. test_add_sub", "Cộng/trừ biên &amp; cờ N,Z,C,V.",
             "dmem_init nạp 0, 1, -5, INT_MAX, INT_MIN, -1, -2; A-A=0, V=1, C=1.",
             "ALUResult, Flags, RF[Rd], DMEM khớp từng chu kỳ; sentinel 0xA1."],
            ["3. test_logic", "AND/ORR imm &amp; reg, mẫu bit &amp; cờ N,Z.",
             "dmem_init nạp all-0, all-1, 0x55555555, 0xAAAAAAAA, 1, 0x80000000; ANDS/ORRS.",
             "Kết quả bit-wise, bảo toàn C/V, khớp 100%; sentinel 0xA2."],
            ["4. test_memory", "LDR/STR đa địa chỉ, overwrite &amp; RAW.",
             "dmem_init có 0 &amp; CAFEBABE/12345678/DEADBEEF; STR 4 địa chỉ, ghi đè 0x10 &amp; 0x20, LDR.",
             "MemWrite, DataAdr, WriteData, ReadData, DMEM[0:63] khớp; sentinel 0xA3."],
            ["5. test_branch", "BEQ taken/not-taken, xuôi/lùi, B/B&lt;cond&gt;.",
             "SUBS Z=1->BEQ(T), Z=0->BEQ(NT), B, BGE, BLT, vòng lặp lùi BNE 3 lần.",
             "PCSrc, PCNext khớp tại mọi nhánh; không rơi vào bẫy; sentinel 0xA4."],
            ["6. test_integration", "Tích hợp đủ 7 lệnh phụ thuộc dữ liệu.",
             "LDR->LDR->ADD->SUB->AND->ORR->STR->LDR->SUBS->BEQ(NT)->ADD->SUBS->BEQ(T)->B.",
             "PC, RF[0:14] và DMEM[0:63] khớp mọi chu kỳ; sentinel 0xA5."],
            ["7. test_reset_seq", "Reset khởi động, chạy tuần tự &amp; mid-run reset.",
             "Chạy 6 chu kỳ (PC=0x18, Flags=1000) -> giật reset=1 2 chu kỳ (giữ RF/DMEM) -> chạy lại.",
             "PC=0 &amp; Flags=0 khi mid-run reset; chạy lại tới sentinel 0xA6."],
        ],
        [33 * mm, 38 * mm, 60 * mm, CONTENT_W - 131 * mm], styles,
    ))
    story.append(Paragraph("<i>Bảng 3.1: Verification Plan / Test Plan tổng thể.</i>", styles["Caption"]))

    story.append(Paragraph("3.2. Coverage Plan (5 hạng mục, 33 tiêu chí)", styles["H2"]))
    story.append(make_table(
        ["Hạng mục Coverage", "Chỉ tiêu tối thiểu", "Cơ chế đo đạc trong coverage.sv"],
        [
            ["1. Instruction Coverage", "Thực thi và kiểm tra đủ 7/7 lệnh: ADD, SUB, AND, ORR, LDR, STR, BEQ (+ B).", "Đếm hit count cho từng opcode/loại lệnh khi !reset (7 tiêu chí MET)."],
            ["2. Branch &amp; Control-Flow", "BEQ có cả taken &amp; not-taken; nhánh xuôi, lùi, B và ghi R15.", "Theo dõi riêng beq_taken, beq_not_taken, fwd/bwd_branch, uncond_b, r15_write (6 tiêu chí)."],
            ["3. Memory Access (DMEM)", "LDR (&gt;=2 địa chỉ, data=0 &amp; !=0) và STR (&gt;=3 địa chỉ, ghi đè, RAW).", "Bitmask địa chỉ đã đọc/ghi, phát hiện write_twice và read-after-write (6 tiêu chí)."],
            ["4. Operand &amp; ALU Flag", "Toán hạng 0, bằng/khác nhau, dương/âm, V=1, C=1, mẫu bit 0/1/55/AA.", "Kiểm tra SrcA/SrcB và ALUFlags trong mỗi lệnh DP thực thi (11 tiêu chí)."],
            ["5. Integration &amp; Reset", "&gt;=1 chương trình tích hợp đủ 7 lệnh; reset khởi động &amp; khởi tạo lại.", "Ghi nhận pass từ test_integration và 2 pha reset của test_reset_seq (3 tiêu chí)."],
        ],
        [38 * mm, 64 * mm, CONTENT_W - 102 * mm], styles,
    ))
    story.append(Paragraph("<i>Bảng 3.2: Kế hoạch đo độ bao phủ 5 hạng mục (33 tiêu chí [MET]).</i>", styles["Caption"]))

    story.append(Paragraph("3.3. Kiến trúc Testbench phân tầng thuần SystemVerilog", styles["H2"]))
    add_bullets(story, [
        "<b>Ràng buộc Starter Edition:</b> ModelSim Intel FPGA Starter Edition (10.5b / 20.1) không cấp phép UVM, <code>randomize()</code>, "
        "<code>covergroup</code> hay SVA.",
        f"<b>Kiến trúc 5 khối tách biệt:</b> Môi trường trong <code>{folder_name}/testbench/</code> viết bằng SystemVerilog thuần, kết nối trong <code>tb_top.sv</code> (Hình 3.1).",
    ], styles)
    story.append(KeepTogether([
        draw_tb_architecture(),
        Paragraph("<i>Hình 3.1: Sơ đồ kiến trúc môi trường kiểm chứng phân tầng 5 khối (tb_top.sv).</i>", styles["Caption"]),
    ]))
    add_bullets(story, [
        "<b>driver.sv:</b> Sinh xung 100 MHz (<code>#5</code>); <code>load_and_reset()</code> nạp <code>program.dat</code>, <code>dmem_init.dat</code>, xóa <code>rf[0..14]</code> và giữ reset 2 cạnh lên; <code>pulse_mid_reset()</code> kích reset giữa chừng giữ nguyên RF/DMEM.",
        "<b>monitor.sv:</b> Lấy mẫu không xâm lấn tại <code>negedge clk</code>, giải mã mnemonic qua <code>decode_mnemonic()</code> và xuất <code>waveform_data.csv</code>.",
        "<b>reference_model.sv:</b> Golden Model độc lập với RTL, duy trì <code>ref_PC, ref_RF[0:14], ref_Flags, ref_DMEM[0:63]</code>, kiểm tra 15 mã Cond qua <code>eval_cond()</code>.",
        "<b>scoreboard.sv:</b> Đối chiếu nghiêm ngặt bằng <code>===</code> ở 3 pha (<code>check_pre_commit</code>, <code>check_post_commit</code>, <code>check_end_of_test</code>) và xuất <code>simulation.log</code>.",
        "<b>coverage.sv:</b> Đếm 33 tiêu chí <code>[MET]</code> trên 5 hạng mục bằng biến đếm nguyên &amp; bitmask địa chỉ, xuất <code>coverage_summary.txt</code>.",
    ], styles)

    story.append(Paragraph("3.4. Quy ước định thời 2 pha và Khởi tạo trạng thái RegFile", styles["H2"]))
    add_bullets(story, [
        "<b>Chu kỳ xung nhịp:</b> Chu kỳ 10 ns (cạnh lên 5, 15, 25... ns; cạnh xuống 10, 20, 30... ns), điều phối qua <code>step_and_check_cycle()</code> trong <code>tb_top.sv</code>.",
        "<b>Pha 1 – Pre-commit (<code>@(negedge clk); #1;</code>):</b> <code>ref_mod.predict_cycle()</code> dự đoán tổ hợp; <code>sb.check_pre_commit()</code> kiểm tra 8 trường tín hiệu; <code>cov.sample_cycle()</code> ghi nhận coverage.",
        "<b>Pha 2 – Post-commit (<code>@(posedge clk); #1;</code>):</b> <code>ref_mod.commit_cycle()</code> cập nhật Golden Model; <code>sb.check_post_commit()</code> đối chiếu <code>PC, Flags, RF[Rd], DMEM[word_idx]</code>.",
        "<b>Khởi tạo RegFile sạch:</b> Trước mỗi suite, driver xóa <code>rf[0..14]=0</code> và mọi chương trình đều mở đầu bằng <code>SUB R0, R15, R15 (0xE04F000F)</code>.",
    ], styles)

    # ==================== CHƯƠNG 4 ====================
    story.append(Paragraph("CHƯƠNG 4: KẾT QUẢ MÔ PHỎNG, WAVEFORM &amp; COVERAGE", styles["H1"]))

    story.append(Paragraph("4.1. Tổng hợp kết quả PASS/FAIL từ ModelSim 2020.1", styles["H2"]))
    add_bullets(story, [
        "<b>Kết quả biên dịch:</b> Toàn bộ 4 file RTL (<code>project/*.sv</code>) và 7 file testbench (<code>testbench/*.sv</code>) biên dịch bằng <code>vlog -sv</code> với <b>0 Errors, 0 Warnings</b>.",
        "<b>Kết quả mô phỏng:</b> Đạt <b>120/120 Unit Tests PASS</b> (<code>MEM[100]=7</code>) và <b>7/7 System Suites PASSED</b> (<b>2.238/2.238 checks, FAIL = 0</b>).",
    ], styles)
    story.append(make_table(
        ["Bộ kiểm thử", "File chương trình", "Số lệnh*", "Chu kỳ mô phỏng", "Số phép kiểm (Checks)", "Trạng thái"],
        [
            ["Unit Tests\n(testbench_arm_control)", "project/memfile.dat", "23", "200 ns", "Unit: 120/120 (FAIL=0) + MEM[100]=7", "PASS"],
            ["1. test_textbook", "tests/test_textbook/program.dat", "23", "19 active (+0 rst)", "264/264 (RF[0..14] &amp; DMEM[0..63])", "PASS"],
            ["2. test_add_sub", "tests/test_add_sub/program.dat", "32", "31 active (+0 rst)", "389/389 (V=1, C=1, biên, 0xA1)", "PASS"],
            ["3. test_logic", "tests/test_logic/program.dat", "29", "28 active (+0 rst)", "359/359 (0/FF/55/AA, N/Z, 0xA2)", "PASS"],
            ["4. test_memory", "tests/test_memory/program.dat", "23", "22 active (+0 rst)", "299/299 (overwrite, RAW, 0xA3)", "PASS"],
            ["5. test_branch", "tests/test_branch/program.dat", "27", "27 active (+0 rst)", "339/339 (BEQ/B/BGE/BLT/BNE, 0xA4)", "PASS"],
            ["6. test_integration", "tests/test_integration/program.dat", "22", "19 active (+0 rst)", "265/265 (7 lệnh + RAW, 0xA5)", "PASS"],
            ["7. test_reset_seq", "tests/test_reset_seq/program.dat", "19", "24 active (+4 rst)", "323/323 (Startup + MidRun Rst, 0xA6)", "PASS"],
            ["TỔNG CỘNG (tb_top)", "7/7 Suites", "175", "170 active (+4 rst)", "2.238 / 2.238 (FAIL = 0)", "100% PASS"],
        ],
        [31 * mm, 51 * mm, 13 * mm, 21 * mm, CONTENT_W - 134 * mm, 18 * mm],
        styles, center_cols=[2, 3, 5], code_cols=[1], compact=True,
    ))
    story.append(Paragraph(
        "<i>Bảng 4.1: Tổng hợp kết quả thực nghiệm trên ModelSim 2020.1 (*Số lệnh tính cả lệnh dừng B . cuối file ở các suite 2–7; "
        "riêng test_branch có vòng lặp BNE 3 lượt nên số chu kỳ active là 27).</i>",
        styles["Caption"],
    ))

    story.append(Paragraph("4.2. Trích đoạn Log mô phỏng thực tế", styles["H2"]))
    add_bullets(story, [
        f"<b>Nguồn log:</b> Trích trực tiếp từ <code>{folder_name}/testbench/results/simulation_transcript.txt</code> sau khi chạy <code>do run.do</code>.",
    ], styles)
    log_excerpt = "\n".join([
        "# Errors: 0, Warnings: 0",
        "# UNIT TEST SUMMARY: PASS=120 FAIL=0",
        "# All decoder, condition-checker and controller tests passed.",
        "# [STORE] address=96 (0x00000060), data=7 (0x00000007)",
        "# [STORE] address=100 (0x00000064), data=7 (0x00000007)",
        "# [PASS] FULL CPU PROGRAM: MEM[100] = 7",
        "# Errors: 0, Warnings: 0",
        "# [PASS] test_textbook: 19 cycles, 264/264 checks passed (RF[0..14] & DMEM[0..63] exact match)",
        "# [PASS] test_add_sub: 31 cycles, 389/389 checks passed (RF[0..14] & DMEM[0..63] exact match)",
        "# [PASS] test_logic: 28 cycles, 359/359 checks passed (RF[0..14] & DMEM[0..63] exact match)",
        "# [PASS] test_memory: 22 cycles, 299/299 checks passed (RF[0..14] & DMEM[0..63] exact match)",
        "# [PASS] test_branch: 27 cycles, 339/339 checks passed (RF[0..14] & DMEM[0..63] exact match)",
        "# [PASS] test_integration: 19 cycles, 265/265 checks passed (RF[0..14] & DMEM[0..63] exact match)",
        "# [PASS] test_reset_seq: StartupReset verified (PC=0x00000000, Flags=0000)",
        "# [PASS] test_reset_seq: MidRunReset verified (PC=0x00000000, Flags=0000)",
        "# [PASS] test_reset_seq: 24 cycles, 323/323 checks passed (RF[0..14] & DMEM[0..63] exact match)",
        "# [COVERAGE] Report written to testbench/results/coverage_summary.txt: 33/33 items met (100.0%)",
        "# TOTAL TEST SUITES: 7/7 PASSED",
        "# TOTAL CHECKS:      2238 (PASS=2238, FAIL=0)",
        "# OVERALL VERIFICATION STATUS: PASS (0 FAILURES)",
    ])
    story.append(make_code_box(log_excerpt, styles))
    trans_img = os.path.join(gui_wave_dir, "modelsim_transcript.png")
    if os.path.isfile(trans_img):
        story.append(Spacer(1, 3 * mm))
        story.append(KeepTogether([
            scaled_image(trans_img, CONTENT_W, 85 * mm),
            Paragraph("<i>Hình 4.0: Ảnh chụp cửa sổ Transcript thực tế trên ModelSim 2020.1 sau khi chạy do run.do.</i>", styles["Caption"]),
        ]))
    story.append(Spacer(1, 3 * mm))

    story.append(Paragraph("4.3. Phân tích 7 hình Waveform thực tế (ModelSim GUI + Bảng giá trị Hex)", styles["H2"]))
    add_bullets(story, [
        "<b>Nguồn ảnh:</b> Chụp trực tiếp từ cửa sổ Wave của ModelSim 2020.1 (<code>vsim.wlf</code>) cho đủ cả 7/7 bộ test theo trình tự thực thi.",
        "<b>Lưu ý hiển thị <code>000...</code>:</b> Do khung ngang hiển thị toàn cảnh cả bài test nên bus 32-bit bị thu gọn (và cột giá trị bên trái hiển thị trạng thái cuối tại <code>Now = 1856 ns</code>).",
        "<b>Bảng Hex đi kèm:</b> Mỗi ảnh kèm bảng trích giá trị Hex 32-bit đầy đủ tại các chu kỳ trọng tâm từ <code>testbench/results/waveform_data.csv</code>.",
    ], styles)

    wave_specs = [
        (
            "gui_textbook.png",
            "test_textbook",
            [0, 4, 7, 8, 10, 11, 12, 14, 15, 16, 18],
            "Hình 4.1: Ảnh chụp Wave ModelSim GUI của test_textbook (19 chu kỳ, t = 20–200 ns, 0 failures).",
            [
                "<b>Khởi tạo &amp; chuỗi DP (c0–c6):</b> <code>SUB R0,R15,R15</code> đặt <code>R0=0</code>; các lệnh <code>ADD/SUB/ORR/AND</code> tính <code>R2=5, R3=12, R7=3, R4=7, R5=11</code>.",
                "<b>Nhánh BEQ Not-Taken &amp; BGE Taken (c7–c10):</b> <code>SUBS</code> ở c7 (11-3=8) đặt <code>Flags=0010 (Z=0)</code> nên <code>BEQ</code> ở c8 đi tuần tự (<code>PCSrc=0</code>); <code>SUBS</code> ở c9 (12-7=5) giúp <code>BGE</code> ở c10 bật <code>PCSrc=1</code> nhảy tới <code>0x30</code>.",
                "<b>Thực thi có điều kiện ADDLT &amp; lưu/đọc (c11–c15):</b> <code>SUBS</code> ở c11 (3-5=-2) đặt <code>Flags=1000 (N=1, V=0)</code> → <code>ADDLT</code> ở c12 kích hoạt (<code>R7=12</code>), <code>SUB</code> ở c13 tính <code>R7=7</code>; <code>STR</code> (c14) ghi <code>7</code> vào <code>DMEM[0x60]</code> và <code>LDR</code> (c15) đọc lại vào <code>R2</code>.",
                "<b>Ghi R15, nhảy B &amp; sentinel (c16–c18):</b> <code>ADD R15,R15,R0</code> (c16) bật <code>PCSrc=1</code> nhảy tới <code>0x4C</code>; <code>B</code> (c17) nhảy tới <code>0x58</code> và <code>STR</code> (c18) ghi kết quả chuẩn <code>MEM[100] (0x64) = 7</code>.",
            ],
        ),
        (
            "gui_add_sub.png",
            "test_add_sub",
            [0, 8, 11, 16, 18, 20, 23, 25, 27, 30],
            "Hình 4.2: Ảnh chụp Wave ModelSim GUI của test_add_sub (31 chu kỳ, t = 230–530 ns, 0 failures).",
            [
                "<b>Nạp dữ liệu biên (c0–c7):</b> Đặt <code>R0=0</code> rồi 7 lệnh <code>LDR</code> nạp <code>0, INT_MAX (0x7FFFFFFF), INT_MIN (0x80000000), -1, 1, -5, 5</code> từ <code>dmem_init.dat</code>.",
                "<b>Kiểm tra số 0, bằng nhau &amp; số âm (c8–c16):</b> <code>ADDS</code> (c8) và <code>SUBS R7,R7</code> (c11) cho <code>ALUResult=0</code> (<code>Z=1</code>); <code>SUBS</code> ở c16 (<code>1 - 2 = 0xFFFFFFFF</code>) bật cờ âm <code>Flags=1000 (N=1)</code>.",
                "<b>Tràn có dấu V=1 (c18–c24):</b> <code>ADDS</code> ở c18 (<code>0x7FFFFFFF + 1 = 0x80000000</code>) đặt <code>ALUFlags=1001 (N=1, V=1)</code>; <code>SUBS</code> ở c20 (<code>0x80000000 - 1 = 0x7FFFFFFF</code>) và c23 đặt <code>ALUFlags=0011 (C=1, V=1)</code>.",
                "<b>Cờ nhớ C=1 &amp; sentinel (c25–c30):</b> <code>ADDS</code> ở c25 (<code>0xFFFFFFFF + 1 = 0</code>) bật <code>ALUFlags=0110 (Z=1, C=1)</code>; <code>ADDS</code> ở c27 bật <code>C=1</code>; cuối cùng c30 <code>STR</code> ghi sentinel <code>0xA1</code> tại <code>0xFC</code>.",
            ],
        ),
        (
            "gui_logic.png",
            "test_logic",
            [0, 8, 9, 10, 11, 13, 15, 16, 17, 18, 27],
            "Hình 4.3: Ảnh chụp Wave ModelSim GUI của test_logic (28 chu kỳ, t = 560–830 ns, 0 failures).",
            [
                "<b>Nạp mẫu bit chuẩn (c0–c7):</b> 7 lệnh <code>LDR</code> nạp <code>0x00000000, 0xFFFFFFFF, 0x55555555, 0xAAAAAAAA, 0x00000001, 0x80000000, 0x0F0F0F0F</code>.",
                "<b>ANDS/ORRS với mẫu 0/FF &amp; 55/AA (c8–c11):</b> <code>ANDS</code> (c8, c10) trả <code>0x00000000</code> đặt <code>Flags=0100 (Z=1)</code>; <code>ORRS</code> (c9, c11) trả <code>0xFFFFFFFF</code> đặt <code>Flags=1000 (N=1)</code> và giữ nguyên <code>C=0, V=0</code>.",
                "<b>Bit đơn &amp; hằng số Immediate (c12–c18):</b> <code>ANDS</code> (c13) lọc bit dấu <code>0x80000000</code> (<code>N=1</code>); <code>AND/ORR</code> immediate (c15–c16) trả <code>0x0000000F</code> và <code>0x0F0F0FFF</code>; <code>ANDS #0</code> (c17) đặt <code>Z=1</code> và <code>ORRS #0xAA</code> (c18) xóa <code>Z</code>.",
                "<b>Lưu kết quả &amp; sentinel (c21–c27):</b> 5 lệnh <code>STR</code> ghi kết quả ra <code>DMEM[0x20..0x30]</code>, sau đó c27 ghi sentinel <code>0xA2</code> tại <code>0xFC</code>.",
            ],
        ),
        (
            "gui_memory.png",
            "test_memory",
            [1, 2, 7, 8, 12, 14, 15, 17, 19, 21],
            "Hình 4.4: Ảnh chụp Wave ModelSim GUI của test_memory (22 chu kỳ, t = 860–1070 ns, 0 failures).",
            [
                "<b>Đọc mẫu khởi tạo (c1–c4):</b> 4 lệnh <code>LDR</code> (870–900 ns) nạp chính xác <code>0x00000000, 0xCAFEBABE, 0x12345678, 0xDEADBEEF</code> từ <code>dmem_init.dat</code>.",
                "<b>Ghi 4 địa chỉ DMEM (c7–c10):</b> 4 lệnh <code>STR</code> ghi dữ liệu xuống <code>0x10, 0x14, 0x20, 0x24</code> với <code>MemWrite=1</code>.",
                "<b>Ghi đè Overwrite (c12, c14):</b> CPU ghi đè giá trị mới lên <code>0x10 (0x0000005A)</code> và <code>0x20 (0xCC796877)</code>.",
                "<b>Đọc lại RAW &amp; sentinel (c15–c21):</b> 4 lệnh <code>LDR</code> read-back xác nhận đúng cả ô ghi đè lẫn ô giữ nguyên, sau đó ghi sentinel <code>0xA3</code>.",
            ],
        ),
        (
            "gui_branch.png",
            "test_branch",
            [4, 5, 8, 10, 11, 13, 17, 20, 23, 26],
            "Hình 4.5: Ảnh chụp Wave ModelSim GUI của test_branch (27 chu kỳ, t = 1100–1360 ns, 0 failures).",
            [
                "<b>BEQ Taken xuôi (c4–c5):</b> <code>SUBS R4,R1,R2</code> (5-5=0) đặt <code>Flags=0110 (Z=1)</code> giúp <code>BEQ</code> ở c5 bật <code>PCSrc=1</code> nhảy tới <code>0x20</code> (bỏ qua 2 lệnh bẫy).",
                "<b>BEQ Not-Taken (c8):</b> Sau phép trừ 5-3=2 (<code>Z=0</code>), <code>BEQ</code> có <code>CondEx=0, PCSrc=0</code> đi tiếp tuần tự.",
                "<b>Nhánh đa điều kiện (c10–c13):</b> Các lệnh <code>B</code> (c10), <code>BGE</code> (c11) và <code>BLT</code> (c13) đều đánh giá đúng cờ và nhảy đúng đích.",
                "<b>Vòng lặp lùi BNE 3 lượt (c17–c26):</b> <code>BNE 0x50</code> nhảy lùi tại c17, c20 (<code>PCSrc=1</code>), thoát ở lượt 3 tại c23 (<code>Z=1 → CondEx=0, PCSrc=0</code>) và ghi <code>0xA4</code> vào <code>0xFC</code>.",
            ],
        ),
        (
            "gui_integration.png",
            "test_integration",
            [0, 1, 3, 7, 8, 9, 10, 12, 13, 15, 18],
            "Hình 4.6: Ảnh chụp Wave ModelSim GUI của test_integration (19 chu kỳ, t = 1390–1570 ns, 0 failures).",
            [
                "<b>Khởi tạo &amp; chuỗi DP (c0–c6):</b> <code>PC=0x00</code> chạy <code>SUB R0,R15,R15</code> đặt <code>R0=0</code>; chuỗi <code>LDR→LDR→ADD→SUB→AND→ORR</code> truyền dữ liệu liên tiếp (<code>RegWrite=1</code>).",
                "<b>Ghi &amp; đọc lại RAW (c7–c8):</b> Tại c7 (1460 ns), <code>STR</code> bật <code>MemWrite=1</code> ghi <code>0x1E</code> vào <code>DMEM[0x10]</code>; ngay sau đó c8 <code>LDR</code> đọc lại <code>0x1E</code>.",
                "<b>Nhánh BEQ (c9–c13):</b> <code>SUBS</code> ở c9 đặt <code>Flags=0010 (Z=0)</code> nên c10 <code>BEQ</code> có <code>PCSrc=0</code> (Not-Taken); <code>SUBS</code> ở c12 đặt <code>Flags=0110 (Z=1)</code> nên c13 <code>BEQ</code> bật <code>PCSrc=1</code> nhảy tới <code>0x3C</code> (tránh bẫy 0x38).",
                "<b>Kết thúc (c15–c18):</b> Lệnh <code>B</code> tại c15 nhảy tới <code>0x48</code> và <code>STR</code> ghi sentinel <code>0xA5</code> tại <code>0xFC</code>.",
            ],
        ),
        (
            "gui_reset_seq.png",
            "test_reset_seq",
            [0, 1, 2, 4, 7, 8, 9, 10, 12, 27],
            "Hình 4.7: Ảnh chụp Wave ModelSim GUI của test_reset_seq (28 chu kỳ gồm 4 chu kỳ reset, t = 1580–1850 ns, 0 failures).",
            [
                "<b>Startup Reset (c0–c1):</b> <code>reset=1</code> trong 2 chu kỳ (1580–1590 ns) giữ <code>PC=0x00</code> và <code>Flags=0000</code>.",
                "<b>Thực thi 6 chu kỳ đầu (c2–c7):</b> Nhả reset, CPU chạy xong lệnh tại <code>PC=0x14</code> (khi đó <code>PC</code> tiến tới <code>0x18</code>, <code>Flags=1000</code> từ <code>SUBS</code> ở c4, <code>DMEM[0x00]=1</code> từ <code>STR</code> ở c7).",
                "<b>Mid-run Reset (c8–c9):</b> Kích <code>reset=1</code> trong 2 chu kỳ (1660–1670 ns) đưa ngay <code>PC</code> về <code>0x00</code> và <code>Flags</code> về <code>0000</code>.",
                "<b>Khởi động lại sạch (c10–c27):</b> Từ 1680 ns, CPU chạy lại đủ 18 lệnh từ <code>0x00</code> tới khi ghi sentinel <code>0xA6</code> ở c27.",
            ],
        ),
    ]

    for fname, suite_key, indices, cap, desc_bullets in wave_specs:
        img_path = os.path.join(gui_wave_dir, fname)
        rows = ev["csv_by_test"].get(suite_key, [])
        block = [
            scaled_image(img_path, CONTENT_W, 78 * mm),
            Paragraph(f"<i>{cap}</i>", styles["Caption"]),
        ]
        for b in desc_bullets:
            block.append(Paragraph(f"• {b}", styles["Bullet"]))
        if rows:
            block.append(Spacer(1, 1.5 * mm))
            block.append(build_key_cycle_table(rows, indices, styles))
            block.append(Spacer(1, 3 * mm))
        story.append(KeepTogether(block))

    story.append(Paragraph("4.4. Báo cáo độ bao phủ thực tế (coverage_summary.txt)", styles["H2"]))
    cov_rows = [
        ["1. Instruction (7/7)", "ADD / SUB / AND / ORR executed", "41 / 33 / 10 / 9", "MET"],
        ["1. Instruction (7/7)", "LDR / STR / BEQ encountered", "29 / 34 / 5", "MET"],
        ["1. Instruction (7/7)", "Unconditional B / Other cond B (BNE/BGE/BLT)", "3 / 6", "INFO"],
        ["2. Branch &amp; Flow", "BEQ taken / BEQ not-taken", "2 / 3", "MET"],
        ["2. Branch &amp; Flow", "Forward branch taken / Backward branch taken", "8 / 2", "MET"],
        ["2. Branch &amp; Flow", "Unconditional B taken / DP write to Rd=R15 (PC)", "3 / 1", "MET"],
        ["3. Memory (DMEM)", "Distinct LDR addrs (&gt;=2) / LDR zero / non-zero (Total=29)", "11 / 3 / 26", "MET"],
        ["3. Memory (DMEM)", "Distinct STR addrs (&gt;=3) / STR overwrite / LDR RAW (Total=34)", "15 / 3 / 8", "MET"],
        ["4. Operand &amp; Flag", "Zero / Equal (SrcA==SrcB) / Different (A!=B)", "26 / 21 / 72", "MET"],
        ["4. Operand &amp; Flag", "Positive / Negative / Signed overflow (V=1) / Carry (C=1)", "85 / 17 / 3 / 31", "MET"],
        ["4. Operand &amp; Flag", "Patterns: all-0 / all-1 / alt (55/AA) / single-bit 1s", "26 / 6 / 4 / 34", "MET"],
        ["5. Integration &amp; Rst", "Integration pass / Startup reset / Mid-run reset &amp; restart", "1 / 1 / 1", "MET"],
        ["TỔNG KẾT", "OVERALL COVERAGE: 33 / 33 ITEMS MET", "—", "100.0%"],
    ]
    story.append(make_table(
        ["Nhóm Coverage", "Tiêu chí kiểm chứng", "Hits", "Trạng thái"],
        cov_rows, [36 * mm, 88 * mm, 28 * mm, CONTENT_W - 152 * mm], styles, center_cols=[2, 3], code_cols=[2],
    ))
    story.append(Paragraph("<i>Bảng 4.2: Thống kê Functional Coverage thực tế từ coverage_summary.txt.</i>", styles["Caption"]))

    # ==================== CHƯƠNG 5 ====================
    story.append(Paragraph("CHƯƠNG 5: PHÁT HIỆN KỸ THUẬT, LỖI ĐÃ XỬ LÝ, MUTATION TESTING &amp; CẢI TIẾN", styles["H1"]))

    story.append(Paragraph("5.1. Sai khác tín hiệu MemtoReg của lệnh STR", styles["H2"]))
    add_bullets(story, [
        "<b>Giáo trình (Bảng 7.2 tr. 400):</b> Ghi <code>MemtoReg = X</code> (don't-care) cho lệnh <code>STR</code> vì <code>RegW=0, Branch=0</code>.",
        "<b>Slide Tutorial (Slide 15):</b> Minh họa trực quan giá trị <code>MemtoReg = 0</code>.",
        "<b>RTL thực tế &amp; xử lý testbench:</b> <code>single_cycle_arm_ch7.sv</code> (dòng 137) đặt <code>controls = 10'b1001110100</code> (<code>MemtoReg = 1'b1</code>); "
        "vì vậy <code>testbench_arm_control.sv</code> kiểm tra <code>MemtoReg === 1'b1</code> để khớp RTL gốc.",
    ], styles)

    story.append(Paragraph("5.2. Khối regfile không có tín hiệu Reset phần cứng", styles["H2"]))
    add_bullets(story, [
        "<b>Hành vi RTL:</b> <code>regfile</code> (dòng 371–387) chỉ có mảng <code>rf[0:14]</code> ghi đồng bộ ở <code>posedge clk</code>, không có chân <code>reset</code>.",
        "<b>Tránh lan truyền X:</b> Mọi chương trình đều mở đầu bằng <code>SUB R0, R15, R15 (0xE04F000F)</code> để ép <code>R0 = 0</code>.",
        "<b>Phân tách trong driver:</b> <code>driver.load_and_reset()</code> xóa sạch <code>rf</code> giữa các suite; riêng <code>pulse_mid_reset()</code> "
        "cố ý giữ nguyên <code>rf</code> và <code>dmem</code> để kiểm chứng trung thực hành vi phần cứng.",
    ], styles)

    story.append(Paragraph("5.3. Giới hạn bộ mở rộng hằng số extend", styles["H2"]))
    add_bullets(story, [
        "<b>Hạn chế RTL:</b> Module <code>extend</code> (dòng 397) chỉ thực hiện <code>2'b00: ExtImm = {24'b0, Instr[7:0]}</code>, bỏ qua 4-bit rotate <code>Instr[11:8]</code> của chuẩn ARMv4.",
        "<b>Giải pháp kiểm thử:</b> Hằng số DP immediate giới hạn trong miền <code>0..255</code>; các giá trị biên 32-bit "
        "(<code>0x7FFFFFFF, 0x80000000, 0x55555555, 0xCAFEBABE</code>) được nạp qua <code>dmem_init.dat</code> và đọc bằng <code>LDR</code>.",
    ], styles)

    story.append(Paragraph("5.4. Các vấn đề thực tế đã xử lý khi triển khai script", styles["H2"]))
    add_bullets(story, [
        "<b>Hành vi <code>[info script]</code> trong <code>run.do</code>:</b> ModelSim gán <code>[info script]</code> thành <code>C:/mtitcl/vsim/vsim</code>; "
        "script khắc phục bằng dò trực tiếp <code>project/single_cycle_arm_ch7.sv</code> và bọc <code>add wave</code> trong <code>if {![batch_mode]}</code>.",
        "<b>Cảnh báo <code>vsim-7</code> của <code>imem.sv</code> lúc <code>t = 0 ps</code>:</b> <code>imem.sv</code> đọc <code>memfile.dat</code> trước khi "
        "<code>driver.load_and_reset()</code> nạp <code>program.dat</code>; cảnh báo này vô hại vì bộ nhớ được ghi đè sạch trước reset.",
    ], styles)

    story.append(Paragraph("5.5. Thực nghiệm chèn lỗi có chủ đích (Mutation Testing — theo Slide 34 ARM_Build 2.pdf)", styles["H2"]))
    add_bullets(story, [
        "<b>Mục đích thực nghiệm:</b> Chứng minh Scoreboard và Unit Tests thực sự phát hiện được sai hỏng RTL chứ không phải PASS giả.",
        "<b>Nguyên tắc cô lập RTL:</b> Chèn độc lập <b>3 lỗi đột biến</b> trên bản sao tạm trong ModelSim 2020.1 "
        f"(<i>RTL gốc trong <code>{folder_name}/project/</code> hoàn toàn không bị sửa đổi</i>).",
    ], styles)
    if ev["mutations"]:
        mut_rows = [
            [m["id"], m["title"], m["unit"], m["tb"], m["verdict"]]
            for m in ev["mutations"]
        ]
        story.append(make_table(
            ["Mã Mutant", "Lỗi chèn vào bản sao RTL", "Unit Test", "Scoreboard tb_top", "Kết quả"],
            mut_rows, [27 * mm, 47 * mm, 26 * mm, 48 * mm, CONTENT_W - 148 * mm],
            styles, center_cols=[4], code_cols=[0],
        ))
        story.append(Paragraph("<i>Bảng 5.1: Kết quả thực nghiệm Mutation Testing (3/3 KILLED — tỷ lệ bắt lỗi 100.0%).</i>", styles["Caption"]))
    if ev["mut_txt"]:
        compact_mut = [ln for ln in ev["mut_txt"].splitlines() if not ln.strip().startswith("Failed Suites")]
        story.append(make_code_box("\n".join(compact_mut), styles, max_lines=38))
        story.append(Spacer(1, 3 * mm))

    story.append(Paragraph("5.6. Giới hạn hiện tại và Hướng cải tiến", styles["H2"]))
    story.append(make_table(
        ["Giới hạn hiện tại", "Ảnh hưởng thực tế", "Hướng cải tiến đề xuất"],
        [
            ["Chỉ hỗ trợ 7 nhóm lệnh cơ bản.", "Thiếu CMP, MOV, barrel shifter cho Rm, BL/BX, LDRB/STRB.", "Mở rộng ALU Decoder &amp; NoWrite (Bảng 7.4 Harris); thêm shifter, hỗ trợ BL."],
            ["imem &amp; dmem giới hạn 64 từ, đọc tổ hợp.", "Chương trình &gt;64 lệnh bị cắt địa chỉ; vùng nhớ dữ liệu giới hạn trong 0x00..0xFC.", "Tăng dung lượng bộ nhớ lệnh/dữ liệu và bổ sung Memory-Mapped I/O."],
            ["Kiến trúc Single-Cycle (CPI=1, T_c1 lớn).", "Tần số tối đa bị bó hẹp bởi critical path của LDR.", "Nâng cấp sang Multicycle (Mục 7.4) hoặc 5-stage Pipelined (Mục 7.5)."],
            ["Directed Tests do giới hạn Starter Edition.", "Chưa tự động sinh tổ hợp ngẫu nhiên hàng nghìn chu kỳ.", "Xây dựng Constrained-Random Generator bằng Python hoặc SVA trên QuestaSim."],
        ],
        [48 * mm, 58 * mm, CONTENT_W - 106 * mm], styles,
    ))
    story.append(Paragraph("<i>Bảng 5.2: Tổng hợp giới hạn hiện tại và hướng cải tiến đề xuất.</i>", styles["Caption"]))

    # ==================== CHƯƠNG 6 & TÀI LIỆU THAM KHẢO ====================
    story.append(Paragraph("CHƯƠNG 6: KẾT LUẬN VÀ HƯỚNG DẪN TÁI LẬP MÔ PHỎNG", styles["H1"]))

    story.append(Paragraph("6.1. Kết luận", styles["H2"]))
    add_bullets(story, [
        "<b>Môi trường kiểm chứng:</b> Hoàn thành phân tích lý thuyết, lập kế hoạch kiểm thử và xây dựng testbench phân tầng "
        "SystemVerilog thuần (<code>Driver – Monitor – Golden RefModel – Scoreboard – Coverage</code>) cho CPU ARMv4 Single-Cycle 7 lệnh cơ bản.",
        "<b>Kết quả mô phỏng ModelSim 2020.1:</b> Đạt <b>120/120 Unit Tests PASS</b> (<code>MEM[100]=7</code>) và <b>7/7 System Suites PASSED</b> "
        "với <b>2.238/2.238 phép so sánh (FAIL = 0)</b>, kèm đủ 7 giản đồ sóng ModelSim GUI thực tế và bảng giá trị Hex từng chu kỳ.",
        "<b>Coverage &amp; Mutation Testing:</b> Đạt <b>33/33 tiêu chí Functional Coverage (100.0%)</b> và bắt gọn <b>3/3 lỗi đột biến KILLED</b>.",
    ], styles)

    story.append(Paragraph("6.2. Hướng dẫn tái lập mô phỏng từ đầu", styles["H2"]))
    cmd_cards = [
        (
            f"<b>1. Chế độ Batch CLI</b> — Chạy trong <b>Windows PowerShell / CMD</b> (từ thư mục chứa <code>{folder_name}/</code>):",
            [f"cd {folder_name}", "vsim -c -do \"do run.do; quit -f\""],
        ),
        (
            f"<b>2. Chế độ ModelSim GUI</b> — Mở ModelSim → <i>File → Change Directory</i> chọn <code>{folder_name}/</code>, gõ tại dấu nhắc <code>ModelSim&gt;</code> trong cửa sổ <b>Transcript</b>:",
            ["do run.do"],
        ),
        (
            f"<b>3. Mở lại waveform đã lưu</b> — Chạy trong <b>PowerShell / CMD</b> (đứng trong <code>{folder_name}/</code>) hoặc chọn <i>File → Open</i> trong ModelSim GUI:",
            ["vsim -view testbench/results/waveforms/vsim.wlf"],
        ),
    ]
    for title_html, cmd_lines in cmd_cards:
        story.append(make_command_card(title_html, cmd_lines, styles))
        story.append(Spacer(1, 2.2 * mm))
    add_bullets(story, [
        "<b>Lưu ý biến môi trường PATH:</b> Các lệnh <code>vsim</code> ở Mục 1 và Mục 3 chạy trên PowerShell/CMD yêu cầu "
        "thư mục <code>win32aloem</code> của ModelSim đã được thêm vào <code>PATH</code> của Windows.",
    ], styles)
    story.append(Spacer(1, 2.5 * mm))

    story.append(Paragraph("TÀI LIỆU THAM KHẢO", styles["H1"]))
    refs = [
        "[1] Sarah L. Harris &amp; David Money Harris, <i>Digital Design and Computer Architecture: ARM Edition</i>, Morgan Kaufmann, Elsevier, 2015 (Chương 5–7).",
        "[2] ARM Limited, <i>ARM Architecture Reference Manual (ARMv4)</i> — Tập lệnh Data-Processing, Memory Transfer (LDR/STR) và Branch.",
        "[3] IEEE Std 1800-2017, <i>IEEE Standard for SystemVerilog — Unified Hardware Design, Specification, and Verification Language</i>.",
        "[4] Tài liệu hướng dẫn <i>Project Cuối Kỳ</i>, <i>ModelSim Testbench ARM Tutorial</i> và <i>ARM_Build 2</i> — Học phần Thiết kế số và Vi xử lý (UET).",
    ]
    for r in refs:
        story.append(Paragraph(r, styles["Bullet"]))

    doc.multiBuild(story)
    print(f"[generate_uet_report] Generated: {out_pdf}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate UET ARM Single-Cycle PDF report.")
    parser.add_argument("--config", default="", help="Path to config.json")
    parser.add_argument("--project-dir", default="", help="Path to CLASS.TEAM folder")
    parser.add_argument("--out", default="", help="Output PDF path")
    args = parser.parse_args()
    build_report(config_path=args.config, project_dir=args.project_dir, out_pdf=args.out)
