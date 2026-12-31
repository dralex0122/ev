"""2026-12-05 v4.7: 기존 발표 그림 스크립트를 black_text를 켠 채로 다시 실행. 출력 폴더 이름만 새 폴더로 바꿔 실행(원본 폴더 보존).
사용: python run_black_1205.py <스크립트> <원래 폴더 이름> [스크립트 인자...]"""
import sys
import black_text  # noqa: F401
NEW = "figures_2026-12-05_v47_검정글씨"
fn, old, *args = sys.argv[1:]
src = open(fn, encoding="utf-8").read()
assert old in src, old
src = src.replace(old, NEW)
sys.argv = [fn] + [a.replace(old, NEW) for a in args]
exec(compile(src, fn, "exec"), {"__name__": "__main__", "__file__": fn})
