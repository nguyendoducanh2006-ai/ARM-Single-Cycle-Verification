#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
Tạo tài liệu PDF hệ thống kiến thức ARM Single-Cycle Processor:
  D:\TKS_PROJECT\Tai_Lieu_On_Tap_ARM_Single_Cycle.pdf

Nội dung:
  1. Cấu tạo & chức năng từng thành phần trong mạch (Datapath, Controller, IMEM, DMEM)
     kèm sơ đồ khối vector trực quan.
  2. Mô tả sơ đồ hoạt động bằng ngôn ngữ ARM Assembly + giải thích chi tiết từng dòng code
     (ánh xạ 7 nhóm lệnh lên datapath + walkthrough toàn bộ 23 lệnh chương trình mẫu).
  3. Giải thích chi tiết 7 trường hợp kiểm thử chức năng (mục tiêu, dữ liệu đầu vào,
     kịch bản kiểm thử, và giải thích từng dòng mã Assembly của cả 7 bộ test).
  4. Tổng hợp câu hỏi vấn đáp trọng tâm.
"""

import os
import re
from xml.sax.saxutils import escape

from reportlab.graphics.shapes import Drawing, Line, Polygon, Rect, String
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.pdfmetrics import registerFontFamily
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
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
MARGIN_L = 16 * mm
MARGIN_R = 16 * mm
MARGIN_T = 18 * mm
MARGIN_B = 16 * mm
CONTENT_W = PAGE_W - MARGIN_L - MARGIN_R  # ~178 mm = ~504 pt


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
        path = os.path.join(font_dir, fname)
        if not os.path.isfile(path):
            raise FileNotFoundError(f"Missing required font: {path}")
        pdfmetrics.registerFont(TTFont(name, path))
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
    s["TitleCover"] = ParagraphStyle(
        "TitleCover", fontName="Arial-Bold", fontSize=20, leading=26,
        textColor=NAVY, alignment=TA_CENTER, spaceAfter=6,
    )
    s["SubtitleCover"] = ParagraphStyle(
        "SubtitleCover", fontName="Arial-Bold", fontSize=11.5, leading=16,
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
        "Body", fontName="Arial", fontSize=9.2, leading=13.4,
        textColor=colors.HexColor("#1E293B"), alignment=TA_JUSTIFY, spaceAfter=4.5,
    )
    s["Bullet"] = ParagraphStyle(
        "Bullet", parent=s["Body"], leftIndent=12, firstLineIndent=-8, spaceAfter=2.8,
    )
    s["TableHeader"] = ParagraphStyle(
        "TableHeader", fontName="Arial-Bold", fontSize=8.0, leading=10.5,
        textColor=colors.white, alignment=TA_LEFT,
    )
    s["TableHeaderCenter"] = ParagraphStyle(
        "TableHeaderCenter", parent=s["TableHeader"], alignment=TA_CENTER,
    )
    s["TableCell"] = ParagraphStyle(
        "TableCell", fontName="Arial", fontSize=7.9, leading=10.8,
        textColor=colors.HexColor("#1E293B"), alignment=TA_LEFT,
    )
    s["TableCellCenter"] = ParagraphStyle(
        "TableCellCenter", parent=s["TableCell"], alignment=TA_CENTER,
    )
    s["TableCode"] = ParagraphStyle(
        "TableCode", fontName="Consolas", fontSize=7.5, leading=10.2,
        textColor=colors.HexColor("#0F172A"), alignment=TA_LEFT,
    )
    s["TableCodeCenter"] = ParagraphStyle(
        "TableCodeCenter", parent=s["TableCode"], alignment=TA_CENTER,
    )
    s["CodeBlock"] = ParagraphStyle(
        "CodeBlock", fontName="Consolas", fontSize=7.6, leading=10.4,
        textColor=colors.HexColor("#0F172A"), alignment=TA_LEFT,
    )
    s["Caption"] = ParagraphStyle(
        "Caption", fontName="Arial-Italic", fontSize=8.2, leading=11,
        textColor=MUTED, alignment=TA_CENTER, spaceBefore=2, spaceAfter=7,
    )
    s["CalloutTitle"] = ParagraphStyle(
        "CalloutTitle", fontName="Arial-Bold", fontSize=9.2, leading=12.5,
        textColor=NAVY, spaceAfter=2,
    )
    s["CalloutBody"] = ParagraphStyle(
        "CalloutBody", fontName="Arial", fontSize=8.7, leading=12.3,
        textColor=colors.HexColor("#1E293B"), alignment=TA_JUSTIFY,
    )
    return s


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


def make_table(headers, rows, col_widths, styles, center_cols=None, code_cols=None, font_size=None):
    center_cols = set(center_cols or [])
    code_cols = set(code_cols or [])
    hdr_row = [
        Paragraph(h, styles["TableHeaderCenter"] if idx in center_cols else styles["TableHeader"])
        for idx, h in enumerate(headers)
    ]
    data = [hdr_row]
    for r in rows:
        row_cells = []
        for idx, val in enumerate(r):
            if idx in code_cols:
                st = styles["TableCodeCenter"] if idx in center_cols else styles["TableCode"]
            else:
                st = styles["TableCellCenter"] if idx in center_cols else styles["TableCell"]
            row_cells.append(Paragraph(val, st))
        data.append(row_cells)

    tbl = Table(data, colWidths=col_widths, repeatRows=1)
    tbl_style = [
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("GRID", (0, 0), (-1, -1), 0.45, BORDER),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, ROW_ALT]),
        ("TOPPADDING", (0, 0), (-1, -1), 3.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
        ("LEFTPADDING", (0, 0), (-1, -1), 4.5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4.5),
    ]
    tbl.setStyle(TableStyle(tbl_style))
    return tbl


# ---------------------------------------------------------------------------
# Vector Block Diagrams (ReportLab Drawing)
# ---------------------------------------------------------------------------
def _arrow_h(d: Drawing, x1: float, y: float, x2: float, col=SLATE, lw=1.0):
    d.add(Line(x1, y, x2, y, strokeColor=col, strokeWidth=lw))
    s = 3.5 if x2 > x1 else -3.5
    d.add(Polygon([x2, y, x2 - s, y + 2.3, x2 - s, y - 2.3], fillColor=col, strokeColor=col, strokeWidth=0.2))


def _arrow_v(d: Drawing, x: float, y1: float, y2: float, col=SLATE, lw=1.0):
    d.add(Line(x, y1, x, y2, strokeColor=col, strokeWidth=lw))
    s = 3.5 if y2 > y1 else -3.5
    d.add(Polygon([x, y2, x - 2.3, y2 - s, x + 2.3, y2 - s], fillColor=col, strokeColor=col, strokeWidth=0.2))


def _box(d: Drawing, x: float, y: float, w: float, h: float, title: str, sub: str = "",
         fill=colors.HexColor("#EFF6FF"), stroke=NAVY, title_col=NAVY):
    d.add(Rect(x, y, w, h, rx=3, ry=3, fillColor=fill, strokeColor=stroke, strokeWidth=1.0))
    if sub:
        d.add(String(x + w / 2, y + h * 0.57, title, fontName="Arial-Bold", fontSize=7.4,
                     fillColor=title_col, textAnchor="middle"))
        d.add(String(x + w / 2, y + h * 0.25, sub, fontName="Consolas", fontSize=6.4,
                     fillColor=SLATE, textAnchor="middle"))
    else:
        d.add(String(x + w / 2, y + h / 2 - 2.5, title, fontName="Arial-Bold", fontSize=7.4,
                     fillColor=title_col, textAnchor="middle"))


def _mux(d: Drawing, x: float, y: float, w: float, h: float, label: str, sel: str):
    # Trapezoid MUX
    pts = [x, y, x, y + h, x + w, y + h - 4, x + w, y + 4]
    d.add(Polygon(pts, fillColor=colors.HexColor("#FEF3C7"), strokeColor=WARN_FG, strokeWidth=0.9))
    d.add(String(x + w / 2, y + h / 2 - 2.5, label, fontName="Arial-Bold", fontSize=6.2,
                 fillColor=WARN_FG, textAnchor="middle"))
    d.add(String(x + w / 2, y - 8, sel, fontName="Consolas", fontSize=6.0,
                 fillColor=TEAL, textAnchor="middle"))


def draw_datapath_diagram() -> Drawing:
    W = 500
    H = 262
    d = Drawing(W, H)
    d.add(Rect(2, 2, W - 4, H - 4, rx=4, ry=4, fillColor=colors.HexColor("#FAFCFF"),
               strokeColor=BORDER, strokeWidth=0.8))
    d.add(String(10, H - 14, "SƠ ĐỒ KIẾN TRÚC DATAPATH + BỘ NHỚ (top = arm + imem + dmem)",
                 fontName="Arial-Bold", fontSize=8.4, fillColor=NAVY))

    # 1. PC MUX -> PC REG -> IMEM
    _mux(d, 14, 128, 18, 42, "MUX", "PCSrc")
    _box(d, 44, 130, 32, 38, "PC", "flopr", fill=colors.HexColor("#DBEAFE"))
    _box(d, 98, 126, 48, 46, "IMEM", "64x32 ROM", fill=colors.HexColor("#E0F2FE"), stroke=BLUE)
    _arrow_h(d, 32, 149, 44)
    _arrow_h(d, 76, 149, 98)
    d.add(String(84, 154, "PC", fontName="Consolas", fontSize=5.8, fillColor=NAVY, textAnchor="end"))

    # Adders PC+4 and PC+8
    _box(d, 94, 196, 40, 24, "+4", "pc_add4", fill=colors.HexColor("#F1F5F9"), stroke=SLATE)
    _box(d, 156, 196, 40, 24, "+4", "pc_add8", fill=colors.HexColor("#F1F5F9"), stroke=SLATE)
    d.add(Line(87, 149, 87, 208, strokeColor=SLATE, strokeWidth=0.9))
    _arrow_h(d, 87, 208, 94)
    _arrow_h(d, 134, 208, 156)
    d.add(String(145, 213, "PC+4", fontName="Consolas", fontSize=5.5, fillColor=SLATE, textAnchor="middle"))
    # PC+4 loop back to pc_mux d0
    d.add(Line(145, 208, 145, 238, strokeColor=BLUE, strokeWidth=0.85))
    d.add(Line(145, 238, 8, 238, strokeColor=BLUE, strokeWidth=0.85))
    d.add(Line(8, 238, 8, 158, strokeColor=BLUE, strokeWidth=0.85))
    _arrow_h(d, 8, 158, 14, col=BLUE, lw=0.85)

    # PC+8 into RegFile r15
    d.add(Line(196, 208, 224, 208, strokeColor=SLATE, strokeWidth=0.85))
    _arrow_v(d, 224, 208, 178)
    d.add(String(210, 213, "PC+8", fontName="Consolas", fontSize=5.5, fillColor=SLATE, textAnchor="middle"))

    # Instr bus split
    d.add(Line(146, 149, 164, 149, strokeColor=NAVY, strokeWidth=1.1))
    d.add(String(155, 155, "Instr", fontName="Consolas-Bold", fontSize=5.6, fillColor=NAVY, textAnchor="middle"))
    d.add(Line(164, 68, 164, 186, strokeColor=NAVY, strokeWidth=1.0))

    # RA1 MUX, RA2 MUX -> RegFile
    _mux(d, 176, 150, 16, 28, "M1", "RegSrc[0]")
    _mux(d, 176, 108, 16, 28, "M2", "RegSrc[1]")
    _arrow_h(d, 164, 170, 176)
    _arrow_h(d, 164, 128, 176)
    d.add(String(170, 174, "Rn", fontName="Consolas", fontSize=5.4, fillColor=SLATE, textAnchor="middle"))
    d.add(String(170, 132, "Rm", fontName="Consolas", fontSize=5.4, fillColor=SLATE, textAnchor="middle"))

    _box(d, 202, 106, 54, 72, "RegFile", "15x32-bit", fill=colors.HexColor("#DBEAFE"))
    _arrow_h(d, 192, 164, 202)
    _arrow_h(d, 192, 122, 202)

    # Extend block shifted right so RF wd3 wire at x=212 passes cleanly
    _box(d, 222, 50, 52, 34, "Extend", "ImmSrc", fill=colors.HexColor("#ECFDF5"), stroke=TEAL, title_col=TEAL)
    _arrow_h(d, 164, 68, 222)
    d.add(String(188, 72, "Instr[23:0]", fontName="Consolas", fontSize=5.4, fillColor=SLATE, textAnchor="middle"))

    # SrcB MUX & ALU
    _mux(d, 290, 82, 18, 36, "MUX", "ALUSrc")
    _box(d, 322, 98, 46, 60, "ALU", "ALUControl", fill=colors.HexColor("#E0E7FF"), stroke=NAVY)
    _arrow_h(d, 256, 146, 322)
    d.add(String(289, 150, "SrcA", fontName="Consolas", fontSize=6.0, fillColor=NAVY, textAnchor="middle"))

    d.add(Line(256, 118, 270, 118, strokeColor=SLATE, strokeWidth=1.0))
    d.add(Line(270, 118, 270, 108, strokeColor=SLATE, strokeWidth=0.9))
    _arrow_h(d, 270, 108, 290)
    d.add(Line(274, 67, 282, 67, strokeColor=TEAL, strokeWidth=0.9))
    d.add(Line(282, 67, 282, 90, strokeColor=TEAL, strokeWidth=0.9))
    _arrow_h(d, 282, 90, 290, col=TEAL, lw=0.9)
    d.add(Line(308, 100, 315, 100, strokeColor=SLATE, strokeWidth=1.0))
    d.add(Line(315, 100, 315, 113, strokeColor=SLATE, strokeWidth=1.0))
    _arrow_h(d, 315, 113, 322)

    # ALUFlags up to Controller
    _arrow_v(d, 345, 158, 188, col=TEAL, lw=1.0)
    d.add(String(345, 192, "ALUFlags {N,Z,C,V} -> Controller", fontName="Consolas", fontSize=5.8,
                 fillColor=TEAL, textAnchor="middle"))

    # DMEM
    _box(d, 388, 86, 52, 58, "DMEM", "64x32 RAM", fill=colors.HexColor("#E0F2FE"), stroke=BLUE)
    _arrow_h(d, 368, 126, 388)
    d.add(String(378, 132, "Addr", fontName="Consolas", fontSize=5.5, fillColor=NAVY, textAnchor="middle"))
    # WriteData to DMEM wd
    d.add(Line(270, 118, 270, 34, strokeColor=SLATE, strokeWidth=0.85))
    d.add(Line(270, 34, 378, 34, strokeColor=SLATE, strokeWidth=0.85))
    d.add(String(324, 38, "WriteData (RD2)", fontName="Consolas", fontSize=5.5, fillColor=SLATE, textAnchor="middle"))
    d.add(Line(378, 34, 378, 100, strokeColor=SLATE, strokeWidth=0.85))
    _arrow_h(d, 378, 100, 388)
    d.add(String(388, 150, "MemWrite", fontName="Consolas", fontSize=5.6, fillColor=TEAL, textAnchor="start"))
    _arrow_v(d, 414, 160, 144, col=TEAL, lw=0.9)

    # Result MUX
    _mux(d, 458, 104, 18, 40, "MUX", "MemtoReg")
    _arrow_h(d, 440, 114, 458)
    d.add(Line(377, 126, 377, 172, strokeColor=NAVY, strokeWidth=0.9))
    d.add(Line(377, 172, 450, 172, strokeColor=NAVY, strokeWidth=0.9))
    d.add(Line(450, 172, 450, 136, strokeColor=NAVY, strokeWidth=0.9))
    _arrow_h(d, 450, 136, 458, col=NAVY, lw=0.9)

    # Result feedback to RegFile wd3 (at x=212, cleanly left of Extend) and pc_mux d1
    d.add(Line(476, 124, 490, 124, strokeColor=NAVY, strokeWidth=1.1))
    d.add(String(483, 130, "Result", fontName="Consolas-Bold", fontSize=5.8, fillColor=NAVY, textAnchor="middle"))
    d.add(Line(490, 124, 490, 18, strokeColor=NAVY, strokeWidth=1.0))
    d.add(Line(490, 18, 4, 18, strokeColor=NAVY, strokeWidth=1.0))
    d.add(Line(4, 18, 4, 138, strokeColor=NAVY, strokeWidth=1.0))
    _arrow_h(d, 4, 138, 14, col=NAVY, lw=1.0)
    d.add(Line(212, 18, 212, 106, strokeColor=NAVY, strokeWidth=0.9))
    _arrow_v(d, 212, 90, 106, col=NAVY, lw=0.9)
    d.add(String(224, 22, "Result -> RF wd3 (RegWrite) & PCNext (PCSrc)", fontName="Consolas", fontSize=5.6,
                 fillColor=NAVY, textAnchor="start"))

    _box(d, 260, 212, 224, 34, "Controller (xem Hình 2)", "Instr[31:12], ALUFlags -> Control Signals",
         fill=colors.HexColor("#F0FDF4"), stroke=TEAL, title_col=TEAL)
    return d


def draw_controller_diagram() -> Drawing:
    W = 500
    H = 148
    d = Drawing(W, H)
    d.add(Rect(2, 2, W - 4, H - 4, rx=4, ry=4, fillColor=colors.HexColor("#FAFCFF"),
               strokeColor=BORDER, strokeWidth=0.8))
    d.add(String(10, H - 13, "SƠ ĐỒ KIẾN TRÚC CONTROLLER (decoder + condlogic)",
                 fontName="Arial-Bold", fontSize=8.2, fillColor=NAVY))

    # Inputs on left
    d.add(String(10, 110, "Instr[27:26] (Op)", fontName="Consolas", fontSize=5.9, fillColor=NAVY))
    d.add(String(10, 94,  "Instr[25:20] (Funct)", fontName="Consolas", fontSize=5.9, fillColor=NAVY))
    d.add(String(10, 76,  "Instr[15:12] (Rd)", fontName="Consolas", fontSize=5.9, fillColor=NAVY))
    d.add(String(10, 42,  "Instr[31:28] (Cond)", fontName="Consolas", fontSize=5.9, fillColor=TEAL))
    d.add(String(10, 22,  "ALUFlags {N,Z,C,V}", fontName="Consolas", fontSize=5.9, fillColor=TEAL))

    # Decoder blocks
    _box(d, 98, 84, 78, 44, "Main Decoder", "Op, Funct[5,0]", fill=colors.HexColor("#DBEAFE"))
    _box(d, 192, 90, 76, 36, "ALU Decoder", "ALUOp, Funct[4:1]", fill=colors.HexColor("#E0E7FF"))
    _box(d, 192, 56, 76, 26, "PC Logic", "(Rd==15)&RegW|Br", fill=colors.HexColor("#EFF6FF"))

    _arrow_h(d, 80, 112, 98)
    _arrow_h(d, 80, 96, 98)
    _arrow_h(d, 80, 69, 192)
    _arrow_h(d, 176, 112, 192)
    _arrow_h(d, 176, 94, 192)

    # Condlogic blocks
    _box(d, 98, 12, 78, 28, "Flag Regs (N,Z,C,V)", "2x flopenr #(2)", fill=colors.HexColor("#ECFDF5"), stroke=TEAL, title_col=TEAL)
    _box(d, 192, 14, 76, 32, "CondCheck", "15 mã Cond -> CondEx", fill=colors.HexColor("#ECFDF5"), stroke=TEAL, title_col=TEAL)
    _arrow_h(d, 82, 24, 98, col=TEAL)
    _arrow_h(d, 176, 24, 192, col=TEAL)
    d.add(Line(84, 44, 186, 44, strokeColor=TEAL, strokeWidth=0.9))
    _arrow_v(d, 186, 44, 36, col=TEAL)

    # AND gating box
    _box(d, 294, 28, 76, 88, "Cổng AND", "Signal & CondEx", fill=colors.HexColor("#FEF3C7"), stroke=WARN_FG, title_col=WARN_FG)
    _arrow_h(d, 268, 69, 294)
    _arrow_h(d, 268, 102, 294)
    d.add(Line(268, 30, 284, 30, strokeColor=TEAL, strokeWidth=1.0))
    _arrow_h(d, 284, 42, 294, col=TEAL)
    d.add(String(278, 20, "CondEx", fontName="Consolas", fontSize=5.8, fillColor=TEAL, textAnchor="middle"))

    # Outputs on right
    outputs = [
        (120, "RegSrc[1:0], ImmSrc[1:0]", BLUE, 268),
        (104, "ALUSrc, MemtoReg, ALUControl", BLUE, 268),
        (84,  "PCSrc     = PCS & CondEx", NAVY, 370),
        (68,  "RegWrite  = RegW & CondEx", NAVY, 370),
        (52,  "MemWrite  = MemW & CondEx", NAVY, 370),
        (36,  "FlagWrite = FlagW & {2{CondEx}}", TEAL, 370),
    ]
    for y, lbl, col, x_start in outputs:
        _arrow_h(d, x_start, y, 382, col=col)
        d.add(String(386, y - 2.3, lbl, fontName="Consolas", fontSize=5.7, fillColor=col))

    return d


# ---------------------------------------------------------------------------
# Parse .asm files and enrich with line-by-line Vietnamese explanations
# ---------------------------------------------------------------------------
def parse_asm_file(path: str):
    rows = []
    pat = re.compile(r"^\s*([0-9A-Fa-f]{2}):\s+([0-9A-Fa-f]{8})\s+(.+?)\s*(?:;\s*(.*))?$")
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            m = pat.match(line)
            if m:
                rows.append({
                    "pc": "0x" + m.group(1).upper(),
                    "hex": m.group(2).upper(),
                    "asm": m.group(3).strip(),
                    "cmt": (m.group(4) or "").strip(),
                })
    return rows


LINE_NOTES = {
    "test_textbook": {
        "0x00": "Khởi tạo R0 = R15 - R15 = 0. Vì regfile không có chân reset, dùng trick R15 đọc = PC+8 = 8 trừ chính nó (8-8=0), ALUControl=01, RegWrite=1.",
        "0x04": "Data-processing immediate (I=1, ALUSrc=1): R2 = R0 + 5 = 5. Extend mở rộng không dấu imm8=0x05.",
        "0x08": "Data-processing immediate: R3 = R0 + 12 = 12 (0x0C). Chuẩn bị thanh ghi nền cho phép tính và STR sau này.",
        "0x0C": "Phép trừ với hằng số (ALUControl=01, ALUSrc=1): R7 = R3 - 9 = 12 - 9 = 3.",
        "0x10": "Phép OR từng bit dạng thanh ghi (ALUSrc=0, ALUControl=11): R4 = R7 | R2 = 3 | 5 = 0b011 | 0b101 = 7.",
        "0x14": "Phép AND từng bit dạng thanh ghi (ALUSrc=0, ALUControl=10): R5 = R3 & R4 = 12 & 7 = 0b1100 & 0b0111 = 4.",
        "0x18": "Cộng hai thanh ghi (ALUControl=00, ALUSrc=0): R5 = R5 + R4 = 4 + 7 = 11.",
        "0x1C": "Trừ có cập nhật cờ (S=1, FlagW=11): R8 = R5 - R7 = 11 - 3 = 8. Đặt Flags = {N=0, Z=0, C=1, V=0}.",
        "0x20": "Rẽ nhánh có điều kiện Cond=0000 (EQ): kiểm tra Z=1. Vì Z=0 nên CondEx=0 -> PCSrc=0 (NOT TAKEN), PC đi tiếp tới 0x24.",
        "0x24": "Trừ có cập nhật cờ: R8 = R3 - R4 = 12 - 7 = 5. Đặt Flags = {N=0, Z=0, C=1, V=0} (N==V nên điều kiện GE đúng).",
        "0x28": "Nhánh Cond=1010 (GE: N==V): vì N=0==V=0 nên CondEx=1 -> PCSrc=1 (TAKEN). PC = (0x28+8) + (0<<2) = 0x30, nhảy qua 0x2C.",
        "0x2C": "Lệnh bẫy: đã bị nhảy qua bởi BGE. Nếu CPU nhảy sai, R5 bị xóa về 0 và chương trình sẽ sai ở bước sau.",
        "0x30": "Nhãn AROUND: R8 = R7 - R2 = 3 - 5 = -2 (0xFFFFFFFE). Đặt N=1, Z=0, C=0, V=0 (N!=V nên điều kiện LT đúng).",
        "0x34": "Lệnh DP có điều kiện Cond=1011 (LT: N!=V): CondEx=1 -> R7 = R5 + 1 = 11 + 1 = 12.",
        "0x38": "Phép trừ thanh ghi: R7 = R7 - R2 = 12 - 5 = 7.",
        "0x3C": "Ghi bộ nhớ (Op=01, Funct[0]=0): RegSrc[1]=1 đọc Rd=R7 (=7) ra WriteData; ALU cộng R3 (12) + 84 = 96 (0x60); MemWrite=1 ghi DMEM[96]=7.",
        "0x40": "Đọc bộ nhớ (Op=01, Funct[0]=1): ALU cộng R0 (0) + 96 = 96 (0x60); MemtoReg=1, RegWrite=1 nạp DMEM[96] (=7) vào R2.",
        "0x44": "Ghi trực tiếp vào R15 (PC): Rd=15 kích hoạt PCS=1. SrcA đọc R15 = PC+8 = 0x4C, cộng R0=0 -> Result=0x4C ghi vào PC, nhảy qua lệnh 0x48.",
        "0x48": "Lệnh bẫy: bị bỏ qua nhờ lệnh ADD R15, R15, R0 ghi PC = 0x4C.",
        "0x4C": "Nhánh không điều kiện Cond=1110 (AL): imm24=+1 -> PC = (0x4C+8) + (1<<2) = 0x54 + 4 = 0x58 (nhãn END), bỏ qua 0x50 và 0x54.",
        "0x50": "Lệnh bẫy 1 sau nhánh B END (bị bỏ qua).",
        "0x54": "Lệnh bẫy 2 sau nhánh B END (bị bỏ qua).",
        "0x58": "Nhãn END: STR R2, [R0, #100] ghi giá trị R2 = 7 vào địa chỉ DMEM[100] (0x64). Mốc sentinel báo hoàn thành mô phỏng.",
    },
    "test_add_sub": {
        "0x00": "Đặt R0 = 0 (R15 - R15) làm gốc địa chỉ cho toàn bộ chương trình.",
        "0x04": "Đọc mẫu biên DMEM[0] = 0x00000000 (số 0) vào R1.",
        "0x08": "Đọc mẫu biên DMEM[4] = 0x7FFFFFFF (số dương lớn nhất INT_MAX) vào R2.",
        "0x0C": "Đọc mẫu biên DMEM[8] = 0x80000000 (số âm nhỏ nhất INT_MIN) vào R3.",
        "0x10": "Đọc mẫu biên DMEM[12] = 0xFFFFFFFF (-1 bù 2) vào R4.",
        "0x14": "Đọc mẫu biên DMEM[16] = 0x00000001 (+1) vào R5.",
        "0x18": "Đọc mẫu biên DMEM[20] = 0xFFFFFFFB (-5) vào R6.",
        "0x1C": "Đọc mẫu biên DMEM[24] = 0x00000005 (+5) vào R7.",
        "0x20": "Kiểm tra cộng hai số 0 (immediate): 0 + 0 = 0; đặt cờ Z=1, C=0, V=0.",
        "0x24": "Kiểm tra cộng số dương với 0 (register): 5 + 0 = 5; cờ N=0, Z=0.",
        "0x28": "Kiểm tra trừ số 0 cho 0 (immediate): 0 - 0 = 0; trong phép trừ ARM không mượn nên C=1, Z=1.",
        "0x2C": "Kiểm tra hai toán hạng dương bằng nhau: 5 - 5 = 0 (Z=1, C=1).",
        "0x30": "Kiểm tra hai toán hạng âm bằng nhau: (-5) - (-5) = 0 (Z=1, C=1).",
        "0x34": "Cộng hai số trái dấu triệt tiêu nhau: (-5) + (+5) = 0 (S=0 giữ nguyên cờ cũ).",
        "0x38": "Cộng số âm với immediate dương: (-5) + 10 = +5.",
        "0x3C": "Trừ 0 cho immediate dương tạo số âm: 0 - 5 = 0xFFFFFFFB (-5).",
        "0x40": "Trừ có mượn (borrow): 1 - 2 = 0xFFFFFFFF (-1); đặt N=1, C=0 (có mượn).",
        "0x44": "Lưu kết quả 0xFFFFFFFF ra DMEM[32] để Scoreboard kiểm tra DMEM.",
        "0x48": "Tràn số có dấu khi cộng (+): 0x7FFFFFFF + 1 = 0x80000000; đặt N=1, V=1 (Overflow).",
        "0x4C": "Lưu kết quả tràn cộng 0x80000000 ra DMEM[36].",
        "0x50": "Tràn số có dấu khi trừ (-): 0x80000000 - 1 = 0x7FFFFFFF; đặt C=1, V=1.",
        "0x54": "Lưu kết quả tràn trừ 0x7FFFFFFF ra DMEM[40].",
        "0x58": "Đọc DMEM[28] = 0xFFFFFFFE (-2) vào R11.",
        "0x5C": "Tràn số khi trừ số âm cho INT_MAX: (-2) - 0x7FFFFFFF = 0x7FFFFFFF (V=1).",
        "0x60": "Lưu kết quả 0x7FFFFFFF ra DMEM[44].",
        "0x64": "Cộng gây nhớ C=1 (unsigned wrap-around): 0xFFFFFFFF + 1 = 0 (Z=1, C=1, V=0).",
        "0x68": "Lưu kết quả 0x00000000 ra DMEM[48].",
        "0x6C": "Cộng immediate gây nhớ C=1: 0xFFFFFFFF + 10 = 9 (C=1, V=0).",
        "0x70": "Lưu kết quả 0x00000009 ra DMEM[52].",
        "0x74": "Ghi mã định danh hoàn thành 0xA1 vào R14.",
        "0x78": "Ghi sentinel 0xA1 ra DMEM[252] báo Testbench dừng và kiểm tra toàn bộ RF/DMEM.",
        "0x7C": "Vòng lặp tự dừng (B .) giữ PC cố định nếu chưa ngắt mô phỏng.",
    },
    "test_logic": {
        "0x00": "Khởi tạo R0 = 0.",
        "0x04": "Nạp mẫu toàn bit 0: R1 = 0x00000000.",
        "0x08": "Nạp mẫu toàn bit 1: R2 = 0xFFFFFFFF.",
        "0x0C": "Nạp mẫu xen kẽ 0101...: R3 = 0x55555555.",
        "0x10": "Nạp mẫu xen kẽ 1010...: R4 = 0xAAAAAAAA.",
        "0x14": "Nạp mẫu chỉ bit thấp nhất bằng 1: R5 = 0x00000001.",
        "0x18": "Nạp mẫu chỉ bit cao nhất bằng 1: R6 = 0x80000000.",
        "0x1C": "Nạp mẫu nửa byte xen kẽ: R7 = 0x0F0F0F0F.",
        "0x20": "ANDS giữa toàn 0 và toàn 1 -> kết quả 0x00000000, cờ Z=1 (FlagW=10 chỉ cập nhật N,Z).",
        "0x24": "ORRS giữa toàn 0 và toàn 1 -> kết quả 0xFFFFFFFF, cờ N=1.",
        "0x28": "ANDS hai mẫu xen kẽ bù nhau (0x55555555 & 0xAAAAAAAA) -> 0 (Z=1).",
        "0x2C": "ORRS hai mẫu xen kẽ bù nhau -> 0xFFFFFFFF (N=1).",
        "0x30": "AND toàn 1 với chỉ bit LSB=1 -> 0x00000001.",
        "0x34": "ANDS toàn 1 với chỉ bit MSB=1 -> 0x80000000 (N=1).",
        "0x38": "ORR hai mẫu đơn bit (LSB | MSB) -> 0x80000001.",
        "0x3C": "AND dạng immediate 8-bit: 0x0F0F0F0F & 0x000000FF = 0x0000000F.",
        "0x40": "ORR dạng immediate 8-bit: 0x0F0F0F0F | 0x000000F0 = 0x0F0F0FFF.",
        "0x44": "ANDS với immediate 0: 1 & 0 = 0 (Z=1).",
        "0x48": "ORRS với immediate 0xAA: 0 | 0xAA = 0x000000AA (Z=0).",
        "0x4C": "AND hai toán hạng giống hệt nhau: R3 & R3 = 0x55555555.",
        "0x50": "ORR hai toán hạng giống hệt nhau: R4 | R4 = 0xAAAAAAAA.",
        "0x54": "Lưu 0x55555555 ra DMEM[32].",
        "0x58": "Lưu 0xAAAAAAAA ra DMEM[36].",
        "0x5C": "Lưu 0x0000000F ra DMEM[40].",
        "0x60": "Lưu 0x0F0F0FFF ra DMEM[44].",
        "0x64": "Lưu 0x000000AA ra DMEM[48].",
        "0x68": "Nạp mã sentinel 0xA2 vào R14.",
        "0x6C": "Ghi sentinel 0xA2 ra DMEM[252].",
        "0x70": "Vòng lặp tự dừng (B .).",
    },
    "test_memory": {
        "0x00": "Khởi tạo R0 = 0.",
        "0x04": "LDR địa chỉ 0: đọc dữ liệu 0x00000000 từ DMEM[0] vào R1.",
        "0x08": "LDR địa chỉ 4: đọc 0xCAFEBABE vào R2.",
        "0x0C": "LDR địa chỉ 8: đọc 0x12345678 vào R3.",
        "0x10": "LDR địa chỉ 12: đọc 0xDEADBEEF vào R4.",
        "0x14": "Tạo thanh ghi địa chỉ nền khác 0: R5 = 32 (0x20).",
        "0x18": "Tạo giá trị mới R6 = 0xCAFEBABE + 1 = 0xCAFEBABF.",
        "0x1C": "STR dùng base R0=0, offset=16: ghi 0xCAFEBABE vào DMEM[16].",
        "0x20": "STR dùng base R0=0, offset=20: ghi 0x12345678 vào DMEM[20].",
        "0x24": "STR dùng base R5=32, offset=0: ghi 0xDEADBEEF vào DMEM[32].",
        "0x28": "STR dùng base R5=32, offset=4: ghi 0xCAFEBABF vào DMEM[36].",
        "0x2C": "Chuẩn bị giá trị ghi đè R7 = 0x0000005A.",
        "0x30": "GHI ĐÈ DMEM[16]: STR R7 đè giá trị mới 0x5A lên 0xCAFEBABE cũ.",
        "0x34": "Tính giá trị ghi đè R8 = R4 - R3 = 0xCC796877.",
        "0x38": "GHI ĐÈ DMEM[32]: STR R8 đè 0xCC796877 lên 0xDEADBEEF cũ.",
        "0x3C": "ĐỌC LẠI (RAW) DMEM[16] vào R9 -> phải nhận được giá trị mới 0x0000005A.",
        "0x40": "ĐỌC LẠI DMEM[20] vào R10 -> 0x12345678.",
        "0x44": "ĐỌC LẠI DMEM[32] vào R11 -> phải nhận được giá trị mới 0xCC796877.",
        "0x48": "ĐỌC LẠI DMEM[36] vào R12 -> 0xCAFEBABF.",
        "0x4C": "Đối chiếu ngay bằng CPU: SUBS R13, R9, R7 = 0 (Z=1 xác nhận đọc lại đúng).",
        "0x50": "Nạp mã sentinel 0xA3 vào R14.",
        "0x54": "Ghi sentinel 0xA3 ra DMEM[252].",
        "0x58": "Vòng lặp tự dừng (B .).",
    },
    "test_branch": {
        "0x00": "Khởi tạo R0 = 0.",
        "0x04": "Đặt R1 = 5.",
        "0x08": "Đặt R2 = 5.",
        "0x0C": "Khởi tạo biến kiểm tra R3 = 0.",
        "0x10": "SUBS R4, R1, R2 = 5 - 5 = 0 -> bật cờ Z=1.",
        "0x14": "BEQ TAKEN: Cond=0000 (EQ), Z=1 -> PCSrc=1, nhảy tới (0x14+8) + (1<<2) = 0x20, vượt qua 2 bẫy.",
        "0x18": "Lệnh bẫy 1 (+99): phải bị nhảy qua.",
        "0x1C": "Lệnh bẫy 2 (+99): phải bị nhảy qua.",
        "0x20": "Nhảy thành công tới đây: R3 = 0 + 1 = 1.",
        "0x24": "SUBS R4, R1, #3 = 5 - 3 = 2 -> đặt Z=0, N=0, V=0.",
        "0x28": "BEQ NOT TAKEN: vì Z=0 nên CondEx=0, PCSrc=0, CPU đi thẳng xuống 0x2C.",
        "0x2C": "Thực thi nhánh không nhảy: R3 = 1 + 2 = 3.",
        "0x30": "B (không điều kiện, imm24=0): PC = (0x30+8) + 0 = 0x38, nhảy qua bẫy 0x34.",
        "0x34": "Lệnh bẫy (+99): bị bỏ qua bởi lệnh B.",
        "0x38": "BGE TAKEN (N=0 == V=0): nhảy tới 0x40, vượt qua bẫy 0x3C.",
        "0x3C": "Lệnh bẫy (+99): bị bỏ qua bởi BGE.",
        "0x40": "SUBS R4, R0, #4 = -4 -> đặt N=1, V=0 (N != V).",
        "0x44": "BLT TAKEN (N != V): nhảy tới 0x4C, vượt qua bẫy 0x48.",
        "0x48": "Lệnh bẫy (+99): bị bỏ qua bởi BLT.",
        "0x4C": "Khởi tạo bộ đếm vòng lặp R5 = 3.",
        "0x50": "Thân vòng lặp: R3 = R3 + 10 (lặp 3 lần -> tăng thêm 30, tổng R3 = 33 = 0x21).",
        "0x54": "Giảm bộ đếm: SUBS R5, R5, #1 (R5 lần lượt là 2, 1, 0).",
        "0x58": "NHẢY LÙI BNE (imm24 = 0xFFFFFC = -4): khi R5!=0 (Z=0) nhảy lùi về (0x58+8) - 16 = 0x50; lần 3 (Z=1) thoát vòng lặp.",
        "0x5C": "Lưu kết quả tích lũy R3 = 33 (0x21) ra DMEM[0].",
        "0x60": "Nạp mã sentinel 0xA4 vào R14.",
        "0x64": "Ghi sentinel 0xA4 ra DMEM[252].",
        "0x68": "Vòng lặp tự dừng (B .).",
    },
    "test_integration": {
        "0x00": "Khởi tạo R0 = 0.",
        "0x04": "LDR R1 = DMEM[0] (= 20) — nạp đầu vào thứ nhất.",
        "0x08": "LDR R2 = DMEM[4] (= 15) — nạp đầu vào thứ hai.",
        "0x0C": "ADD phụ thuộc R1, R2: R3 = 20 + 15 = 35.",
        "0x10": "SUB phụ thuộc R3: R4 = 35 - 5 = 30.",
        "0x14": "AND phụ thuộc R4: R5 = 30 & 0x0F = 14.",
        "0x18": "ORR phụ thuộc R5: R6 = 14 | 0x10 = 30 (0x1E).",
        "0x1C": "STR lưu R6 (=30) ra DMEM[16].",
        "0x20": "LDR đọc lại DMEM[16] vào R7 (=30).",
        "0x24": "SUBS R8, R7, #20 = 10 -> Z=0 (không bằng 20).",
        "0x28": "BEQ NOT TAKEN (vì Z=0): đi tiếp xuống 0x2C.",
        "0x2C": "ADD R7, R7, R8 = 30 + 10 = 40 (phụ thuộc R7 và R8).",
        "0x30": "SUBS R9, R7, #40 = 0 -> bật Z=1.",
        "0x34": "BEQ TAKEN (vì Z=1): nhảy qua bẫy 0x38 tới 0x3C.",
        "0x38": "Lệnh bẫy (+99): bị bỏ qua nhờ BEQ TAKEN.",
        "0x3C": "STR lưu R7 (=40) ra DMEM[20].",
        "0x40": "B nhảy tiến qua bẫy 0x44 tới 0x48.",
        "0x44": "Lệnh bẫy (+88): bị bỏ qua nhờ B.",
        "0x48": "LDR đọc lại DMEM[20] vào R10 (=40).",
        "0x4C": "ADD tạo mã kết thúc: R14 = 40 + 125 (0x7D) = 165 (0xA5).",
        "0x50": "Ghi sentinel 0xA5 ra DMEM[252].",
        "0x54": "Vòng lặp tự dừng (B .).",
    },
    "test_reset_seq": {
        "0x00": "Chu kỳ 1: Khởi tạo R0 = 0.",
        "0x04": "Chu kỳ 2: R1 = 0 + 1 = 1.",
        "0x08": "Chu kỳ 3: SUBS R2, R1, #2 = -1 -> đặt thanh ghi cờ Flags = 1000 (N=1).",
        "0x0C": "Chu kỳ 4: ADD R2, R1, #2 = 3 (S=0 nên Flags giữ nguyên 1000).",
        "0x10": "Chu kỳ 5: ADD R3, R2, #3 = 6.",
        "0x14": "Chu kỳ 6: STR R1 (=1) ra DMEM[0]. Sau cạnh lên chu kỳ 6, PC=0x18, Flags=1000 -> Testbench phát xung reset=1 trong 2 chu kỳ!",
        "0x18": "Sau khi nhả reset, CPU chạy lại từ PC=0x00; khi đi tới 0x18 ghi R2=3 ra DMEM[4].",
        "0x1C": "Ghi R3 = 6 ra DMEM[8].",
        "0x20": "R4 = 6 + 4 = 10.",
        "0x24": "Ghi R4 = 10 ra DMEM[12].",
        "0x28": "R5 = 10 + 5 = 15.",
        "0x2C": "Ghi R5 = 15 ra DMEM[16].",
        "0x30": "Đọc lại DMEM[8] vào R6 (=6).",
        "0x34": "R7 = 15 + 6 = 21.",
        "0x38": "R8 = 21 & 0x0F = 5.",
        "0x3C": "R9 = 5 | 0xA0 = 0xA5.",
        "0x40": "Nạp mã sentinel 0xA6 vào R14.",
        "0x44": "Ghi sentinel 0xA6 ra DMEM[252].",
        "0x48": "Vòng lặp tự dừng (B .).",
    },
}


# ---------------------------------------------------------------------------
# Page Header / Footer Canvas
# ---------------------------------------------------------------------------
def on_cover_page(canvas, doc):
    canvas.saveState()
    canvas.setStrokeColor(NAVY)
    canvas.setLineWidth(1.5)
    canvas.rect(12 * mm, 12 * mm, PAGE_W - 24 * mm, PAGE_H - 24 * mm)
    canvas.setStrokeColor(BLUE)
    canvas.setLineWidth(0.6)
    canvas.rect(14 * mm, 14 * mm, PAGE_W - 28 * mm, PAGE_H - 28 * mm)
    canvas.restoreState()


def on_later_pages(canvas, doc):
    canvas.saveState()
    canvas.setStrokeColor(BORDER)
    canvas.setLineWidth(0.5)
    canvas.line(MARGIN_L, PAGE_H - 13 * mm, PAGE_W - MARGIN_R, PAGE_H - 13 * mm)
    canvas.line(MARGIN_L, 12 * mm, PAGE_W - MARGIN_R, 12 * mm)
    canvas.setFont("Arial-Italic", 8.0)
    canvas.setFillColor(MUTED)
    canvas.drawString(MARGIN_L, PAGE_H - 11.2 * mm,
                      "Tài liệu ôn tập ARM Single-Cycle Processor — Cấu tạo mạch, ARM Assembly & 7 Test Suites")
    canvas.drawRightString(PAGE_W - MARGIN_R, 8.2 * mm, f"Trang {doc.page}")
    canvas.drawString(MARGIN_L, 8.2 * mm, "Môn học: Thiết kế số và Vi xử lý (Harris & Harris Ch. 5–7)")
    canvas.restoreState()


# ---------------------------------------------------------------------------
# Document Builder
# ---------------------------------------------------------------------------
def build_pdf(out_pdf: str, tests_dir: str):
    register_fonts()
    styles = build_styles()

    doc = BaseDocTemplate(
        out_pdf,
        pagesize=A4,
        leftMargin=MARGIN_L,
        rightMargin=MARGIN_R,
        topMargin=MARGIN_T,
        bottomMargin=MARGIN_B,
        title="Hệ thống kiến thức ARM Single-Cycle Processor & 7 Trường hợp kiểm thử",
    )
    frame_cover = Frame(MARGIN_L, MARGIN_B, CONTENT_W, PAGE_H - MARGIN_T - MARGIN_B, id="cover")
    frame_body = Frame(MARGIN_L, MARGIN_B, CONTENT_W, PAGE_H - MARGIN_T - MARGIN_B, id="body")
    doc.addPageTemplates([
        PageTemplate(id="Cover", frames=[frame_cover], onPage=on_cover_page),
        PageTemplate(id="Body", frames=[frame_body], onPage=on_later_pages),
    ])

    story = []

    # =========================================================================
    # TRANG BÌA / TÓM TẮT
    # =========================================================================
    story.append(Spacer(1, 22 * mm))
    story.append(Paragraph("HỌC PHẦN: THIẾT KẾ SỐ VÀ VI XỬ LÝ", styles["SubtitleCover"]))
    story.append(Spacer(1, 4 * mm))
    story.append(Paragraph("TÀI LIỆU HỆ THỐNG KIẾN THỨC<br/>ARM SINGLE-CYCLE PROCESSOR", styles["TitleCover"]))
    story.append(Spacer(1, 4 * mm))
    story.append(Paragraph(
        "Cấu tạo &amp; chức năng từng thành phần mạch (Harris &amp; Harris Chương 5–7),<br/>"
        "Mô tả sơ đồ bằng ARM Assembly Code (giải thích từng dòng lệnh)<br/>"
        "và Phân tích chi tiết 7 trường hợp kiểm thử chức năng",
        styles["SubtitleCover"],
    ))
    story.append(Spacer(1, 10 * mm))

    meta_rows = [
        ["Thiết kế đối tượng (DUT)", "CPU ARM Single-Cycle 32-bit (<font name='Consolas'>single_cycle_arm_ch7.sv</font>, <font name='Consolas'>top.sv</font>, <font name='Consolas'>imem.sv</font>, <font name='Consolas'>dmem.sv</font>)"],
        ["Tập lệnh hỗ trợ (7 nhóm)", "ADD, SUB, AND, ORR (imm/reg, S-bit), LDR, STR, B / BEQ / B&lt;cond&gt;"],
        ["Giáo trình nền tảng", "Digital Design and Computer Architecture – ARM Edition (Chương 5, 6, 7)"],
        ["Kết quả kiểm chứng thực tế", "ModelSim 20.1: 120/120 Unit Checks + 7/7 Suites (2.238/2.238 checks, Coverage 33/33 = 100%)"],
        ["Tổng hợp mạch Quartus", "Quartus Prime 20.1 (Cyclone V 5CSEMA5F31C6): 0 errors, 3.753 logic cells, 2.307 registers"],
    ]
    story.append(make_table(["Hạng mục", "Thông tin tổng quan"], meta_rows, [48 * mm, CONTENT_W - 48 * mm], styles))
    story.append(Spacer(1, 10 * mm))

    story.append(make_callout(
        "Mục tiêu tài liệu",
        "Tài liệu này giúp nắm chắc mối liên hệ giữa <b>lý thuyết phần cứng số</b> (Chương 5–7), "
        "<b>mã RTL SystemVerilog thực tế</b>, cách <b>biểu diễn luồng thực thi của sơ đồ mạch bằng ngôn ngữ ARM Assembly từng dòng một</b>, "
        "và logic kiểm chứng của cả <b>7 bộ kịch bản test chức năng</b> phục vụ bảo vệ đồ án và thi vấn đáp.",
        styles,
    ))
    story.append(NextPageTemplate("Body"))
    story.append(PageBreak())

    # =========================================================================
    # PHẦN 1: CẤU TẠO VÀ CHỨC NĂNG TỪNG THÀNH PHẦN TRONG MẠCH
    # =========================================================================
    story.append(Paragraph("PHẦN 1. CẤU TẠO VÀ CHỨC NĂNG TỪNG THÀNH PHẦN TRONG MẠCH", styles["H1"]))
    story.append(Paragraph(
        "Bộ xử lý <b>ARM Single-Cycle</b> thực hiện trọn vẹn cả 5 bước của một lệnh máy "
        "(<i>Fetch → Decode → Execute → Memory → Write-back</i>) chỉ trong <b>1 chu kỳ xung nhịp (CPI = 1)</b>. "
        "Ở tầng đỉnh <font name='Consolas'>top</font>, hệ thống gồm 3 khối chính: lõi CPU <font name='Consolas'>arm</font> "
        "(chia thành <font name='Consolas'>datapath</font> và <font name='Consolas'>controller</font>), "
        "bộ nhớ lệnh <font name='Consolas'>imem</font> và bộ nhớ dữ liệu <font name='Consolas'>dmem</font>.",
        styles["Body"],
    ))

    story.append(KeepTogether([
        draw_datapath_diagram(),
        Paragraph("Hình 1: Sơ đồ khối chi tiết Datapath và giao tiếp IMEM / DMEM của CPU ARM Single-Cycle.", styles["Caption"]),
    ]))

    story.append(Paragraph("1.1. Các khối Bộ nhớ ngoài (External Memories — Chương 5.5 &amp; 7.6.3)", styles["H2"]))
    mem_rows = [
        [
            "imem\n(64 x 32-bit ROM)",
            "Mảng nhớ RAM[63:0] nạp mã máy 32-bit từ file memfile.dat lúc khởi tạo ($readmemh).",
            "Đọc tổ hợp tức thời: nhận địa chỉ byte PC từ CPU, bỏ 2 bit thấp (a[31:2] hay a[7:2] vì mỗi lệnh 4 byte) để xuất mã lệnh 32-bit Instr."
        ],
        [
            "dmem\n(64 x 32-bit RAM)",
            "Mảng nhớ RAM[63:0] cho vùng nhớ dữ liệu 256 byte (địa chỉ word-aligned 0..252).",
            "Đọc tổ hợp ReadData = RAM[a[31:2]] (phục vụ LDR); ghi đồng bộ RAM[a[31:2]] <= WriteData tại cạnh lên posedge clk khi MemWrite = 1 (phục vụ STR)."
        ],
    ]
    story.append(make_table(["Khối", "Cấu tạo phần cứng", "Chức năng &amp; Thời điểm hoạt động"], mem_rows,
                            [30 * mm, 66 * mm, CONTENT_W - 96 * mm], styles))
    story.append(Spacer(1, 3 * mm))

    story.append(Paragraph("1.2. Khối Đường dữ liệu (Datapath — Chương 5 &amp; Mục 7.3.1)", styles["H2"]))
    dp_rows = [
        ["pc_reg (flopr)", "32 D flip-flop có reset bất đồng bộ (Ch. 5.4)", "Giữ địa chỉ lệnh hiện tại PC. Khi reset=1 thì PC <= 0; tại mỗi posedge clk thì PC <= PCNext."],
        ["pc_add4, pc_add8", "Hai bộ cộng 32-bit (Ch. 5.2.1)", "Tính PCPlus4 = PC + 4 và PCPlus8 = PC + 8. Theo chuẩn ARM, mọi lệnh đọc R15 đều nhận PC + 8."],
        ["pc_mux (mux2)", "MUX 2:1 32-bit (chọn bởi PCSrc)", "PCSrc=0 chọn PCPlus4 (chạy tuần tự); PCSrc=1 chọn Result (rẽ nhánh hoặc ghi thẳng vào R15)."],
        ["ra1_mux, ra2_mux", "Hai MUX 2:1 4-bit (RegSrc[1:0])", "RA1 chọn Rn=Instr[19:16] hoặc 4'hF (R15 cho lệnh B). RA2 chọn Rm=Instr[3:0] hoặc Rd=Instr[15:12] (cho STR)."],
        ["rf (regfile)", "Register File 3 cổng: 15 thanh ghi 32-bit rf[0:14] (Ch. 5.5)", "2 cổng đọc tổ hợp (rd1->SrcA, rd2->WriteData); 1 cổng ghi đồng bộ tại posedge clk khi RegWrite=1 và wa3!=15. Đọc R15 trả PCPlus8. Không có reset phần cứng."],
        ["ext (extend)", "Mạch mở rộng hằng số (ImmSrc[1:0])", "ImmSrc=00: {24'b0, Instr[7:0]} (DP imm); 01: {20'b0, Instr[11:0]} (LDR/STR); 10: {{6{Instr[23]}}, Instr[23:0], 2'b00} (Branch có dấu x4)."],
        ["srcb_mux (mux2)", "MUX 2:1 32-bit (chọn bởi ALUSrc)", "ALUSrc=0 đưa WriteData (Rm) vào ALU; ALUSrc=1 đưa ExtImm vào ALU."],
        ["u_alu (alu)", "ALU 32-bit: bộ cộng/trừ, AND, OR, mạch cờ (Ch. 5.2.4)", "Thực hiện ADD (00), SUB (01: a + ~b + 1), AND (10), ORR (11); xuất ALUResult và 4 cờ ALUFlags = {N, Z, C, V}."],
        ["result_mux", "MUX 2:1 32-bit (chọn bởi MemtoReg)", "MemtoReg=0 chọn ALUResult; MemtoReg=1 chọn ReadData từ dmem (lệnh LDR)."],
    ]
    story.append(make_table(["Thành phần RTL", "Cấu tạo nền tảng", "Chức năng &amp; Đường tín hiệu"], dp_rows,
                            [30 * mm, 52 * mm, CONTENT_W - 82 * mm], styles))
    story.append(Spacer(1, 1.5 * mm))

    story.append(Paragraph("1.3. Khối Bộ điều khiển (Controller = Decoder + Conditional Logic — Mục 7.3.2)", styles["H2"]))
    story.append(KeepTogether([
        draw_controller_diagram(),
        Paragraph("Hình 2: Kiến trúc khối Controller gồm Main Decoder, ALU Decoder, PC Logic, thanh ghi cờ và CondCheck.", styles["Caption"]),
    ]))

    dec_rows = [
        ["DP Register", "00", "0", "x", "00", "00", "0", "0", "1", "0", "0", "1"],
        ["DP Immediate", "00", "1", "x", "00", "00", "1", "0", "1", "0", "0", "1"],
        ["LDR", "01", "x", "1", "00", "01", "1", "1", "1", "0", "0", "0"],
        ["STR", "01", "x", "0", "10", "01", "1", "1*", "0", "1", "0", "0"],
        ["Branch (B / B&lt;cond&gt;)", "10", "x", "x", "01", "10", "1", "0", "0", "0", "1", "0"],
    ]
    story.append(make_table(
        ["Nhóm lệnh", "Op", "F5(I)", "F0(L)", "RegSrc", "ImmSrc", "ALUSrc", "M2Reg", "RegW", "MemW", "Br", "ALUOp"],
        dec_rows,
        [35 * mm, 11 * mm, 12 * mm, 12 * mm, 14 * mm, 14 * mm, 14 * mm, 13 * mm, 13 * mm, 13 * mm, 11 * mm, 16 * mm],
        styles, center_cols=list(range(1, 12)), code_cols=list(range(1, 12)),
    ))
    story.append(Paragraph(
        "<i>*Lưu ý: Ở lệnh STR, RTL (và Table 7.2/HDL sách) đặt MemtoReg=1 là giá trị don't-care vì RegW=0 đã khóa ghi thanh ghi.</i>",
        styles["Caption"],
    ))

    story.append(Paragraph(
        "• <b>ALU Decoder &amp; PC Logic:</b> Khi <font name='Consolas'>ALUOp=0</font> (LDR/STR/B), ALU luôn thực hiện phép cộng "
        "(<font name='Consolas'>ALUControl=00</font>) và không sửa cờ (<font name='Consolas'>FlagW=00</font>). "
        "Khi <font name='Consolas'>ALUOp=1</font>, <font name='Consolas'>Funct[4:1]</font> giải mã ra <font name='Consolas'>0100: ADD (00)</font>, "
        "<font name='Consolas'>0010: SUB (01)</font>, <font name='Consolas'>0000: AND (10)</font>, <font name='Consolas'>1100: ORR (11)</font>; "
        "nếu bit <font name='Consolas'>S=Funct[0]=1</font> thì <font name='Consolas'>FlagW[1]=1</font> (ghi N,Z) và "
        "<font name='Consolas'>FlagW[0]=1</font> chỉ với ADD/SUB (ghi C,V). Tín hiệu <font name='Consolas'>PCS = ((Rd==15)&amp;RegW) | Branch</font>.",
        styles["Bullet"],
    ))
    story.append(Paragraph(
        "• <b>Conditional Logic (condlogic):</b> Hai thanh ghi <font name='Consolas'>flopenr #(2)</font> lưu 4 cờ CPSR "
        "<font name='Consolas'>Flags = {N,Z,C,V}</font> từ chu kỳ trước (reset về <font name='Consolas'>0000</font>). "
        "Khối <font name='Consolas'>condcheck</font> đối chiếu <font name='Consolas'>Cond=Instr[31:28]</font> với <font name='Consolas'>Flags</font> "
        "(EQ: Z=1, NE: Z=0, GE: N==V, LT: N!=V, AL: luôn đúng...) ra 1 bit <font name='Consolas'>CondEx</font>. "
        "Các tín hiệu thực thi được cổng AND với <font name='Consolas'>CondEx</font>: nếu điều kiện sai, lệnh bị hủy hoàn toàn và PC tăng <font name='Consolas'>PC+4</font>.",
        styles["Bullet"],
    ))

    story.append(PageBreak())

    # =========================================================================
    # PHẦN 2: MÔ TẢ SƠ ĐỒ BẰNG ARM ASSEMBLY CODE (GIẢI THÍCH TỪNG DÒNG)
    # =========================================================================
    story.append(Paragraph("PHẦN 2. MÔ TẢ SƠ ĐỒ MẠCH BẰNG ARM ASSEMBLY CODE", styles["H1"]))
    story.append(Paragraph(
        "Để hình dung chính xác phần cứng hoạt động ra sao khi thực thi phần mềm, phần này ánh xạ trực tiếp "
        "<b>7 nhóm lệnh cơ bản lên luồng tín hiệu của Datapath</b> và giải thích <b>từng dòng một của chương trình ARM Assembly 23 dòng</b> "
        "(Figure 7.60 / <font name='Consolas'>memfile.dat</font>) — chương trình được thiết kế để đi qua mọi đường dẫn dữ liệu trên Hình 1.",
        styles["Body"],
    ))

    story.append(Paragraph("2.1. Ánh xạ luồng dữ liệu của 7 nhóm lệnh lên sơ đồ mạch", styles["H2"]))
    map_rows = [
        ["ADD / SUB\n(Data Proc.)", "Op=00, Funct[4:1]=0100/0010\nI=0 (Reg) hoặc I=1 (Imm)", "ra1_mux->Rn; ra2_mux->Rm (hoặc ext->imm8); ALU cộng/trừ -> result_mux(0) -> ghi rf[Rd] khi CondEx=1. Nếu S=1, cập nhật Flags."],
        ["AND / ORR\n(Logic)", "Op=00, Funct[4:1]=0000/1100\nFlagW[0]=0 (không đổi C,V)", "Luồng giống ADD/SUB nhưng u_alu thực hiện phép logic từng bit a&b hoặc a|b. Nếu S=1 chỉ cập nhật N,Z qua FlagW[1]."],
        ["LDR\n(Load Word)", "Op=01, Funct[0]=1\nALUSrc=1, MemtoReg=1, RegW=1", "ra1_mux->Rn; ext mở rộng imm12; ALU tính Addr = Rn + imm12; dmem đọc ReadData -> result_mux(1) -> ghi vào rf[Rd]."],
        ["STR\n(Store Word)", "Op=01, Funct[0]=0\nRegSrc[1]=1, MemW=1, RegW=0", "ra1_mux->Rn; ra2_mux chọn Rd (Instr[15:12]) xuất giá trị cần lưu ra WriteData; ALU tính Addr = Rn + imm12; ghi dmem ở posedge clk."],
        ["SUBS + BEQ\n(Branch Eq)", "B1: SUBS đặt cờ Z\nB2: Op=10, Cond=0000 (EQ)", "Nếu hai số bằng nhau (Z=1), CondEx=1 -> PCSrc=1: ra1_mux chọn R15 (PC+8), ext mở rộng imm24<<2, ALU cộng -> pc_mux(1) nạp PC đích. Nếu Z=0 -> PC+4."],
        ["B / B<cond>\n& Ghi R15", "Op=10 (Cond=1110 AL) hoặc\nDP có Rd=15 (PCS=1)", "Nhánh luôn nhảy (B) hoặc nhảy theo điều kiện cờ (BGE/BLT/BNE). Khi Rd=15 ở lệnh DP, PCS=1 đưa Result thẳng về pc_mux(1)."],
    ]
    story.append(make_table(["Nhóm lệnh", "Mã hóa &amp; Tín hiệu chính", "Đường đi dữ liệu thực tế trên sơ đồ Hình 1"], map_rows,
                            [25 * mm, 45 * mm, CONTENT_W - 70 * mm], styles))
    story.append(Spacer(1, 3 * mm))

    story.append(Paragraph("2.2. Giải thích từng dòng chương trình ARM Assembly minh họa trọn vẹn sơ đồ (23 lệnh)", styles["H2"]))
    story.append(Paragraph(
        "Chương trình dưới đây (tương ứng <font name='Consolas'>memfile.dat</font> / Suite <font name='Consolas'>test_textbook</font>) "
        "kích hoạt đầy đủ: khởi tạo R0 bằng R15, tính toán immediate &amp; register, cập nhật cờ <font name='Consolas'>S=1</font>, "
        "rẽ nhánh không nhảy (<font name='Consolas'>BEQ</font> not-taken), rẽ nhánh nhảy (<font name='Consolas'>BGE</font>, <font name='Consolas'>B</font>), "
        "lệnh thực thi có điều kiện (<font name='Consolas'>ADDLT</font>), ghi/đọc <font name='Consolas'>STR/LDR</font> và ghi trực tiếp vào <font name='Consolas'>R15</font>:",
        styles["Body"],
    ))

    tb_asm_rows = parse_asm_file(os.path.join(tests_dir, "test_textbook", "program.asm"))
    tb_table_rows = []
    for item in tb_asm_rows:
        note = LINE_NOTES["test_textbook"].get(item["pc"], item["cmt"])
        tb_table_rows.append([item["pc"], item["hex"], item["asm"], note])
    story.append(make_table(
        ["PC", "Mã máy", "Lệnh ARM Assembly", "Giải thích chi tiết hoạt động trên sơ đồ mạch"],
        tb_table_rows,
        [13 * mm, 21 * mm, 41 * mm, CONTENT_W - 75 * mm],
        styles, center_cols=[0, 1], code_cols=[0, 1, 2],
    ))
    story.append(Spacer(1, 3 * mm))
    story.append(make_callout(
        "Công thức tính trường imm24 cho lệnh rẽ nhánh (tự kiểm tra khi viết Assembly)",
        "Vì phần cứng đọc <font name='Consolas'>R15 = PC + 8</font> và bộ <font name='Consolas'>extend</font> dịch trái 2 bit (<font name='Consolas'>imm24 &lt;&lt; 2</font>), "
        "độ dời 24-bit luôn được tính theo công thức: <font name='Consolas'>imm24 = ((Dia_Chi_Dich - (PC_Hien_Tai + 8)) / 4) &amp; 0xFFFFFF</font>.<br/>"
        "<i>Ví dụ nhảy tiến:</i> Tại <font name='Consolas'>0x20</font>, <font name='Consolas'>BEQ 0x58</font> có <font name='Consolas'>(0x58 - 0x28)/4 = 0x30/4 = 12 = 0x00000C</font> -> mã máy <font name='Consolas'>0A00000C</font>.<br/>"
        "<i>Ví dụ nhảy lùi:</i> Tại <font name='Consolas'>0x58</font> (trong <font name='Consolas'>test_branch</font>), <font name='Consolas'>BNE 0x50</font> có <font name='Consolas'>(0x50 - 0x60)/4 = -16/4 = -4 = 0xFFFFFC</font> -> mã máy <font name='Consolas'>1AFFFFFC</font>.",
        styles, bg=WARN_BG, border_col=WARN_FG,
    ))

    story.append(PageBreak())

    # =========================================================================
    # PHẦN 3: GIẢI THÍCH CHI TIẾT 7 TRƯỜNG HỢP KIỂM THỬ CHỨC NĂNG
    # =========================================================================
    story.append(Paragraph("PHẦN 3. GIẢI THÍCH CHI TIẾT 7 TRƯỜNG HỢP TEST CHỨC NĂNG", styles["H1"]))
    story.append(Paragraph(
        "Bên cạnh <b>120 phép kiểm tra Unit Test</b> cho từng khối con (<font name='Consolas'>decoder</font>, <font name='Consolas'>condcheck</font>, "
        "<font name='Consolas'>controller</font>) trong <font name='Consolas'>testbench_arm_control.sv</font>, môi trường verification "
        "(<font name='Consolas'>tb_top.sv</font>) thực thi tuần tự <b>7 bộ kịch bản kiểm thử toàn CPU</b>. "
        "Ở mỗi chu kỳ, <font name='Consolas'>scoreboard</font> đối chiếu cả trạng thái tổ hợp tại <font name='Consolas'>negedge clk</font> "
        "(pre-commit) lẫn trạng thái tuần tự <font name='Consolas'>PC, Flags, RF[Rd], DMEM</font> sau <font name='Consolas'>posedge clk</font> (post-commit) "
        "với mô hình chuẩn <font name='Consolas'>reference_model</font>, và kiểm tra chéo toàn bộ <font name='Consolas'>R0..R14</font> cùng <font name='Consolas'>DMEM[0..63]</font> cuối mỗi bài test.",
        styles["Body"],
    ))

    suite_overview = [
        ["1. test_textbook", "Chạy đúng chương trình sách (memfile.dat), kiểm tra phối hợp 7 lệnh + R15", "19 chu kỳ", "264 / 264 PASS", "MEM[100] = 7"],
        ["2. test_add_sub", "ADD/SUB/ADDS/SUBS: số 0, bằng nhau, âm/dương, tràn V=1, nhớ C=1", "31 chu kỳ", "389 / 389 PASS", "MEM[252] = 0xA1"],
        ["3. test_logic", "AND/ORR/ANDS/ORRS: mẫu 0, 0xFFFFFFFF, 0x55555555/0xAAAAAAAA, 1-bit", "28 chu kỳ", "359 / 359 PASS", "MEM[252] = 0xA2"],
        ["4. test_memory", "LDR/STR nhiều địa chỉ (base R0 & R5), ghi đè (overwrite) & đọc lại (RAW)", "22 chu kỳ", "299 / 299 PASS", "MEM[252] = 0xA3"],
        ["5. test_branch", "BEQ taken & not-taken, forward B, BGE, BLT, vòng lặp nhảy lùi BNE", "27 chu kỳ", "339 / 339 PASS", "MEM[252] = 0xA4"],
        ["6. test_integration", "Tích hợp đủ 7 lệnh liên kết dữ liệu liên tiếp + LD/ST + cả 2 nhánh BEQ", "19 chu kỳ", "265 / 265 PASS", "MEM[252] = 0xA5"],
        ["7. test_reset_seq", "Startup reset -> chạy 6 chu kỳ -> xung reset giữa chừng -> chạy lại hoàn chỉnh", "24 chu kỳ", "323 / 323 PASS", "MEM[252] = 0xA6"],
    ]
    story.append(make_table(
        ["Bộ kiểm thử", "Trọng tâm kiểm tra", "Số chu kỳ", "Kết quả ModelSim", "Mốc kết thúc"],
        suite_overview,
        [30 * mm, 76 * mm, 19 * mm, 27 * mm, CONTENT_W - 152 * mm],
        styles, center_cols=[2, 3, 4],
    ))
    story.append(Spacer(1, 3 * mm))

    suite_meta = [
        ("test_textbook", "3.1. Trường hợp 1 — test_textbook (Chương trình chuẩn Harris &amp; Harris)",
         "Sử dụng đúng 23 lệnh của <font name='Consolas'>memfile.dat</font> (đã giải thích chi tiết từng dòng ở <b>Bảng Phần 2.2</b>). "
         "Kiểm chứng lần ghi trung gian <font name='Consolas'>DMEM[96] = 7</font>, đọc lại vào <font name='Consolas'>R2</font>, "
         "nhảy qua ghi <font name='Consolas'>R15</font>, <font name='Consolas'>BEQ</font> not-taken, <font name='Consolas'>BGE</font> taken, "
         "<font name='Consolas'>ADDLT</font> và ghi cuối <font name='Consolas'>DMEM[100] = 7</font>. Kết quả: <b>19 chu kỳ, 264/264 checks PASS</b>.",
         False),
        ("test_add_sub", "3.2. Trường hợp 2 — test_add_sub (Số học ADD / SUB &amp; Các trường hợp biên)",
         "Nạp trước vào <font name='Consolas'>dmem_init.dat</font> các giá trị biên 32-bit: <font name='Consolas'>0, 0x7FFFFFFF (INT_MAX), 0x80000000 (INT_MIN), 0xFFFFFFFF (-1), +1, -5, +5, -2</font>. "
         "Kiểm tra toán hạng 0, toán hạng bằng nhau, số âm bù 2, tràn số có dấu (<font name='Consolas'>V=1</font>) và tràn nhớ (<font name='Consolas'>C=1</font>). Kết quả: <b>31 chu kỳ, 389/389 checks PASS</b>.",
         True),
        ("test_logic", "3.3. Trường hợp 3 — test_logic (Phép logic từng bit AND / ORR)",
         "Nạp các mẫu bit đại diện từ <font name='Consolas'>dmem_init.dat</font> (<font name='Consolas'>0x00000000, 0xFFFFFFFF, 0x55555555, 0xAAAAAAAA, 0x00000001, 0x80000000, 0x0F0F0F0F</font>). "
         "Kiểm tra cả dạng thanh ghi và immediate 8-bit, đồng thời chứng minh <font name='Consolas'>ANDS/ORRS</font> chỉ cập nhật cờ <font name='Consolas'>N, Z</font> mà giữ nguyên <font name='Consolas'>C, V</font>. Kết quả: <b>28 chu kỳ, 359/359 checks PASS</b>.",
         True),
        ("test_memory", "3.4. Trường hợp 4 — test_memory (Đọc/Ghi Data Memory LDR / STR &amp; Ghi đè)",
         "Kiểm tra <font name='Consolas'>LDR</font> dữ liệu 0 và khác 0 từ nhiều địa chỉ, <font name='Consolas'>STR</font> dùng cả địa chỉ nền <font name='Consolas'>R0=0</font> và <font name='Consolas'>R5=32</font>, "
         "thực hiện <b>ghi đè (overwrite)</b> lên ô nhớ cũ (<font name='Consolas'>DMEM[16]</font>, <font name='Consolas'>DMEM[32]</font>) rồi <b>đọc lại (read-after-write)</b> để xác nhận dữ liệu mới. Kết quả: <b>22 chu kỳ, 299/299 checks PASS</b>.",
         True),
        ("test_branch", "3.5. Trường hợp 5 — test_branch (Rẽ nhánh BEQ taken/not-taken &amp; Vòng lặp)",
         "Kiểm tra đầy đủ 2 nhánh đối lập của <font name='Consolas'>BEQ</font>: trường hợp <b>TAKEN</b> (<font name='Consolas'>Z=1</font> nhảy qua 2 lệnh bẫy) và <b>NOT TAKEN</b> (<font name='Consolas'>Z=0</font> đi tuần tự), "
         "cùng <font name='Consolas'>B, BGE, BLT</font> và <b>vòng lặp nhảy lùi <font name='Consolas'>BNE</font></b> chạy 3 lượt (taken 2 lần, not-taken 1 lần). Kết quả: <b>27 chu kỳ, 339/339 checks PASS</b>.",
         True),
        ("test_integration", "3.6. Trường hợp 6 — test_integration (Chương trình tích hợp đủ 7 nhóm lệnh)",
         "Nạp <font name='Consolas'>DMEM[0]=20, DMEM[4]=15</font>, thực thi chuỗi lệnh có <b>phụ thuộc dữ liệu nối tiếp</b> qua tất cả 7 nhóm lệnh "
         "(<font name='Consolas'>LDR → ADD → SUB → AND → ORR → STR → LDR → SUBS → BEQ not-taken → ADD → SUBS → BEQ taken → STR → B → LDR</font>). Kết quả: <b>19 chu kỳ, 265/265 checks PASS</b>.",
         True),
        ("test_reset_seq", "3.7. Trường hợp 7 — test_reset_seq (Reset khởi động &amp; Reset giữa lúc đang chạy)",
         "Kiểm chứng 3 pha: (1) vừa nhả reset đầu tiên kiểm tra <font name='Consolas'>PC=0, Flags=0000</font>; (2) cho CPU chạy 6 chu kỳ tới <font name='Consolas'>PC=0x18</font> khi cờ đang là <font name='Consolas'>Flags=1000 (N=1)</font> "
         "rồi kích xung <font name='Consolas'>reset=1</font> trong 2 chu kỳ (không xóa RF/DMEM) để chứng minh phần cứng đưa <font name='Consolas'>PC=0, Flags=0000</font>; "
         "(3) nhả reset chạy trọn vẹn từ đầu tới sentinel <font name='Consolas'>0xA6</font>. Kết quả: <b>24 chu kỳ, 323/323 checks PASS</b>.",
         True),
    ]

    for suite_key, title, desc, show_table in suite_meta:
        story.append(Paragraph(title, styles["H2"]))
        story.append(Paragraph(desc, styles["Body"]))
        if show_table:
            asm_rows = parse_asm_file(os.path.join(tests_dir, suite_key, "program.asm"))
            t_rows = []
            for item in asm_rows:
                note = LINE_NOTES[suite_key].get(item["pc"], item["cmt"])
                t_rows.append([item["pc"], item["hex"], item["asm"], note])
            story.append(make_table(
                ["PC", "Mã máy", "Lệnh ARM Assembly", "Giải thích từng dòng lệnh"],
                t_rows,
                [13 * mm, 21 * mm, 41 * mm, CONTENT_W - 75 * mm],
                styles, center_cols=[0, 1], code_cols=[0, 1, 2],
            ))
            story.append(Spacer(1, 3 * mm))

    # =========================================================================
    # PHẦN 4: CÂU HỎI VẤN ĐÁP TRỌNG TÂM
    # =========================================================================
    story.append(Paragraph("PHẦN 4. TỔNG HỢP 6 CÂU HỎI VẤN ĐÁP TRỌNG TÂM", styles["H1"]))
    qa_rows = [
        ["1. Tại sao mọi chương trình đều mở đầu bằng SUB R0, R15, R15?",
         "Vì regfile chỉ có flip-flop thường không có tín hiệu reset đồng bộ/bất đồng bộ nên lúc bật nguồn các thanh ghi chưa xác định. R15 luôn đọc ra PC+8 (=8), nên 8 - 8 = 0 giúp đặt R0 = 0 một cách tất định mà không cần đọc thanh ghi khác."],
        ["2. Vì sao lệnh đọc R15 lại trả về PC + 8 thay vì PC?",
         "Theo chuẩn ARMv4 (kế thừa từ pipeline 3 tầng Fetch-Decode-Execute), khi lệnh đang ở pha Execute thì bộ đếm Fetch đã đi trước 2 lệnh (+8 byte). Trong mạch Single-Cycle, hai bộ cộng pc_add4 và pc_add8 tạo sẵn PC+8 nối vào cổng r15 của regfile."],
        ["3. Vì sao ở lệnh STR, decoder xuất MemtoReg = 1 mà không gây lỗi?",
         "Với STR, RegW = 0 nên RegWrite = 0, dữ liệu trên bus Result không bao giờ được ghi vào regfile. Vì vậy giá trị MemtoReg là không quan tâm (don't-care) và bảng Table 7.2 của sách đặt bằng 1 để tối giản logic."],
        ["4. Vì sao lệnh ANDS / ORRS không cập nhật cờ C và V?",
         "Cờ Carry (C) và Overflow (V) chỉ có ý nghĩa trong phép toán số học (ADD/SUB). Trong decoder, FlagW[0] = Funct[0] && (ALUControl==00 || ALUControl==01) nên lệnh logic chỉ bật FlagW[1] để cập nhật N và Z."],
        ["5. Tại sao imem và dmem chỉ nối các bit địa chỉ a[31:2] (hay a[7:2])?",
         "Mỗi lệnh và mỗi word dữ liệu dài 4 byte (32 bit), địa chỉ luôn chia hết cho 4 nên 2 bit thấp a[1:0] luôn là 2'b00. Bỏ 2 bit thấp chính là phép chia 4 để chuyển địa chỉ byte sang chỉ số từ nhớ (word index)."],
        ["6. Vì sao Scoreboard lại kiểm tra ở cả negedge clk lẫn posedge clk + 1ns?",
         "Trong chu kỳ 10 ns, toàn bộ mạch tổ hợp (IMEM -> Decoder -> RegFile -> ALU -> CondCheck) ổn định trước cạnh xuống (tại negedge clk -> kiểm tra pre-commit). Trạng thái mới (PC, Flags, RF, DMEM) chỉ chốt tại cạnh lên posedge clk -> kiểm tra post-commit sau đó 1 ns."],
    ]
    story.append(make_table(["Câu hỏi thường gặp", "Trả lời ngắn gọn, đúng trọng tâm"], qa_rows,
                            [56 * mm, CONTENT_W - 56 * mm], styles))

    doc.build(story)
    print(f"[generate_study_guide] Generated: {out_pdf}")


if __name__ == "__main__":
    out_path = r"D:\TKS_PROJECT\Tai_Lieu_On_Tap_ARM_Single_Cycle.pdf"
    tests_root = r"D:\TKS_PROJECT\CLASS.TEAM\testbench\tests"
    build_pdf(out_path, tests_root)
