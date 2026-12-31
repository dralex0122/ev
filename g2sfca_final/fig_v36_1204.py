"""2026-12-04 v3.6: 방위표 폭 넓힘(map_style) 후 발표 지도 + 지도 3안 다시 그리기. 기존 폴더는 그대로 두고 새 폴더에 저장."""
import os
import numpy as np
import paper_figures_v5 as P
import figure1_station_black_red as F1
import fig_v3_1202 as V
import fig_feedback_1202 as FB
import fig_alts_1204 as A

D = f"{P.NAS}/manuscript/figures_2026-12-04_v36"
os.makedirs(D, exist_ok=True)
F1.OUT_DIR = V.OUT = FB.OUT = D
F1.main(["F"])               # p4
V.row_maps("plain")          # p6
V.row_maps("fill")           # p7
V.persistent_cold()          # p11
FB.k20_map()                 # p8
FB.palma_map()               # p10

A.OUT = f"{D}/지도3안"
os.makedirs(A.OUT, exist_ok=True)
tr = np.array([P.transition(a, b) for a, b in zip(P.gi_year(2021), P.gi_year(2024))])
h21, h24 = P.gi_year(2021) == "Hot Spot", P.gi_year(2024) == "Hot Spot"
for how in ("ne", "nw", "nw_row"):
    A.access("row", "plain", how=how, name=f"방위표배치_{how}")
A.study_all()
A.access("row", "plain", name="p6_접근성_안1_1x4_6단계")
A.access("grid", "plain", name="p6_접근성_안2_2x2_6단계")
A.access("row", "plain", kind="q5", name="p6_접근성_안3_1x4_5분위_낮음높음")
A.access("row", "fill", name="p7_HotCold_안1_채움")
A.access("row", "hatch", name="p7_HotCold_안2_빗금")
A.access("row", "outline", name="p7_HotCold_안3_경계선만")
A.access("grid", "fill", name="p7_HotCold_안2짝_2x2_채움")
A.transition_all(tr, h21, h24)
A.palma_all()
P.pr("저장:", D)
