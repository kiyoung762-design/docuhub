#!/usr/bin/env python3
"""PPTX를 그림(PNG)으로 대충 그려 눈으로 확인합니다 — LibreOffice 없이 레이아웃 점검용.

    python3 tools/render_pptx.py forms/pptx/pptx-proposal-general.pptx -o /workspace/tmp/pptx
    python3 tools/render_pptx.py --all -o /workspace/tmp/pptx --scale 0.6

정확한 렌더는 아니고(글꼴·자동 줄바꿈 근사), 상자 위치·색·글자 크기·겹침을 보는 용도입니다.
"""
import argparse
import glob
import os
import sys

from PIL import Image, ImageDraw, ImageFont
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE

FONT_PATH = "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf"
BOLD_PATH = FONT_PATH
DPI = 120.0
PT = DPI / 72.0


def font(size_pt, bold=False):
    px = max(6, int(round(size_pt * PT)))
    return ImageFont.truetype(BOLD_PATH if bold else FONT_PATH, px)


def rgb(color, default=None):
    try:
        if color and color.type is not None:
            return tuple(color.rgb)
    except Exception:  # noqa: BLE001
        pass
    return default


def wrap(draw, text, fnt, max_w):
    out = []
    for raw in str(text).split("\n"):
        if not raw:
            out.append("")
            continue
        line = ""
        for ch in raw:
            if draw.textlength(line + ch, font=fnt) <= max_w or not line:
                line += ch
            else:
                out.append(line)
                line = ch
        out.append(line)
    return out


def shape_poly(sh, box):
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    st = sh.shape_type
    try:
        auto = sh.auto_shape_type
    except Exception:  # noqa: BLE001
        auto = None
    if auto == MSO_SHAPE.OVAL:
        return "oval"
    if auto in (MSO_SHAPE.CHEVRON, MSO_SHAPE.PENTAGON):
        d = min(w * 0.22, h * 0.5)
        if auto == MSO_SHAPE.PENTAGON:
            return [(x0, y0), (x1 - d * 0.4, y0), (x1, y0 + h / 2), (x1 - d * 0.4, y1), (x0, y1)]
        return [(x0, y0), (x1 - d, y0), (x1, y0 + h / 2), (x1 - d, y1), (x0, y1), (x0 + d, y0 + h / 2)]
    if auto == MSO_SHAPE.ROUNDED_RECTANGLE:
        return "round"
    return "rect"


def draw_slide(slide, W, H, scale):
    img = Image.new("RGB", (int(W * scale), int(H * scale)), "white")
    d = ImageDraw.Draw(img)
    sx = W * scale / 13.333
    sy = H * scale / 7.5

    def bx(sh):
        return (sh.left / 914400.0 * sx, sh.top / 914400.0 * sy,
                (sh.left + sh.width) / 914400.0 * sx, (sh.top + sh.height) / 914400.0 * sy)

    for sh in slide.shapes:
        box = bx(sh)
        if sh.shape_type == 9 or (sh.has_text_frame and sh.width and not hasattr(sh, "fill")):
            pass
        # 도형 채우기/선
        try:
            fill = sh.fill
            line = sh.line
        except Exception:  # noqa: BLE001
            fill = line = None
        if fill is not None:
            kind = shape_poly(sh, box)
            fc = rgb(fill.fore_color) if fill.type is not None and fill.type == 1 else None
            lc = rgb(line.color) if line is not None and line.color and line.color.type is not None else None
            lw = max(1, int(round((line.width.pt if line is not None and line.width else 1) * PT * 0.7)))
            if kind == "oval":
                d.ellipse(box, fill=fc, outline=lc, width=lw if lc else 0)
            elif kind == "round":
                d.rounded_rectangle(box, radius=min(10, (box[3] - box[1]) * 0.18),
                                    fill=fc, outline=lc, width=lw if lc else 0)
            elif isinstance(kind, list):
                d.polygon(kind, fill=fc, outline=lc)
            elif fc or lc:
                d.rectangle(box, fill=fc, outline=lc, width=lw if lc else 0)
        # 연결선
        if sh.shape_type == 20 or (not sh.has_text_frame and not hasattr(sh, "table") and sh.height == 0):
            lc = rgb(sh.line.color) if sh.line.color and sh.line.color.type is not None else (200, 200, 200)
            lw = max(1, int(round((sh.line.width.pt if sh.line.width else 1) * PT * 0.7)))
            d.line(box, fill=lc, width=lw)
            continue
        # 표
        if getattr(sh, "has_table", False) and sh.has_table:
            tbl = sh.table
            ys = box[1]
            xs0 = box[0]
            for r in tbl.rows:
                rh = r.height / 914400.0 * sy
                xs = xs0
                for ci, c in enumerate(r.cells):
                    cw = tbl.columns[ci].width / 914400.0 * sx
                    cellbox = (xs, ys, xs + cw, ys + rh)
                    cf = rgb(c.fill.fore_color) if c.fill.type is not None and c.fill.type == 1 else None
                    d.rectangle(cellbox, fill=cf, outline=(214, 222, 233))
                    txt = c.text
                    if txt:
                        sizes = [p.runs[0].font.size.pt for p in c.text_frame.paragraphs
                                 if p.runs and p.runs[0].font.size]
                        sz = sizes[0] if sizes else 9
                        bold = any(p.runs and p.runs[0].font.bold for p in c.text_frame.paragraphs)
                        col = None
                        for p in c.text_frame.paragraphs:
                            if p.runs:
                                col = rgb(p.runs[0].font.color) or (17, 24, 39)
                                break
                        fnt = font(sz * 0.92, bold)
                        pad = 4
                        lines = wrap(d, txt, fnt, cw - pad * 2)
                        th = len(lines) * fnt.size * 1.25
                        ty = ys + max(2, (rh - th) / 2)
                        for ln in lines:
                            tw = d.textlength(ln, font=fnt)
                            al = 0.5
                            try:
                                al = {"center": 0.5, "right": 1.0}.get(str(c.text_frame.paragraphs[0].alignment.name).lower(), 0.0)
                            except Exception:  # noqa: BLE001
                                pass
                            d.text((xs + pad + (cw - pad * 2 - tw) * al, ty), ln, font=fnt, fill=col)
                            ty += fnt.size * 1.25
                    xs += cw
                ys += rh
            continue
        # 글자
        if sh.has_text_frame and sh.text_frame.text.strip():
            tf = sh.text_frame
            padx = (tf.margin_left or 0) / 914400.0 * sx
            total = 0
            rendered = []
            for p in tf.paragraphs:
                if not p.runs:
                    rendered.append((None, ""))
                    total += 6
                    continue
                r0 = p.runs[0]
                sz = (r0.font.size.pt if r0.font.size else 10)
                bold = bool(r0.font.bold)
                col = rgb(r0.font.color) or (17, 24, 39)
                fnt = font(sz, bold)
                al = 0.0
                try:
                    al = {"CENTER": 0.5, "RIGHT": 1.0}.get(str(p.alignment).split(" ")[0].split(".")[-1], 0.0)
                except Exception:  # noqa: BLE001
                    pass
                lines = wrap(d, p.text, fnt, max(10, box[2] - box[0] - padx * 2))
                ls = (p.line_spacing or 1.2) if isinstance(p.line_spacing, float) else 1.2
                for ln in lines:
                    hgt = fnt.size * ls * 1.02
                    rendered.append((ln, fnt, col, al, hgt))
                    total += hgt
            anchor = str(tf.vertical_anchor or "TOP")
            ty = box[1]
            if "MIDDLE" in anchor:
                ty = box[1] + ((box[3] - box[1]) - total) / 2
            for item in rendered:
                if item[0] is None:
                    continue
                ln, fnt, col, al, hgt = item
                tw = d.textlength(ln, font=fnt)
                tx = box[0] + padx + (box[2] - box[0] - padx * 2 - tw) * al
                d.text((tx, ty), ln, font=fnt, fill=col)
                ty += hgt
    return img


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="*")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("-o", "--out", default="/workspace/tmp/pptx-render")
    ap.add_argument("--scale", type=float, default=1.0)
    ap.add_argument("--sheet", action="store_true", help="슬라이드를 한 장에 모아 그리드로")
    args = ap.parse_args()

    files = args.files
    if args.all or not files:
        files = sorted(glob.glob(os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "forms/pptx/*.pptx")))
    os.makedirs(args.out, exist_ok=True)
    W, H = 13.333 * DPI, 7.5 * DPI
    for f in files:
        prs = Presentation(f)
        imgs = [draw_slide(s, W, H, args.scale) for s in prs.slides]
        name = os.path.basename(f).replace(".pptx", "")
        if args.sheet and imgs:
            cols, rows = 3, (len(imgs) + 2) // 3
            w, h = imgs[0].size
            pad = 10
            sheet = Image.new("RGB", (cols * w + pad * (cols + 1), rows * h + pad * (rows + 1)), (230, 234, 241))
            for i, im in enumerate(imgs):
                x = pad + (i % cols) * (w + pad)
                y = pad + (i // cols) * (h + pad)
                sheet.paste(im, (x, y))
            out = os.path.join(args.out, name + "-sheet.png")
            sheet.save(out)
            print(out, sheet.size)
        else:
            for i, im in enumerate(imgs, 1):
                out = os.path.join(args.out, f"{name}-{i:02d}.png")
                im.save(out)
            print(f"{name}: {len(imgs)}장 → {args.out}")


if __name__ == "__main__":
    sys.exit(main())
