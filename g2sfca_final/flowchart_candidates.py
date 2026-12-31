"""
2026-11-27: 그림 2(연구 흐름도) 후보 3개 — 구성표 3-2의 4단계(전처리 → Gaussian 2SFCA → Gi* → 지니·Palma)에 맞춤.
A: 글자만 / B: 접근성·전이 지도 2단계에만 작은 지도 / C: 모든 단계에 작은 그림.
작은 지도는 paper_figures_v5.thumbnails()가 11/20에 만든 _thumb_t1(밀도+충전소)·t2(2024 접근성)·t4(2021→2024 전이) 재사용.
새 분석 없음(지니·Palma 값은 표 3/그림 6과 같음).

출력: NAS manuscript/figures_2026-11-27_flow/
"""
import os
import sys

import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

plt.rcParams["font.family"] = "NanumGothic"
plt.rcParams["axes.unicode_minus"] = False

NAS = sys.argv[1] if len(sys.argv) > 1 else "/mnt/cowork/EV"
THUMB = f"{NAS}/manuscript/figures_2026-11-20_v5"
OUT = f"{NAS}/manuscript/figures_2026-11-27_flow"
os.makedirs(OUT, exist_ok=True)
INK, MUTED, DARK, BOX, EDGE = "#222222", "#6b6b6b", "#3d4b5c", "#f4f5f7", "#c5cad1"

STEPS = [
    ("자료 전처리", ["공급: 공용 급속충전기", "(일반 이용 불가 제외)", "수요: 평일 낮 생활인구", "통행시간: 연도별 도로망"], "2021–2024년"),
    ("접근성 측정", ["Gaussian 2SFCA", "임계 통행시간 15분", "집계구 19,153개"], "결과 4-1"),
    ("공간 군집", ["Getis-Ord Gi*", "(KNN k=20, 양측 95%)", "Hot Spot 전이(2021→2024)", "이웃 수 민감도(k=10–30)"], "결과 4-2"),
    ("불평등", ["지니계수", "Palma 비", "(낮 생활인구 가중)"], "결과 4-3"),
]
GINI = [0.257, 0.241, 0.250, 0.227]
PALMA = [0.841, 0.803, 0.826, 0.738]


def gini_thumb():
    fp = f"{OUT}/_thumb_gini.png"
    fig, ax = plt.subplots(figsize=(3, 2.6))
    yrs = [2021, 2022, 2023, 2024]
    ax.plot(yrs, GINI, color=INK, lw=1.6, marker="o", ms=4, mfc="white", mew=1.2, label="지니")
    ax2 = ax.twinx()  # 축 눈금은 숨김 — 모식도용 추세 표시
    ax2.plot(yrs, PALMA, color="#b2182b", lw=1.6, marker="s", ms=4, mfc="white", mew=1.2, label="Palma")
    for a in (ax, ax2):
        a.set_yticks([]); a.spines[["top", "right", "left"]].set_visible(False)
    ax.set_xticks(yrs); ax.tick_params(axis="x", labelsize=9)
    h1, _ = ax.get_legend_handles_labels(); h2, _ = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2, ["지니계수", "Palma 비"], loc="upper right", frameon=False, fontsize=9, handlelength=1.6)
    fig.savefig(fp, dpi=220, facecolor="white", bbox_inches="tight", pad_inches=0.04)
    plt.close(fig)
    return fp


def draw(thumbs, name):
    n = len(STEPS)
    W, gap, H_box = 1.18, 0.30, 1.30
    top_img = 0.86 if any(thumbs) else 0
    fig_w = n * W + (n - 1) * gap
    fig, ax = plt.subplots(figsize=(fig_w * 2.2, (H_box + top_img + 0.75) * 2.2))
    ax.set_xlim(-0.05, fig_w + 0.05)
    ax.set_ylim(-0.32, H_box + top_img + 0.45)
    ax.set_axis_off()
    for i, (title, lines, tag) in enumerate(STEPS):
        x = i * (W + gap)
        ytop = H_box + top_img
        ax.text(x + W / 2, ytop + 0.29, f"{i + 1}", ha="center", va="center", fontsize=10, color="white",
                fontweight="bold", bbox=dict(boxstyle="circle,pad=0.28", facecolor=DARK, edgecolor="none"))
        ax.text(x + W / 2, ytop + 0.09, title, ha="center", va="center", fontsize=12, color=INK, fontweight="bold")
        if thumbs[i]:
            img = plt.imread(thumbs[i])
            h, w_ = img.shape[:2]
            ih = top_img * 0.92
            iw = ih * w_ / h
            if iw > W * 0.95:
                iw = W * 0.95; ih = iw * h / w_
            ax.imshow(img, extent=(x + (W - iw) / 2, x + (W + iw) / 2, H_box + 0.03, H_box + 0.03 + ih), zorder=1)
        ax.add_patch(FancyBboxPatch((x, 0), W, H_box, boxstyle="round,pad=0,rounding_size=0.04",
                                    facecolor=BOX, edgecolor=EDGE, linewidth=0.9))
        yy = H_box / 2 + (len(lines) - 1) * 0.105
        for j, line in enumerate(lines):
            ax.text(x + W / 2, yy - j * 0.21, line, ha="center", va="center", fontsize=9.5, color="#2b2b2b")
        ax.text(x + W / 2, -0.17, tag, ha="center", va="center", fontsize=9.5, color=MUTED)
        if i < n - 1:
            ax.add_patch(FancyArrowPatch((x + W + 0.04, H_box / 2), (x + W + gap - 0.04, H_box / 2),
                                         arrowstyle="-|>", mutation_scale=14, color=DARK, lw=1.3))
    ax.set_aspect("equal")
    fp = f"{OUT}/{name}"
    fig.savefig(fp, dpi=250, facecolor="white", bbox_inches="tight", pad_inches=0.05)
    plt.close(fig)
    print(fp)


def main():
    t1, t2, t4 = (f"{THUMB}/_thumb_t{k}.png" for k in (1, 2, 4))
    g = gini_thumb()
    draw([None] * 4, "그림2_흐름도_후보A_글자만.png")
    draw([None, t2, t4, None], "그림2_흐름도_후보B_지도2개.png")
    draw([t1, t2, t4, g], "그림2_흐름도_후보C_모든단계.png")


if __name__ == "__main__":
    main()
