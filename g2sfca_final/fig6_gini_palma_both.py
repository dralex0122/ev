"""
2026-12-02: 그림 6(지니계수·Palma 비 추이)에 집계구 단위(가중치 없음) 선을 추가한 판.
교수님 코멘트 [9](구성표 v4.4, 11/30): "낮 생활인구 가중과 그리드 갯수 두개 다 계산하는 것을 추천".
값은 inequality_gini_palma.py가 이미 계산해 둔 csv(낮인구·집계구 가중치)를 그대로 읽음. 새 분석 없음.

출력: NAS manuscript/figures_2026-12-02_fig6/
"""
import os

import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

from inequality_gini_palma import OUT_FP

plt.rcParams["font.family"] = "NanumGothic"
plt.rcParams["axes.unicode_minus"] = False

OUT = "/mnt/cowork/EV/manuscript/figures_2026-12-02_fig6"
INK = "#2b2b2b"
GRAY = "#8a8a8a"
SERIES = [("낮인구", "생활인구 가중", INK, "-", "o", 10),
          ("집계구", "집계구 단위(가중 없음)", GRAY, "--", "s", -16)]


def main():
    os.makedirs(OUT, exist_ok=True)
    df = pd.read_csv(OUT_FP)
    years = sorted(df.year.unique())
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.9))
    for ax, col, lab, ylab, fmt in [(axes[0], "gini", "(a) 지니계수", "지니계수", "{:.3f}"),
                                    (axes[1], "palma", "(b) Palma 비", "Palma 비", "{:.3f}")]:
        vals = []
        for w, name, c, ls, mk, dy in SERIES:
            v = df[df.weight == w].sort_values("year")[col].values
            vals += list(v)
            ax.plot(years, v, color=c, lw=1.6, ls=ls, marker=mk, ms=5, mfc="white", mew=1.4)
            for i, (x, y) in enumerate(zip(years, v)):
                # 양 끝 점은 선과 겹치지 않게 바깥쪽 옆으로
                if i == 0:
                    xy, ha = (-8, dy * 0.4), "right"
                elif i == len(v) - 1:
                    xy, ha = (8, dy * 0.4), "left"
                else:
                    # 2026-12-02: V자 바닥 위에 숫자를 달면 양쪽 선과 겹쳐서, 꺾인 방향의 바깥쪽에 배치
                    lo = y < v[i - 1] and y < v[i + 1]
                    xy, ha = (0, -13 if lo else 11), "center"
                ax.annotate(fmt.format(y), (x, y), textcoords="offset points", xytext=xy,
                            ha=ha, va="center", fontsize=8.5, color=c)
        ax.set_xlim(years[0] - 0.6, years[-1] + 0.6)
        ax.set_xticks(years)
        ax.set_title(lab, loc="left", fontsize=11, color=INK)
        ax.set_ylabel(ylab, fontsize=10)
        pad = (max(vals) - min(vals)) * 0.35
        ax.set_ylim(min(vals) - pad, max(vals) + pad)
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis="y", color="#e5e5e5", lw=0.6)
        ax.set_axisbelow(True)
    handles = [Line2D([], [], color=c, ls=ls, marker=mk, mfc="white", mew=1.4, lw=1.6, label=name)
               for _, name, c, ls, mk, _ in SERIES]
    fig.legend(handles=handles, loc="upper center", ncol=2, frameon=False, fontsize=10,
               bbox_to_anchor=(0.5, 1.0))
    fig.tight_layout(rect=[0, 0, 1, 0.92])
    fp = f"{OUT}/그림6_지니_Palma_추이_가중_비가중.png"
    fig.savefig(fp, dpi=250, facecolor="white")
    plt.close(fig)
    print(df[df.weight.isin(["낮인구", "집계구"])].pivot(index="year", columns="weight", values=["gini", "palma"]))
    print("saved", fp)


if __name__ == "__main__":
    main()
