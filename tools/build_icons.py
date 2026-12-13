#!/usr/bin/env python3
"""서식왕 앱 아이콘 만들기.

원본 그림(네이비 라운드 사각 + 문서 + 왕관)을 받아
흰 모서리를 배경 네이비로 메워 풀블리드 정사각으로 만든 뒤
PWA·파비콘 규격(32·180·192·512·512-maskable)으로 icons/ 에 저장합니다.

    python3 tools/build_icons.py --src ~/seosikwang-face.png
    python3 tools/build_icons.py --src art/icon.png --out icons
"""
import argparse
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

SIZES = {
    "icon-512.png": 512,
    "icon-192.png": 192,
    "icon-180.png": 180,
    "icon-32.png": 32,
    "icon-512-maskable.png": 512,
}


def flatten(im, navy):
    """모서리부터 흰 영역을 네이비로 채운다."""
    probe = im.copy()
    for corner in ((0, 0), (im.width - 1, 0), (0, im.height - 1), (im.width - 1, im.height - 1)):
        ImageDraw.floodfill(probe, corner, (1, 2, 3), thresh=60)
    mask = Image.new("L", im.size, 0)
    mp, pp = mask.load(), probe.load()
    for y in range(im.height):
        for x in range(im.width):
            if pp[x, y] == (1, 2, 3):
                mp[x, y] = 255
    mask = mask.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(1.2))
    out = Image.new("RGB", im.size, navy)
    out.paste(im, (0, 0))
    out.paste(Image.new("RGB", im.size, navy), (0, 0), mask)
    return out


def main():
    ap = argparse.ArgumentParser()
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    ap.add_argument("--src", required=True, help="원본 PNG (정사각, 흰 여백 허용)")
    ap.add_argument("--out", default=os.path.join(here, "icons"))
    args = ap.parse_args()

    os.makedirs(args.out, exist_ok=True)
    im = Image.open(args.src).convert("RGB")

    arr = np.asarray(im).astype(int)
    navy_mask = np.abs(arr - 255).max(axis=2) > 25
    navy = tuple(int(v) for v in np.median(arr[navy_mask], axis=0))

    flat = flatten(im, navy)
    ys, xs = np.where(navy_mask)
    flat = flat.crop((int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1))

    # 가장자리의 흐린 테두리를 잘라내고 한 번 더 메운다
    inset = max(4, int(min(flat.size) * 0.012))
    flat = flat.crop((inset, inset, flat.width - inset, flat.height - inset))
    arr = np.asarray(flat).astype(int)
    near_white = np.abs(arr - 255).max(axis=2) < 90
    edge = np.zeros(near_white.shape, bool)
    edge[:6, :] = edge[-6:, :] = True
    edge[:, :6] = edge[:, -6:] = True
    arr[np.logical_and(near_white, edge)] = navy
    flat = Image.fromarray(arr.astype("uint8"))

    # 라운드 사각 마스크로 모서리 테두리까지 덮는다
    mask = Image.new("L", flat.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle(
        [0, 0, flat.width - 1, flat.height - 1], radius=int(flat.width * 0.225), fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(1.0))
    rounded = Image.new("RGB", flat.size, navy)
    rounded.paste(flat, (0, 0), mask)

    for name, px in SIZES.items():
        if name == "icon-512-maskable.png":
            # 마스커블은 안쪽까지 네이비가 차도록 통판을 그대로 쓴다 (안전 영역 80% 안에 내용)
            art = flat.resize((px, px), Image.LANCZOS)
            art = art.filter(ImageFilter.UnsharpMask(radius=1, percent=30, threshold=2))
        else:
            art = rounded.resize((px, px), Image.LANCZOS)
            if px <= 192:
                art = art.filter(ImageFilter.UnsharpMask(radius=0.6, percent=60, threshold=2))
        art.save(os.path.join(args.out, name), optimize=True)
        print(f"{name:26s} {px}x{px}  {os.path.getsize(os.path.join(args.out, name)):,}B")


if __name__ == "__main__":
    main()
