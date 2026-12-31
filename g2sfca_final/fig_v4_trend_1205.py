"""
2026-12-05 v4 (12/4 교수님 코멘트, 6쪽): 연도별 급속 충전기 수와 평균 접근성을 한 그래프에.
두 값의 단위가 달라 2021년 = 1로 지수화(이중 축 대신). 새 분석 없음 — 기존 결과 표 값 그대로:
  충전기(최종 공급): 786·1,299·2,111·2,661기
  평균 접근성(낮 생활인구 가중, 1,000명당): gistar95/interpretation/gu_score_supply_demand_by_year.csv 의 seoul_pop_weighted
생활인구 가중 평균 = 총 공급 / 총 수요라서 두 선은 수요 변화(±0.5%)만큼만 차이 남.
"""
import sys
import pandas as pd
import matplotlib.pyplot as plt

plt.rcParams["font.family"] = ["NanumGothic", "Nanum Gothic"]  # 서버 / Mac 이름
NAS = "/mnt/cowork/EV" if __import__("os").path.exists("/mnt/cowork/EV") else "/Volumes/cowork/EV"
OUT = sys.argv[1] if len(sys.argv) > 1 else "trend_index.png"

d = pd.read_csv(f"{NAS}/output/recheck_2026-10-13/gistar95/interpretation/gu_score_supply_demand_by_year.csv")
g = d.groupby("year").agg(acc=("seoul_pop_weighted", "first"), n=("fast_eff", "sum"))
assert list(g.n) == [786, 1299, 2111, 2661], g.n.tolist()
yrs = g.index.tolist()
ni, ai = g.n / g.n.iloc[0], g.acc / g.acc.iloc[0]

INK, NAVY, GOLD = "#000000", "#1f3b73", "#d08a1c"
fig, ax = plt.subplots(figsize=(3.6, 1.75), dpi=300)  # 슬라이드에 100% 크기로 넣음(글자 pt 그대로)
ax.plot(yrs, ni, color=NAVY, lw=2.2, marker="o", ms=5, label="급속 충전기 수", zorder=3)
ax.plot(yrs, ai, color=GOLD, lw=2.2, ls=(0, (4, 2)), marker="s", ms=4.5, mfc="white", mew=1.6,
        label="평균 접근성(생활인구 가중)", zorder=4)
ax.annotate(f"충전기 {ni.iloc[-1]:.2f}배", (yrs[-1], ni.iloc[-1]), xytext=(7, 5), textcoords="offset points",
            fontsize=10.5, color=INK, va="bottom", ha="left")
ax.annotate(f"접근성 {ai.iloc[-1]:.2f}배", (yrs[-1], ai.iloc[-1]), xytext=(7, -7), textcoords="offset points",
            fontsize=10.5, color=INK, va="top", ha="left")
ax.set_xticks(yrs, [f"{y}" for y in yrs], fontsize=10, color=INK)
ax.set_yticks([1, 2, 3], ["1", "2", "3"], fontsize=10, color=INK)
ax.set_ylim(0.6, 3.9); ax.set_xlim(yrs[0] - 0.25, yrs[-1] + 1.15)
ax.set_ylabel("2021년 대비(배)", fontsize=10, color=INK)
ax.grid(axis="y", color="#dddddd", lw=0.6); ax.set_axisbelow(True)
for s in ("top", "right"): ax.spines[s].set_visible(False)
for s in ("left", "bottom"): ax.spines[s].set_color("#555555")
ax.tick_params(colors=INK, length=3)
ax.legend(loc="lower center", bbox_to_anchor=(0.5, 0.98), ncol=2, frameon=False, fontsize=9.5, handlelength=1.8,
          columnspacing=0.8, handletextpad=0.4, labelcolor=INK)
fig.tight_layout(pad=0.3)
fig.savefig(OUT, dpi=300, facecolor="white")
print("저장:", OUT)
print(pd.DataFrame({"n": g.n, "acc_x1000": (g.acc * 1000).round(4), "n_idx": ni.round(3), "acc_idx": ai.round(3)}))
