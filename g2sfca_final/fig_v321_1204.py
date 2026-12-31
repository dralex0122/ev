"""2026-12-04 v3.21: 6쪽 범례 제목 띄움, 7쪽 Hot/Cold 범례 위로. 지도 내용은 v3.14와 같음(구 분할 경계, 5단계)."""
import os
import map_style as MS
import paper_figures_v5 as P
P.gu_poly = MS.clean_gu(P.gu_poly)
import fig_v3_1202 as V
V.OUT = f"{P.NAS}/manuscript/figures_2026-12-04_v321"
os.makedirs(V.OUT, exist_ok=True)
V.N_CLS = 5
V.row_maps("plain"); V.row_maps("fill")
P.pr("저장:", V.OUT)
