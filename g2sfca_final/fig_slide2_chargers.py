"""
2026-12-02: 발표 2쪽(연구 배경) 오른쪽 아래 그림 — 연도별 평일 낮 이용 가능한 급속 충전기 수(2021–2024년).
값은 최종 공급 데이터(구성표 표 2: 786·1,299·2,111·2,661기) 그대로. 새 분석 없음.
"""
import os
import matplotlib.pyplot as plt

plt.rcParams["font.family"] = "NanumGothic"
OUT = "/mnt/cowork/EV/manuscript/figures_2026-12-02_slide2"
YEARS, N = [2021, 2022, 2023, 2024], [786, 1299, 2111, 2661]
NAVY, LIGHT, INK = "#0D326F", "#9fb3d1", "#2b2b2b"

os.makedirs(OUT, exist_ok=True)
fig, ax = plt.subplots(figsize=(4.6, 3.3))
cols = [LIGHT, LIGHT, LIGHT, NAVY]
ax.bar([str(y) for y in YEARS], N, color=cols, width=0.62)
for i, v in enumerate(N):
    ax.text(i, v + 60, f"{v:,}기", ha="center", va="bottom", fontsize=11, color=INK,
            fontweight="bold" if i == 3 else "normal")
ax.text(-0.35, 2900, "2021→2024년 약 3.4배", fontsize=12, color=NAVY, fontweight="bold", va="top")
ax.set_ylim(0, 3100)
ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{int(v):,}"))
ax.set_ylabel("급속 충전기(기)", fontsize=10, color=INK)
ax.tick_params(labelsize=10, colors=INK)
ax.spines[["top", "right"]].set_visible(False)
ax.grid(axis="y", color="#e5e5e5", lw=0.6); ax.set_axisbelow(True)
fig.tight_layout()
fp = f"{OUT}/연도별_급속충전기수_2021-2024.png"
fig.savefig(fp, dpi=250, facecolor="white")
print("saved", fp)
