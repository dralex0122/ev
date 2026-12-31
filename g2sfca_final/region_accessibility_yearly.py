"""
2026-11-27: 구성표 4-1 "공간 패턴의 변화"를 Hot Spot 개수 대신 접근성 값으로 쓰기 위한 집계.
최종 점수(week_낮_normal)를 연도별 평일 낮 생활인구로 가중해 서울 전체·도심(종로·중구)·5개 생활권 평균을 구함.
새 분석 아님 — 기존 점수를 권역별로 평균만 냄(서울 전체 값은 표 3의 평균 접근성과 같아야 함).

출력: NAS manuscript/tables_2026-11-27_region/
"""
import os

import numpy as np
import pandas as pd

import paper_figures_v5 as P
import rerun_gistar95 as G
from g2sfca_final_supply import D1_FP
from new_supply_location_analysis import REGION, GU2REGION

YEARS = [2021, 2022, 2023, 2024]
OUT = f"{P.NAS}/manuscript/tables_2026-11-27_region"
os.makedirs(OUT, exist_ok=True)


def main():
    codes = P.codes
    gu = P.gdf["TOT_REG_CD"].str[:5].map(G.R.GU_MAP).values
    region = pd.Series(gu).map(GU2REGION).values
    downtown = np.isin(gu, P.DOWNTOWN)
    d1 = pd.read_csv(D1_FP, dtype={"집계구코드": str})
    rows = []
    for y in YEARS:
        a = P.score(y).reindex(codes).fillna(0).values
        w = d1[d1.year == y].set_index("집계구코드")["낮_avg"].astype(float).reindex(codes).fillna(0).values
        groups = [("서울 전체", np.ones(len(a), bool)), ("도심(종로·중구)", downtown)]
        groups += [(r, region == r) for r in REGION]
        for name, m in groups:
            rows.append({"year": y, "group": name, "n_oa": int(m.sum()),
                         "acc_wmean": float(np.average(a[m], weights=w[m])),
                         "acc_median": float(np.median(a[m]))})
        P.pr(f"{y} 완료")
    df = pd.DataFrame(rows)
    seoul = df[df.group == "서울 전체"].set_index("year").acc_wmean
    df["ratio_to_seoul"] = (df.acc_wmean / df.year.map(seoul)).round(3)
    df.to_csv(f"{OUT}/평균접근성_연도별_권역.csv", index=False, encoding="utf-8-sig")
    order = ["서울 전체", "도심(종로·중구)"] + list(REGION)
    for col, nd in [("acc_wmean", 3), ("ratio_to_seoul", 2)]:
        piv = df.pivot(index="group", columns="year", values=col).reindex(order).round(nd)
        P.pr(f"\n=== {col} ===\n", piv.to_string())
    g = df.pivot(index="group", columns="year", values="acc_wmean").reindex(order)
    P.pr("\n=== 2024/2021 배수 ===\n", (g[2024] / g[2021]).round(2).to_string())
    P.pr("저장:", OUT)


if __name__ == "__main__":
    main()
