"""2026-12-06 v4.9: 지도는 v4.7 모양(글씨 크기 그대로, 검정 Bold) + v4.8에서 바꾼 내용만 반영.
  12쪽 지속 Cold: 라벨에서 동 이름 삭제 / 18쪽 k 비교 2x2: 패널 제목에서 '일치 %' 삭제 / 7쪽: 도봉·송파 라벨 숨김, 양천·영등포 간격.
새 분석 없음. slide_text(DISP 없음)로 글자만 바꿈."""
import os
import re
import sys
import slide_text as ST
import map_style as MS
import paper_figures_v5 as P

ST.REPL += [
    (r"\s*\(k=20과 일치 \d+%\)", ""),
    (re.escape("성북구 남서부\n(삼선·돈암·정릉)"), "성북구 남서부"),
    (re.escape("동작구\n(상도·사당)"), "동작구"),
    (re.escape("강남구\n(압구정·청담)"), "강남구 압구정 일대"),
]
ST.DROP["접근성_1x4_fill.png"] = {"도봉구", "송파구"}
ST.NUDGE["접근성_1x4_fill.png"] = {"양천구": (-1500, -700), "영등포구": (900, 0)}

P.gu_poly = MS.clean_gu(P.gu_poly)
import fig_v3_1202 as V
D = f"{P.NAS}/manuscript/figures_2026-12-06_v49"
os.makedirs(D, exist_ok=True)
V.OUT = D
V.N_CLS = 5
V.persistent_cold()  # 12쪽
P.pr("저장:", D)
