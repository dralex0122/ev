"""2026-12-04 v3.14: 빈틈·겹침 없는 구 분할(build_gu_coverage.py)로 발표 지도 전부 다시 그리기. 새 분석 없음.
4쪽 연구지역, 5쪽 흐름도 썸네일 3개, 6·7쪽 접근성(5단계), 8쪽 전이, 10쪽 Palma 집단, 11쪽 지속 Cold, 13쪽 감사 슬라이드, 17쪽 부록 k 비교."""
import os
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import map_style as MS
import paper_figures_v5 as P

P.gu_poly = MS.clean_gu(P.gu_poly)  # 다른 모듈을 불러오기 전에 바꿔 끼움(P.fill·base_axes·썸네일·부록이 이걸 씀)

import figure1_station_black_red as F1
import fig_v3_1202 as V
import fig_feedback_1202 as FB
import fig3_gu_labels as F3
import fig5_gu_labels as F5

D = f"{P.NAS}/manuscript/figures_2026-12-04_v314"
os.makedirs(D, exist_ok=True)
F1.OUT_DIR = V.OUT = FB.OUT = F3.OUT_DIR = F5.OUT = P.OUT = D

F1.main(["F"])                                  # 4쪽
V.N_CLS = 5
V.row_maps("plain"); V.row_maps("fill")         # 6·7쪽(5단계)
V.thumb_5class()                                # 5쪽 2단계 썸네일
V.persistent_cold()                             # 11쪽
FB.k20_map(); FB.palma_map()                    # 8·10쪽
P.thumbnails()                                  # 5쪽 1단계 썸네일(_thumb_t1)

tr = np.array([P.transition(a, b) for a, b in zip(P.gi_year(2021), P.gi_year(2024))])
fig, ax = plt.subplots(figsize=(3, 2.95))       # 5쪽 3단계 썸네일(fig_flow_thumbs_1202와 같은 코드)
P.fill(ax, tr, F5.MW_COLOR)
P.gu_poly.boundary.plot(ax=ax, color="#9a9a9a", linewidth=0.25)
ax.set_axis_off()
h = [mpatches.Patch(facecolor=F5.MW_COLOR[k], label=k) for k in ("Hot 유지", "신규 Hot", "Hot 이탈")]
fig.legend(handles=h, loc="lower center", ncol=3, frameon=False, fontsize=8, handlelength=1.0,
           handletextpad=0.35, columnspacing=0.8, bbox_to_anchor=(0.5, 0.0))
fig.subplots_adjust(left=0, right=1, top=1, bottom=0.13)
fig.savefig(f"{D}/_thumb_t4_mw_legend.png", dpi=220, transparent=True, bbox_inches="tight", pad_inches=0.02)
plt.close(fig)

F3.main(label_fs=5.5, tag="논문_구라벨축소_GiStar95_1202", stroke=1.6)   # 13쪽
r = F5.compute()
F5.presentation(r, r[20], colors=F5.MW_COLOR, legend_low=True, tag="_범례이동_mw색_1201")  # 17쪽
P.pr("저장:", D)
