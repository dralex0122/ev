"""2026-12-06 v4.17(v4.16 + 4쪽 위·아래 줄 간격 넓힘). v4.16(v4.15 + 14쪽 감사 지도·18쪽 부록 지도 글씨 키움, 부록 k 표기 "k=20(기준)"으로 통일). v4.15: 12쪽 강남 라벨을 "강남구 북부"로 통일. v4.14: v4.8과 같은 글씨 크기·검정·문구 교체, 다만 굵게 바꾸지 않음(사용자: v4.8 볼드 과다). 출력 폴더만 바꿔 다시 실행.
사용: python run_v48_1206.py 스크립트.py 기존폴더문자열 [스크립트 인자...]"""
import re
import sys
import matplotlib.pyplot as plt
import slide_text as ST
ST.BOLD = False
import figure1_station_black_red as F1
F1.HSPACE_F = 0.16  # 4쪽: 2021년 축척과 2023년 제목 사이 간격
plt.rcParams["font.weight"] = "normal"

NEW = "figures_2026-12-06_v417"
ST.DISP.update({  # 파일명: (슬라이드 표시 폭 in, 최소 pt, 구 이름 최소 pt)
    "그림1_후보F_기존검정_신규빨강.png": (5.95, 12, 10.5),        # 4쪽
    "_thumb_t1_legend.png": (2.6, 12, 10),                         # 5쪽 1번
    "_thumb_t2_5class_legend.png": (2.6, 12, 10),                  # 5쪽 2번
    "접근성_1x4_plain.png": (12.6, 12, 10),                         # 6쪽
    "접근성_1x4_fill.png": (12.6, 12, 10),                          # 7쪽
    "p8_Hot전이_k20_단독_구라벨.png": (6.26, 12, 10.5),             # 8쪽
    "p9후보_Palma집단_지도_2021_2024.png": (8.45, 12, 10),          # 11쪽
    "결론_지속Cold_검토지역.png": (5.46, 12, 12),                   # 12쪽(라벨 3개 같은 크기)
    "감사_접근성HotCold_2x2.png": (6.31, 12, 10),                   # 14쪽
    "부록_k20_기준.png": (5.7, 12, 10),                             # 18쪽 (b)
    "부록_k10_15_25_30_2x2.png": (4.73, 12, 10),                    # 18쪽 (a)
})
ST.REPL += [
    (r"\s*\(k=20과 일치 \d+%\)", ""),                               # 18쪽 패널 제목: 일치율 삭제
    (r"^k = (\d+)$", r"k=\1"),                                       # 18쪽: 캡션과 같은 'k=10' 표기
    (re.escape("k = 20 (기준)"), "k=20(기준)"),
    (re.escape("성북구 남서부\n(삼선·돈암·정릉)"), "성북구 남서부"),  # 12쪽: 동 이름 대신 대략적 지역
    (re.escape("동작구\n(상도·사당)"), "동작구"),
    (re.escape("강남구\n(압구정·청담)"), "강남구 북부"),
]
ST.DROP["접근성_1x4_fill.png"] = {"도봉구", "송파구"}  # 7쪽: 키운 구 이름이 겹치는 것 정리(본문에 없는 구)
ST.NUDGE["접근성_1x4_fill.png"] = {"양천구": (-1500, -700), "영등포구": (900, 0)}
fn, old, *args = sys.argv[1:]
src = open(fn, encoding="utf-8").read()
assert old in src
src = src.replace(old, NEW)
sys.argv = [fn] + [a.replace(old, NEW) for a in args]
exec(compile(src, fn, "exec"), {"__name__": "__main__", "__file__": fn})
