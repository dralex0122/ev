"""2026-12-09 v4.24: 4쪽·9쪽·10쪽 그림을 문구·색만 바꿔 다시 그림. 새 분석 없음(기존 스크립트를 그대로 실행).
  4쪽 연구지역 지도: '그해 신규 충전소' → '당해 신규 충전소', 신규 점 색 후보(형광노랑·민트)  — v4.17 실행 설정 그대로
  9쪽 도심 Cold Spot 지도: ColorBrewer RdYlBu 색                                             — v4.7 검정 글씨 설정 그대로
  10쪽 지니·Palma: 점선 범례 '집계구 단위(가중 없음)' → '집계구 수(가중 없음)'              — v4.9 설정 그대로
사용:
  python run_v424_1209.py s4 <출력폴더> <파일 꼬리> <신규 점 hex> [<당해|그해>]
  python run_v424_1209.py s10 <출력폴더> [점선 범례 문구]
  python run_v424_1209.py s9 <출력파일> <안: 4|5> [Cold 경계 hex]
  python run_v424_1209.py s4v <출력폴더> <파일 꼬리> <기존 hex> <신규 hex> <땅 hex> <구 경계 hex> <서울 외곽선 hex>   4쪽 색 조합 후보
  python run_v424_1209.py s5t2 <출력폴더>        5쪽 2번 썸네일: 범례를 '낮음 ■■■■■ 높음' 한 줄 막대로(v4.14 설정)
  python run_v424_1209.py s5t4 <출력폴더> [문구]  5쪽 4번 썸네일: 점선 범례 '집계구 단위' → '집계구 수'(v4.7 설정)
  python run_v424_1209.py s12 <출력폴더> [축척 x비율 y비율 범례 y]  12쪽 지속 Cold 지도(v4.17 설정), 인자를 주면 축척 추가·범례 내림
"""
import re
import sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

mode, out, *rest = sys.argv[1:]


def run(fn, reps, argv):
    src = open(fn, encoding="utf-8").read()
    for a, b in reps:
        assert src.count(a) == 1, a
        src = src.replace(a, b)
    sys.argv = [fn] + argv
    exec(compile(src, fn, "exec"), {"__name__": "__main__", "__file__": fn})


if mode == "s4":
    import slide_text as ST
    ST.BOLD = False
    plt.rcParams["font.weight"] = "normal"
    tail, color, word = rest[0], rest[1], (rest[2] if len(rest) > 2 else "당해")
    name = f"그림1_후보F_기존검정_신규{tail}.png"
    ST.DISP.update({name: (5.95, 12, 10.5)})  # v4.17과 같은 표시 폭·최소 글씨
    run("figure1_station_black_red.py",
        [('OUT_DIR = f"{NAS}/manuscript/figures_2026-11-27_studyarea"', f'OUT_DIR = "{out}"'),
         ("HSPACE_F = 0.08", "HSPACE_F = 0.16"),  # v4.17: 2021년 축척과 2023년 제목 사이 간격
         ('OLD_C, NEW_C = "#1a1a1a", "#d7191c"', f'OLD_C, NEW_C = "#1a1a1a", "{color}"'),
         ('label="그해 신규 충전소"', f'label="{word} 신규 충전소"'),
         ('f"{OUT_DIR}/그림1_후보{k}_기존검정_신규빨강.png"', f'f"{{OUT_DIR}}/{name}"')],
        ["F"])

elif mode == "s10":
    import slide_text as ST
    ST.BOLD = False  # 지금 슬라이드 그림(보통 굵기)과 같게
    plt.rcParams["font.weight"] = "normal"
    lab = rest[0] if rest else "집계구 수(가중 없음)"
    reps = [] if lab == "집계구 단위(가중 없음)" else [('"집계구 단위(가중 없음)"', f'"{lab}"')]
    run("fig_v49_charts_1206.py", reps, [out])

elif mode == "s9":
    import black_text  # noqa: F401  v4.7 검정 글씨
    which = rest[0]
    # ColorBrewer RdYlBu(https://colorbrewer2.org/?type=diverging&scheme=RdYlBu&n=5): 높음=빨강, 낮음=파랑
    if which == "4":  # 기존 4구간 그대로, n=5에서 가운데 노랑만 뺀 4색(= ColorBrewer RdYlBu n=4)
        reps = [('PAL = ["#f2f2f2", "#c8c8c8", "#fdae6b", "#e6550d"]', 'PAL = ["#2c7bb6", "#abd9e9", "#fdae61", "#d7191c"]')]
    else:  # 5구간: 중앙값 부근(0.9–1.1)을 가운데 노랑으로
        reps = [("BINS = [0, 0.75, 1.0, 1.5, np.inf]", "BINS = [0, 0.75, 0.9, 1.1, 1.5, np.inf]"),
                ('LABS = ["0.75 미만", "0.75–1", "1–1.5", "1.5 이상"]', 'LABS = ["0.75 미만", "0.75–0.9", "0.9–1.1", "1.1–1.5", "1.5 이상"]'),
                ('PAL = ["#f2f2f2", "#c8c8c8", "#fdae6b", "#e6550d"]', 'PAL = ["#2c7bb6", "#abd9e9", "#ffffbf", "#fdae61", "#d7191c"]'),
                ("ncol=5, frameon=False, fontsize=12.5", "ncol=6, frameon=False, fontsize=12.5"),
                ("columnspacing=0.9, handletextpad=0.4", "columnspacing=0.55, handletextpad=0.3")]  # 6칸이 한 줄에 들어가게
    # 12/9 사용자: 범례를 칸 나열 대신 6쪽처럼 한 줄 막대(색이 붙은 막대 + 경계값 눈금)로
    old_leg = """h = [mpatches.Patch(facecolor=c, edgecolor="#8c8c8c", lw=0.5, label=l) for c, l in zip(PAL, LABS)]
h.append(Line2D([0], [0], color=COLD, lw=2.0, label="2024년 Cold Spot"))
fig.legend(handles=h, loc="lower center", ncol=5, frameon=False, fontsize=12.5, handlelength=1.3,
           columnspacing=0.9, handletextpad=0.4, bbox_to_anchor=(0.5, 0.0),
           title="서울 집계구 중앙값 대비(배)", title_fontsize=12.5)"""
    new_leg = """from matplotlib.colors import ListedColormap
_n = len(PAL)
cax = fig.add_axes([0.10, 0.06, 0.48, 0.03])
cax.imshow(np.arange(_n)[None, :], cmap=ListedColormap(PAL), aspect="auto", extent=(0, _n, 0, 1))
cax.set_yticks([])
_mx = max(dt_oa.as_r.max(), dt_oa.c_r.max())  # 12/9 사용자: 왼쪽 끝 0, 오른쪽 끝 최댓값(두 지도 중 큰 값)
print(f"막대 오른쪽 끝 최댓값 {_mx:.3f}배 (도달 공급 최대 {dt_oa.as_r.max():.3f}, 경쟁 수요 최대 {dt_oa.c_r.max():.3f})")
cax.set_xticks(np.arange(0, _n + 1), ["0"] + [f"{e:g}" for e in BINS[1:-1]] + [f"{_mx:.2f}"], fontsize=12)
cax.tick_params(length=3)
for _s in cax.spines.values():
    _s.set_linewidth(0.5)
cax.set_title("서울 집계구 중앙값 대비(배)", fontsize=12.5, loc="left", pad=4)
fig.legend(handles=[Line2D([0], [0], color=COLD, lw=2.0, label="2024년 Cold Spot")], loc="center left",
           bbox_to_anchor=(0.63, 0.075), frameon=False, fontsize=12.5, handlelength=1.6, handletextpad=0.5)"""
    reps = [r for r in reps if not r[0].startswith(("ncol=5", "columnspacing"))]
    reps.append((old_leg, new_leg))
    reps.append(("LEG_H = 0.82 / H", "LEG_H = 1.05 / H"))  # 막대 제목이 축척과 겹치지 않게 아래 자리 넓힘
    if len(rest) > 1:  # Cold Spot 경계 색 바꿔 보기(기본은 기존 진파랑 + 흰 테두리)
        reps.append(('INK, COLD = "#000000", "#08519c"', f'INK, COLD = "#000000", "{rest[1]}"'))
    run("fig_v41_downtown_1205.py", reps, [out])

elif mode == "s5t2":
    import slide_text as ST  # v4.14 실행기와 같은 설정(굵게 바꾸지 않음, 슬라이드에서 12pt 이상)
    ST.BOLD = False
    plt.rcParams["font.weight"] = "normal"
    ST.DISP.update({"_thumb_t2_5class_legend.png": (2.6, 12, 10)})
    old_call = """map_thumb(f"{D}/_thumb_t2_5class_legend.png", draw2,
          [mpatches.Patch(facecolor=c, edgecolor="#999", linewidth=0.3) for c in c5], ["낮음", "", "", "", "높음"])"""
    new_call = """def _bar(fig):  # 12/9: 6쪽처럼 색이 붙은 한 줄 막대, 양 끝에 낮음·높음
    from matplotlib.colors import ListedColormap
    cax = fig.add_axes([0.25, 0.055, 0.5, 0.055])
    cax.imshow(np.arange(5)[None, :], cmap=ListedColormap(c5), aspect="auto", extent=(0, 5, 0, 1))
    cax.set_xticks([]); cax.set_yticks([])
    for _s in cax.spines.values():
        _s.set_linewidth(0.5)
    cax.text(-0.25, 0.5, "낮음", ha="right", va="center", fontsize=LFS, transform=cax.transData)
    cax.text(5.25, 0.5, "높음", ha="left", va="center", fontsize=LFS, transform=cax.transData)
map_thumb(f"{D}/_thumb_t2_5class_legend.png", draw2, extra=_bar)"""
    run("fig_v317_1204.py",
        [('D = f"{P.NAS}/manuscript/figures_2026-12-04_v317"', f'D = "{out}"'), (old_call, new_call)], [])

elif mode == "s5t4":
    import black_text  # noqa: F401  v4.7 검정 글씨(지금 슬라이드 그림과 같은 설정)
    lab = rest[0] if rest else "집계구 수"
    reps = [] if lab == "집계구 단위" else [('fig.legend(hl, ["생활인구 가중", "집계구 단위"]', f'fig.legend(hl, ["생활인구 가중", "{lab}"]')]
    run("fig_v41_flow34_1205.py", reps, [out])

elif mode == "s4v":  # 12/10: 4쪽 기존·신규 대비 색 조합 후보(땅·경계 색도 바꿈). v4.17 설정 그대로
    import slide_text as ST
    import map_style as MS
    ST.BOLD = False
    plt.rcParams["font.weight"] = "normal"
    tail, old_c, new_c, land, gu_c, out_c = rest[:6]
    MS.GU_C, MS.OUTLINE_C = gu_c, out_c
    name = f"그림1_후보F_{tail}.png"
    ST.DISP.update({name: (5.95, 12, 10.5)})
    run("figure1_station_black_red.py",
        [('OUT_DIR = f"{NAS}/manuscript/figures_2026-11-27_studyarea"', f'OUT_DIR = "{out}"'),
         ("HSPACE_F = 0.08", "HSPACE_F = 0.16"),
         ('OLD_C, NEW_C = "#1a1a1a", "#d7191c"', f'OLD_C, NEW_C = "{old_c}", "{new_c}"\nLAND = "{land}"'),
         ('label="그해 신규 충전소"', 'label="당해 신규 충전소"'),
         ('f"{OUT_DIR}/그림1_후보{k}_기존검정_신규빨강.png"', f'f"{{OUT_DIR}}/{name}"')],
        ["F"])


elif mode == "s12":  # 12/11: 12쪽 지속 Cold 지도. v4.17 설정 그대로, 인자를 주면 왼쪽 아래 축척(0·5·10 km) 추가·범례를 지도와 띄움
    import re as _re
    import slide_text as ST
    ST.BOLD = False
    plt.rcParams["font.weight"] = "normal"
    ST.DISP.update({"결론_지속Cold_검토지역.png": (5.46, 12, 12)})
    ST.REPL += [(_re.escape("성북구 남서부\n(삼선·돈암·정릉)"), "성북구 남서부"),
                (_re.escape("동작구\n(상도·사당)"), "동작구"),
                (_re.escape("강남구\n(압구정·청담)"), "강남구 북부")]
    reps = [('OUT = f"{P.NAS}/manuscript/figures_2026-12-02_v3"', f'OUT = "{out}"'),
            ('    for m in ("plain", "fill", "hatch"):\n        row_maps(m)\n    thumb_5class()\n    persistent_cold()\n    palma_by_gu()',
             '    persistent_cold()')]
    if rest:
        bx, by, ly = rest[:3]
        reps += [('    MS.north_arrow(ax, 0.99, 0.99, 0.08, scale=0.77, corner="ne")\n    fig.savefig(f"{OUT}/결론_지속Cold',
                  f'    MS.north_arrow(ax, 0.99, 0.99, 0.08, scale=0.77, corner="ne")\n    low_scale_bar(ax, {bx}, {by})\n    fig.savefig(f"{{OUT}}/결론_지속Cold'),
                 ('bbox_to_anchor=(1.03, -0.02))\n    fig.subplots_adjust(left=0, right=1, top=1, bottom=0)',
                  f'bbox_to_anchor=(1.03, {ly}))\n    fig.subplots_adjust(left=0, right=1, top=1, bottom=0)')]
    run("fig_v3_1202.py", reps, [])
