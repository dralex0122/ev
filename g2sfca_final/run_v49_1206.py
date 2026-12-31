"""2026-12-06 v4.9: 기존 지도 스크립트를 출력 폴더만 바꿔 slide_text(검정 Bold·문구 교체, 글씨 크기는 그대로)를 걸고 다시 실행.
사용: python run_v48_1206.py 스크립트.py 기존폴더문자열 [스크립트 인자...]"""
import re
import sys
import slide_text as ST

NEW = "figures_2026-12-06_v49"
ST.REPL += [
    (r"\s*\(k=20과 일치 \d+%\)", ""),                               # 18쪽 패널 제목: 일치율 삭제
    (re.escape("성북구 남서부\n(삼선·돈암·정릉)"), "성북구 남서부"),  # 12쪽: 동 이름 대신 대략적 지역
    (re.escape("동작구\n(상도·사당)"), "동작구"),
    (re.escape("강남구\n(압구정·청담)"), "강남구 압구정 일대"),
]
ST.DROP["접근성_1x4_fill.png"] = {"도봉구", "송파구"}  # 7쪽: 키운 구 이름이 겹치는 것 정리(본문에 없는 구)
ST.NUDGE["접근성_1x4_fill.png"] = {"양천구": (-1500, -700), "영등포구": (900, 0)}
fn, old, *args = sys.argv[1:]
src = open(fn, encoding="utf-8").read()
assert old in src
src = src.replace(old, NEW)
sys.argv = [fn] + [a.replace(old, NEW) for a in args]
exec(compile(src, fn, "exec"), {"__name__": "__main__", "__file__": fn})
