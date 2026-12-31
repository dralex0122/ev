"""2026-12-04 v3.8: 6·7쪽 축척 아래로, Hot/Cold 비율 글씨 검정·크게, 10쪽 범례 '그 외'. 6단계(현재)와 5단계 비교판."""
import os
import paper_figures_v5 as P
import fig_v3_1202 as V
import fig_feedback_1202 as FB

D = f"{P.NAS}/manuscript/figures_2026-12-04_v38"
os.makedirs(f"{D}/5단계", exist_ok=True)
V.OUT = FB.OUT = D
V.row_maps("plain"); V.row_maps("fill")
# FB.palma_map()  # 첫 실행에서 완료
V.N_CLS = 5
V.OUT = f"{D}/5단계"
V.row_maps("plain"); V.row_maps("fill")
P.pr("저장:", D)
