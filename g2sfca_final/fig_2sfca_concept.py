"""
2026-12-02: 발표 부록용 2SFCA 개념도(1단계 충전소 기준, 2단계 집계구 기준).
이채린 PPT의 병원·집 아이콘 설명 그림을 본 연구(급속 충전기·집계구 낮 생활인구·15분 통행)에 맞게 새로 그림.
분석 결과 아님(개념 설명용 그림). 출력: NAS manuscript/figures_2026-12-02_2sfca_concept/
"""
import os
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyBboxPatch, Polygon, FancyArrowPatch

plt.rcParams["font.family"] = "NanumGothic"
OUT = "/mnt/cowork/EV/manuscript/figures_2026-12-02_2sfca_concept"
INK, MUTED, GRAY = "#2b2b2b", "#666666", "#bdbdbd"
RED, BLUE, ORANGE = "#d73027", "#2166ac", "#f4a259"


def charger(ax, x, y, s=0.42, col=RED, faded=False):
    c = GRAY if faded else col
    ax.add_patch(FancyBboxPatch((x - s / 2, y - s / 2), s, s, boxstyle="round,pad=0.02,rounding_size=0.08",
                                facecolor="white", edgecolor=c, lw=2.4, zorder=5))
    b = np.array([[0.08, 0.40], [-0.14, 0.02], [0.0, 0.02], [-0.08, -0.40], [0.14, -0.02], [0.0, -0.02]]) * s
    ax.add_patch(Polygon(b + [x, y], closed=True, facecolor=c, edgecolor="none", zorder=6))


def oa(ax, x, y, s=0.42, faded=False, big=False):
    """수요 아이콘: 자동차 측면만(2026-12-02 사용자 요청: 네모 틀 없이 차 모양만)."""
    c = GRAY if faded else ORANGE
    s = s * 1.55 * (1.3 if big else 1)
    ax.add_patch(FancyBboxPatch((x - 0.36 * s, y - 0.16 * s), 0.72 * s, 0.2 * s,
                                boxstyle="round,pad=0,rounding_size=0.05", facecolor=c, edgecolor="none", zorder=6))
    cabin = np.array([[-0.22, 0.04], [-0.13, 0.2], [0.13, 0.2], [0.24, 0.04]]) * s + [x, y]
    ax.add_patch(Polygon(cabin, closed=True, facecolor=c, edgecolor="none", zorder=6))
    win = np.array([[-0.15, 0.06], [-0.1, 0.15], [0.09, 0.15], [0.15, 0.06]]) * s + [x, y]
    ax.add_patch(Polygon(win, closed=True, facecolor="white", edgecolor="none", zorder=7))
    for dx in (-0.2, 0.2):
        ax.add_patch(Circle((x + dx * s, y - 0.17 * s), 0.075 * s, facecolor=INK if not faded else GRAY,
                            edgecolor="white", lw=1.5, zorder=7))


def arrow(ax, p0, p1, w, col):
    ax.add_patch(FancyArrowPatch(p0, p1, arrowstyle="-|>", mutation_scale=10 + w * 3, lw=w, color=col,
                                 shrinkA=22, shrinkB=24, zorder=4))


def panel(step):
    col = RED if step == 1 else BLUE
    fig = plt.figure(figsize=(13.33, 7.5))
    ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 13.33); ax.set_ylim(0, 7.5); ax.axis("off")
    if step == 1:
        title, sub = "1단계  충전소 하나를 몇 명이 나눠 쓸까?", "충전소를 중심으로 15분 안에 닿는 범위를 그리고, 그 안의 낮 생활인구를 센다"
        steps = ["충전소 한 곳을 기준으로", "15분 안에 갈 수 있는 범위를 그려요", "범위 안 집계구의 낮 생활인구를 세요",
                 "가까운 집계구는 크게, 먼 집계구는 작게 세요"]
        res = ["결과: 충전소의 '여유' (R_j)", "(나눠 쓰는 사람이 적을수록 여유가 많아요)"]
    else:
        title, sub = "2단계  우리 집계구에서 충전소 가기 얼마나 좋을까?", "집계구를 중심으로 15분 안에 닿는 범위를 그리고, 그 안 충전소의 '여유'를 모두 더한다"
        steps = ["이번엔 집계구 하나를 기준으로", "15분 안에 갈 수 있는 범위를 그려요", "범위 안 충전소들의 '여유'(1단계)를 모아요",
                 "가까운 충전소는 크게, 먼 충전소는 작게 더해요"]
        res = ["결과: 집계구의 '접근성 점수' (A_i)", "(낮 생활인구 1,000명당, 클수록 충전하기 좋아요)"]
    ax.text(0.45, 7.0, title, fontsize=24, fontweight="bold", color=INK, va="center")
    ax.text(0.45, 6.45, sub, fontsize=14, color=MUTED, va="center")
    cx, cy, r = 3.6, 3.3, 2.15
    ax.add_patch(Circle((cx, cy), r, facecolor=col, alpha=0.07, edgecolor="none"))
    ax.add_patch(Circle((cx, cy), r, fill=False, edgecolor=col, lw=2, ls=(0, (5, 4))))
    ax.text(cx + r * 0.62, cy - r * 0.95, "15분 통행 범위", fontsize=13, color=col)
    inside = [(-1.05, 0.75), (0.45, 1.7), (1.85, -0.6), (-1.5, -1.3), (0.15, -1.2)]  # 거리 다양하게(선 굵기 차이)
    outside = [(-2.65, 1.6), (2.75, 1.15)]
    for dx, dy in inside:
        d = np.hypot(dx, dy) / r
        w = 0.8 + 6.5 * (np.exp(-0.5 * d ** 2) - np.exp(-0.5)) / (1 - np.exp(-0.5))
        p = (cx + dx, cy + dy)
        if step == 1:
            oa(ax, *p); arrow(ax, p, (cx, cy), w, col)
        else:
            charger(ax, *p, col=RED); arrow(ax, p, (cx, cy), w, col)
    for dx, dy in outside:
        (oa if step == 1 else charger)(ax, cx + dx, cy + dy, faded=True)
    if step == 1:
        charger(ax, cx, cy, s=0.62)
    else:
        oa(ax, cx, cy, big=True)
    x0 = 7.25
    for i, t in enumerate(steps):
        y = 5.55 - i * 0.62
        ax.text(x0, y, "①②③④"[i], fontsize=17, color=INK, va="center")
        ax.text(x0 + 0.45, y, t, fontsize=16, color=INK, va="center")
    for j, (lw, t) in enumerate([(6, "가까움 → 굵게(많이 반영)"), (3.5, "중간"), (1.2, "멂 → 가늘게(조금 반영)")]):
        y = 2.95 - j * 0.42
        ax.plot([x0, x0 + 0.95], [y, y], color=col, lw=lw, solid_capstyle="round")
        ax.text(x0 + 1.15, y, t, fontsize=13.5, color=INK, va="center")
    ax.text(x0, 1.35, res[0], fontsize=16, fontweight="bold", color=col, va="center")
    ax.text(x0, 0.9, res[1], fontsize=14, fontweight="bold", color=col, va="center")
    os.makedirs(OUT, exist_ok=True)
    fp = f"{OUT}/2SFCA_개념_{step}단계.png"
    fig.savefig(fp, dpi=200, facecolor="white")
    plt.close(fig)
    print("saved", fp)


if __name__ == "__main__":
    panel(1); panel(2)
