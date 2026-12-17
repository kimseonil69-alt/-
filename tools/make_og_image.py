#!/usr/bin/env python3
"""김선일 과학 학원 공유 썸네일(og:image) 1200x630 생성 스크립트."""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

S = 2  # supersampling
W, H = 1200 * S, 630 * S

FONT_R = "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf"
FONT_MONO = "/usr/share/fonts/pickle-hwp/NotoSansMonoCJKkr-Regular.ttf"

DEEP = (10, 17, 30)
MID = (9, 55, 80)
TEALC = (7, 88, 108)


def gradient_bg():
    """대각선 딥네이비 → 틸 그라데이션."""
    ys, xs = np.mgrid[0:H, 0:W]
    t = np.clip(xs / W * 0.55 + ys / H * 0.45, 0, 1)
    stops = [(0.0, DEEP), (0.55, MID), (1.0, TEALC)]
    base = np.zeros((H, W, 3), dtype=np.float64)
    for i in range(len(stops) - 1):
        t0, c0 = stops[i]
        t1, c1 = stops[i + 1]
        m = (t >= t0) & (t <= t1)
        local = np.zeros_like(t)
        local[m] = (t[m] - t0) / (t1 - t0)
        for k in range(3):
            base[..., k] = np.where(m, c0[k] + (c1[k] - c0[k]) * local, base[..., k])
    img = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), "RGB").convert("RGBA")

    glow = Image.new("L", (W, H), 0)
    gd = ImageDraw.Draw(glow)
    gd.ellipse([int(W * 0.50), int(-H * 0.40), int(W * 1.30), int(H * 1.10)], fill=90)
    glow = glow.filter(ImageFilter.GaussianBlur(110))
    tint = Image.new("RGBA", (W, H), (26, 132, 160, 255))
    img = Image.composite(Image.blend(img, tint, 0.55), img, glow)
    return img


def hex_pattern():
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    r = 44 * S
    dx = r * 1.5
    dy = r * math.sqrt(3)
    for j, cy in enumerate(np.arange(-r, H + r, dy / 2)):
        off = 0 if j % 2 == 0 else dx
        for cx in np.arange(-r + off, W + r, dx * 2):
            pts = [(cx + r * math.cos(math.radians(60 * k)),
                    cy + r * math.sin(math.radians(60 * k))) for k in range(6)]
            d.polygon(pts, outline=(255, 255, 255, 14))
    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).ellipse(
        [int(W * 0.46), int(-H * 0.45), int(W * 1.35), int(H * 0.95)], fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(50))
    a = Image.composite(layer.split()[3], Image.new("L", (W, H), 0), mask)
    layer.putalpha(a)
    return layer


def rot_ellipse(img, cx, cy, rx, ry, width, color, angle):
    pad = int(max(rx, ry) * 1.6)
    tmp = Image.new("RGBA", (pad * 2, pad * 2), (0, 0, 0, 0))
    ImageDraw.Draw(tmp).ellipse([pad - rx, pad - ry, pad + rx, pad + ry],
                                outline=color, width=width)
    tmp = tmp.rotate(angle, resample=Image.BICUBIC, center=(pad, pad))
    img.alpha_composite(tmp, (int(cx - pad), int(cy - pad)))


def text(d, xy, s, size, fill, bold=0.0, anchor="la", font=FONT_R):
    f = ImageFont.truetype(font, int(size * S))
    d.text((xy[0] * S, xy[1] * S), s, font=f, fill=fill, anchor=anchor,
           stroke_width=max(0, int(round(bold * S))), stroke_fill=fill)


def rounded(img, xy, radius, fill=None, outline=None, width=1.0):
    """반투명 도형도 제대로 합성되도록 별도 레이어에 그려 얹는다."""
    x0, y0, x1, y1 = [v * S for v in xy]
    pad = int(4 * S)
    w, h = int(x1 - x0) + pad * 2, int(y1 - y0) + pad * 2
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(layer).rounded_rectangle(
        [pad, pad, pad + (x1 - x0), pad + (y1 - y0)], radius=radius * S,
        fill=fill, outline=outline, width=max(1, int(round(width * S))))
    img.alpha_composite(layer, (int(x0 - pad), int(y0 - pad)))


def main():
    img = gradient_bg()
    img.alpha_composite(hex_pattern())

    # 원자 궤도 모티프 (오른쪽)
    ax, ay = int(W * 0.785), int(H * 0.46)
    rx, ry = 208 * S, 80 * S
    for ang in (0, 60, 120):
        rot_ellipse(img, ax, ay, rx, ry, int(3 * S), (125, 211, 252, 105), ang)

    d = ImageDraw.Draw(img)
    # 전자 (궤도 위)
    for ang_deg, rot in ((300, 0), (35, 60), (210, 120)):
        rad = math.radians(ang_deg)
        ex, ey = rx * math.cos(rad), ry * math.sin(rad)
        a = math.radians(rot)
        px = ax + ex * math.cos(a) + ey * math.sin(a)
        py = ay - ex * math.sin(a) + ey * math.cos(a)
        r = 9 * S
        d.ellipse([px - r, py - r, px + r, py + r], fill=(251, 191, 36, 240))

    # 핵
    for rr, al in ((58, 26), (40, 55), (26, 255)):
        d.ellipse([ax - rr * S, ay - rr * S, ax + rr * S, ay + rr * S],
                  fill=(56, 189, 248, al))

    L = 92
    # eyebrow
    pill = "부산 해운대구 좌동 · 중1~고3 과학 전문"
    f_pill = ImageFont.truetype(FONT_R, int(21 * S))
    tw = d.textlength(pill, font=f_pill) / S
    rounded(img, (L, 92, L + tw + 44, 92 + 44), 22,
            fill=(255, 255, 255, 24), outline=(186, 230, 253, 95), width=1.4)
    d.text(((L + 22) * S, (92 + 22) * S), pill, font=f_pill,
           fill=(186, 230, 253), anchor="lm")

    # 제목
    text(d, (L, 168), "김선일 과학 학원", 90, (248, 250, 252), bold=1.5)

    # 골드 라인
    d.rounded_rectangle([L * S, 298 * S, (L + 74) * S, 304 * S],
                        radius=3 * S, fill=(251, 191, 36))

    # 부제
    text(d, (L, 330), "중1~고3 내신 · 수능 과학 전문", 43, (125, 211, 252), bold=0.5)
    text(d, (L, 396), "전교권 학생들이 모이는 과학 전문 학습 공간", 29, (200, 222, 235))

    # 칩
    chips = ["내신 · 수능 대비", "과학 전문", "전용 자습실"]
    f_chip = ImageFont.truetype(FONT_R, int(21 * S))
    cx = L
    for i, c in enumerate(chips):
        cw = d.textlength(c, font=f_chip) / S
        hot = i == 0
        rounded(img, (cx, 474, cx + cw + 40, 474 + 46), 12,
                fill=(251, 191, 36, 255) if hot else (255, 255, 255, 24),
                outline=None if hot else (255, 255, 255, 58), width=1.2)
        d.text(((cx + 20) * S, (474 + 23) * S), c, font=f_chip,
               fill=(15, 23, 42) if hot else (248, 250, 252), anchor="lm")
        cx += cw + 54

    # 전화
    f_tel = ImageFont.truetype(FONT_MONO, int(23 * S))
    d.text((L * S, 578 * S), "상담 0507-1408-9044", font=f_tel,
           fill=(150, 180, 202), anchor="lm")

    out = img.convert("RGB").resize((1200, 630), Image.LANCZOS)
    path = "work/kim-science-academy-site/og-image.png"
    out.save(path, "PNG", optimize=True)
    print("saved", path, out.size)


if __name__ == "__main__":
    main()
