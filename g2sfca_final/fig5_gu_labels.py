"""
2026-12-01: 그림 5(이웃 수 k=10~30별 Hot 전이 5패널)에 구 경계·구 이름 라벨을 넣은 판.
교수님 코멘트 [11](11/30): 본문·발표에서 구 이름을 언급하면 그림에 구 라벨 필요.
그 외 분류·색·배치는 fig5_no_downtown.py와 같음. 새 분석 없음.

출력: NAS manuscript/figures_2026-12-01_fig5/
"""
import os

import numpy as np
import libpysal
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches

import paper_figures_v5 as P
import rerun_gistar95 as G
from knn_transition_k10_30 import KS, LABELS, panel_scale_bar

OUT = f"{P.NAS}/manuscript/figures_2026-12-01_fig5"
os.makedirs(OUT, exist_ok=True)


def label_gu(ax, fs):
    P.gu_poly.boundary.plot(ax=ax, color="#7a7a7a", linewidth=0.4, zorder=3)
    for name, r in P.gu_poly.iterrows():
        p = r.geometry.representative_point()
        ax.text(p.x, p.y, name, fontsize=fs, color=P.INK, ha="center", va="center", zorder=4,
                bbox=dict(boxstyle="round,pad=0.08", facecolor="white", edgecolor="none", alpha=0.55))


# 2026-12-01: 사용자 노트북(plot_two_model_hotspot_mw 등)의 Hot 빨강·Cold 파랑 팔레트(#d73027·#2166ac)에 맞춘 발표용 색
MW_COLOR = {"그 외": "#f0f0f0", "Hot 이탈": "#2166ac", "신규 Hot": "#fdae61", "Hot 유지": "#d73027"}


def compute():
    s21, s24 = P.score(2021), P.score(2024)
    res = {}
    for k in KS:
        w = libpysal.weights.KNN.from_array(P.pts, k=k)
        a = G.gi_classes_star95(P.gdf, w, s21)
        b = G.gi_classes_star95(P.gdf, w, s24)
        res[k] = np.array([P.transition(x, y) for x, y in zip(a, b)])
        P.pr(f"k={k} 완료")
    return res


def main(fs=6.3):
    res = compute()
    base = res[20]
    fig, axes = plt.subplots(2, 3, figsize=(15, 9.6))
    for ax, k in zip(axes.flat, KS):
        P.fill(ax, res[k], P.TRANS_COLOR)
        P.base_axes(ax)
        label_gu(ax, fs)
        sub = "기준" if k == 20 else f"k=20과 일치 {(res[k] == base).mean() * 100:.1f}%"
        ax.set_title(f"k = {k}  ({sub})", fontsize=12, color=P.INK, pad=2)
    P.north_arrow(axes[0, 0]); panel_scale_bar(axes[0, 0])
    lax = axes.flat[-1]; lax.set_axis_off()
    handles = [mpatches.Patch(facecolor=P.TRANS_COLOR[l], edgecolor="#bbb", label=l) for l in LABELS]
    lax.legend(handles=handles, loc="center", frameon=False, fontsize=13, title="2021→2024", title_fontsize=13)
    fig.subplots_adjust(left=0.01, right=0.99, top=0.96, bottom=0.02, wspace=0.02, hspace=0.08)
    fig.savefig(f"{OUT}/그림5_Hot전이_k별_5패널_구라벨.png", dpi=250, facecolor="white")
    plt.close(fig)
    presentation(res, base)
    P.pr("저장:", OUT)


def presentation(res, base, colors=None, legend_low=False, tag=""):
    """발표용: k=20을 크게(구 라벨), k=10·15·25·30은 오른쪽에 작게. 슬라이드 폭 약 780px에서 구 이름이 읽히는 크기."""
    fig = plt.figure(figsize=(12.4, 10.2))
    big = fig.add_axes([0.0, 0.0, 0.73, 1.0])
    colors = colors or P.TRANS_COLOR
    P.fill(big, res[20], colors)
    P.base_axes(big)
    label_gu(big, 15)
    big.set_title("k = 20 (기준)", fontsize=20, color=P.INK, pad=2, loc="left")
    if legend_low:  # 2026-12-02: 방위표가 지도(노원·강동)와 붙어 보여 그림 오른쪽 위 빈 곳으로 이동
        big.annotate("", xy=(0.715, 0.935), xytext=(0.715, 0.875), xycoords="figure fraction",
                     arrowprops=dict(facecolor=P.INK, edgecolor=P.INK, width=2.2, headwidth=10, headlength=11))
        fig.text(0.715, 0.945, "N", ha="center", va="bottom", fontsize=13, fontweight="bold", color=P.INK)
    else:
        P.north_arrow(big, x=0.95, y=0.90)
    if legend_low:  # 2026-12-02: 축척이 지도(강남·송파 남쪽)와 겹쳐 아래 여백을 늘리고 그 안에 배치
        y0, y1 = big.get_ylim()
        big.set_ylim(y0 - (y1 - y0) * 0.07, y1)
        panel_scale_bar(big, x0_frac=0.70, y_frac=0.015)
    else:
        panel_scale_bar(big, x0_frac=0.70, y_frac=0.03)
    handles = [mpatches.Patch(facecolor=colors[l], edgecolor="#bbb", label=l) for l in LABELS]
    if legend_low:  # 지도(강서구)와 붙지 않게 왼쪽 아래 빈 곳으로
        # 지도 축(equal aspect) 아래 빈 공간에 그림 좌표로 배치
        fig.legend(handles=handles, loc="lower left", frameon=False, fontsize=17, title="2021→2024",
                   title_fontsize=17, bbox_to_anchor=(0.01, 0.01), ncol=2, alignment="left",
                   columnspacing=1.2)
    else:
        big.legend(handles=handles, loc="upper left", frameon=False, fontsize=17, title="2021→2024",
                   title_fontsize=17, bbox_to_anchor=(0.0, 0.93))
    for i, k in enumerate([10, 15, 25, 30]):
        ax = fig.add_axes([0.745, 0.725 - i * 0.242, 0.255, 0.225])
        P.fill(ax, res[k], colors)
        P.base_axes(ax)
        ax.set_title(f"k = {k}  (일치 {(res[k] == base).mean() * 100:.0f}%)", fontsize=15, color=P.INK, pad=1)
    fig.savefig(f"{OUT}/그림5_발표용_k20크게_구라벨{tag}.png", dpi=250, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "pres_mw":
        r = compute()
        presentation(r, r[20], colors=MW_COLOR, legend_low=True, tag="_범례이동_mw색_1201")
        P.pr("저장:", OUT)
    else:
        main()
