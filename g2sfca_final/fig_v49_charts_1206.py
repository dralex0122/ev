"""2026-12-06 v4.9(v4.8 그래프에서 Bold 해제): 발표 그래프 3개(2쪽 충전기 수, 6쪽 충전기·접근성 지수, 10쪽 지니·Palma)를
슬라이드에 들어가는 크기 그대로(figsize = 표시 크기) 다시 그림. 글씨 전부 검정 12pt 이상, 보통 굵기(v4.8 전부 Bold → 과하다는 의견)(교수님: 회색 작은 글씨 싫어함).
새 분석 없음 — 값은 fig_slide2_chargers·fig_v4_trend_1205·fig6_gini_palma_both와 같은 자료."""
import os
import sys
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from inequality_gini_palma import OUT_FP

plt.rcParams["font.family"] = ["NanumGothic", "Nanum Gothic"]
plt.rcParams["font.weight"] = "normal"
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["axes.titleweight"] = plt.rcParams["axes.labelweight"] = "normal"
NAS = "/mnt/cowork/EV" if os.path.exists("/mnt/cowork/EV") else "/Volumes/cowork/EV"
D = sys.argv[1] if len(sys.argv) > 1 else f"{NAS}/manuscript/figures_2026-12-06_v49"
os.makedirs(D, exist_ok=True)
INK, NAVY, LIGHT, GOLD, DARKG = "#000000", "#0D326F", "#9fb3d1", "#d08a1c", "#5a5a5a"
FS = 12


def frame(ax):
    ax.spines[["top", "right"]].set_visible(False)
    ax.spines[["left", "bottom"]].set_color(INK)
    ax.tick_params(colors=INK, labelsize=FS, length=3)
    ax.grid(axis="y", color="#e0e0e0", lw=0.6)
    ax.set_axisbelow(True)


# ---------- 2쪽: 연도별 급속 충전기 수(표시 4.45 x 3.19 in) ----------
YEARS, N = [2021, 2022, 2023, 2024], [786, 1299, 2111, 2661]
fig, ax = plt.subplots(figsize=(4.45, 3.19))
ax.bar([str(y) for y in YEARS], N, color=[LIGHT] * 3 + [NAVY], width=0.62)
for i, v in enumerate(N):
    ax.text(i, v + 60, f"{v:,}기", ha="center", va="bottom", fontsize=FS, color=INK)
ax.text(-0.4, 3050, "2021→2024년 약 3.4배", fontsize=13, color=NAVY, va="top", fontweight="bold")
ax.set_ylim(0, 3200)
ax.set_yticks([0, 1000, 2000, 3000])
ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{int(v):,}"))
ax.set_ylabel("급속 충전기(기)", fontsize=FS, color=INK)
frame(ax)
fig.tight_layout(pad=0.3)
fig.savefig(f"{D}/연도별_급속충전기수_2021-2024_v49.png", dpi=300, facecolor="white")
plt.close(fig)

# ---------- 6쪽: 충전기 수·평균 접근성 지수(표시 3.6 x 1.75 in) ----------
d = pd.read_csv(f"{NAS}/output/recheck_2026-10-13/gistar95/interpretation/gu_score_supply_demand_by_year.csv")
g = d.groupby("year").agg(acc=("seoul_pop_weighted", "first"), n=("fast_eff", "sum"))
assert list(g.n) == N, g.n.tolist()
yrs = g.index.tolist()
ni, ai = g.n / g.n.iloc[0], g.acc / g.acc.iloc[0]
fig, ax = plt.subplots(figsize=(3.6, 1.75))
ax.plot(yrs, ni, color=NAVY, lw=2.2, marker="o", ms=5, label="급속 충전기 수", zorder=3)
ax.plot(yrs, ai, color=GOLD, lw=2.2, ls=(0, (4, 2)), marker="s", ms=4.5, mfc="white", mew=1.6,
        label="평균 접근성", zorder=4)
ax.annotate(f"{ni.iloc[-1]:.2f}배", (yrs[-1], ni.iloc[-1]), xytext=(7, 4), textcoords="offset points",
            fontsize=FS, color=INK, va="bottom", ha="left")
ax.annotate(f"{ai.iloc[-1]:.2f}배", (yrs[-1], ai.iloc[-1]), xytext=(7, -6), textcoords="offset points",
            fontsize=FS, color=INK, va="top", ha="left")
ax.set_xticks(yrs, [str(y) for y in yrs])
ax.set_yticks([1, 2, 3], ["1", "2", "3"])
ax.set_ylim(0.6, 3.9); ax.set_xlim(yrs[0] - 0.25, yrs[-1] + 1.05)
ax.set_ylabel("2021년 대비(배)", fontsize=FS, color=INK)
frame(ax)
ax.legend(loc="upper left", ncol=1, frameon=False, fontsize=FS, handlelength=1.6,
          handletextpad=0.35, labelcolor=INK, borderaxespad=0.1, labelspacing=0.25)
fig.tight_layout(pad=0.2)
fig.savefig(f"{D}/충전기_접근성_지수_v49.png", dpi=300, facecolor="white")
plt.close(fig)
print(pd.DataFrame({"n_idx": ni.round(3), "acc_idx": ai.round(3)}))

# ---------- 10쪽: 지니계수·Palma 비(표시 7.08 x 3.07 in) ----------
df = pd.read_csv(OUT_FP)
years = sorted(df.year.unique())
SERIES = [("낮인구", "생활인구 가중", INK, "-", "o", 11),
          ("집계구", "집계구 단위(가중 없음)", DARKG, "--", "s", -15)]
fig, axes = plt.subplots(1, 2, figsize=(7.08, 3.07))
for ax, col, lab in [(axes[0], "gini", "(a) 지니계수"), (axes[1], "palma", "(b) Palma 비")]:
    vals = []
    for w, name, c, ls, mk, dy in SERIES:
        v = df[df.weight == w].sort_values("year")[col].values
        vals += list(v)
        ax.plot(years, v, color=c, lw=1.8, ls=ls, marker=mk, ms=5, mfc="white", mew=1.5)
        for i, (x, y) in enumerate(zip(years, v)):
            if i == 0:
                xy, ha = (-7, dy * 0.35), "right"
            elif i == len(v) - 1:
                xy, ha = (7, dy * 0.35), "left"
            else:  # 실선은 점 위(V자 바닥이면 점 아래), 점선은 점 아래(꼭짓점이면 더 아래로) — 선과 겹치지 않게
                lo = y < v[i - 1] and y < v[i + 1]
                if dy > 0:
                    xy = (0, 25) if lo else (0, 13)
                else:
                    xy = (0, -14 if lo else -22)
                ha = "center"
            ax.annotate(f"{y:.3f}", (x, y), textcoords="offset points", xytext=xy,
                        ha=ha, va="center", fontsize=FS, color=INK)
    ax.set_xlim(years[0] - 0.75, years[-1] + 0.75)
    ax.set_xticks(years)
    ax.set_title(lab, loc="left", fontsize=FS + 1, color=INK, pad=4)
    pad = (max(vals) - min(vals)) * 0.45
    ax.set_ylim(min(vals) - pad, max(vals) + pad)
    ax.set_yticks([])
    ax.spines["left"].set_visible(False)
    frame(ax)
    ax.spines["left"].set_visible(False)
handles = [Line2D([], [], color=c, ls=ls, marker=mk, mfc="white", mew=1.5, lw=1.8, label=name)
           for _, name, c, ls, mk, _ in SERIES]
fig.legend(handles=handles, loc="upper center", ncol=2, frameon=False, fontsize=FS, bbox_to_anchor=(0.5, 1.0),
           labelcolor=INK)
fig.tight_layout(rect=[0, 0, 1, 0.9], w_pad=1.5)
fig.savefig(f"{D}/그림10_지니_Palma_v49.png", dpi=300, facecolor="white")
plt.close(fig)
print(df[df.weight.isin(["낮인구", "집계구"])].pivot(index="year", columns="weight", values=["gini", "palma"]))
print("저장:", D)
