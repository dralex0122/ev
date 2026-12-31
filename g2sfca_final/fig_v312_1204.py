"""2026-12-04 v3.12: 4쪽 연구지역 지도 방위표 삭제(교수님 12/2 피드백)."""
import os
import paper_figures_v5 as P
import figure1_station_black_red as F1
D = f"{P.NAS}/manuscript/figures_2026-12-04_v312"
os.makedirs(D, exist_ok=True)
F1.OUT_DIR = D
F1.main(["F"])
P.pr("저장:", D)
