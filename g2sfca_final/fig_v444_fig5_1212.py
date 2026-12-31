"""2026-12-12 v4.44: 6쪽 그림 5(급속 충전기 수·평균 접근성 지수) 다시 그림.
두 선이 겹쳐 끝점 숫자(3.39배·3.40배)가 어느 선인지 안 보인다는 의견 → 끝점 숫자를 없애고 범례 라벨에 값을 함께 표시.
새 분석 없음 — fig_v49_charts_1206.py 6쪽 부분과 같은 자료·같은 크기(3.6 x 1.75 in)."""
import os
import sys
import pandas as pd
import matplotlib.pyplot as plt

plt.rcParams["font.family"] = ["NanumGothic", "Nanum Gothic", "AppleGothic"]
plt.rcParams["axes.unicode_minus"] = False
NAS = "/mnt/cowork/EV" if os.path.exists("/mnt/cowork/EV") else "/Volumes/cowork/EV"
D = sys.argv[1] if len(sys.argv) > 1 else f"{NAS}/manuscript/figures_2026-12-12_v444"
os.makedirs(D, exist_ok=True)
INK, NAVY, GOLD = "#000000", "#0D326F", "#d08a1c"
FS = 12

d = pd.read_csv(f"{NAS}/output/recheck_2026-10-13/gistar95/interpretation/gu_score_supply_demand_by_year.csv")
g = d.groupby("year").agg(acc=("seoul_pop_weighted", "first"), n=("fast_eff", "sum"))
yrs = g.index.tolist()
ni, ai = g.n / g.n.iloc[0], g.acc / g.acc.iloc[0]
fig, ax = plt.subplots(figsize=(3.6, 1.75))
ax.plot(yrs, ni, color=NAVY, lw=2.2, marker="o", ms=5, label=f"급속 충전기 수(2024년 {ni.iloc[-1]:.2f}배)", zorder=3)
ax.plot(yrs, ai, color=GOLD, lw=2.2, ls=(0, (4, 2)), marker="s", ms=4.5, mfc="white", mew=1.6,
        label=f"평균 접근성(2024년 {ai.iloc[-1]:.2f}배)", zorder=4)
ax.set_xticks(yrs, [str(y) for y in yrs])
ax.set_yticks([1, 2, 3], ["1", "2", "3"])
ax.set_ylim(0.6, 4.3); ax.set_xlim(yrs[0] - 0.2, yrs[-1] + 0.2)
ax.set_ylabel("2021년 대비(배)", fontsize=FS, color=INK)
ax.spines[["top", "right"]].set_visible(False)
ax.spines[["left", "bottom"]].set_color(INK)
ax.tick_params(colors=INK, labelsize=FS, length=3)
ax.grid(axis="y", color="#e0e0e0", lw=0.6)
ax.set_axisbelow(True)
ax.legend(loc="upper left", frameon=False, fontsize=FS,
          handlelength=1.6, handletextpad=0.35, labelcolor=INK, borderaxespad=0.1, labelspacing=0.2)
fig.tight_layout(pad=0.2)
fig.savefig(f"{D}/충전기_접근성_지수_v444.png", dpi=300, facecolor="white")
print(pd.DataFrame({"n_idx": ni.round(3), "acc_idx": ai.round(3)}))
