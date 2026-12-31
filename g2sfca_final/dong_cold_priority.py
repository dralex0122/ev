"""
2026-12-01: 정책적 함의 2(추가 자원 배치)용 행정동 후보 — 교수님 코멘트 [17](11/30).
기존 최종 결과(Gi* k=20 양측 95%, week_낮_normal 2021·2024)를 행정동 단위로 집계만 함. 새 분석 없음.

기준: 2021·2024년 모두 Cold Spot인 집계구(지속 Cold)가 많은 행정동.
행정동별 집계구 수, 지속 Cold 수·비율, 2024 Cold 비율, 2021·2024 생활인구 가중 평균 접근성을 표로 저장.

출력: NAS manuscript/tables_2026-12-01_dong/
"""
import os

import numpy as np
import pandas as pd

import paper_figures_v5 as P
import rerun_gistar95 as G

OUT = f"{P.NAS}/manuscript/tables_2026-12-01_dong"
os.makedirs(OUT, exist_ok=True)


def main():
    gdf = P.gdf
    df = pd.DataFrame({
        "oa_code": P.codes,
        "gu": gdf["TOT_REG_CD"].str[:5].map(G.R.GU_MAP).values,
        "dong": gdf["ADM_NM"].values,
        "c21": P.gi_year(2021),
        "c24": P.gi_year(2024),
        "s21": P.score(2021).reindex(P.codes).values,
        "s24": P.score(2024).reindex(P.codes).values,
    })
    df["cold_both"] = (df.c21 == "Cold Spot") & (df.c24 == "Cold Spot")
    df["cold24"] = df.c24 == "Cold Spot"
    P.pr("전체 집계구", len(df), "지속 Cold", int(df.cold_both.sum()), "2024 Cold", int(df.cold24.sum()))

    g = df.groupby(["gu", "dong"]).agg(
        n_oa=("oa_code", "size"),
        cold_both=("cold_both", "sum"),
        cold24=("cold24", "sum"),
        mean_s21=("s21", "mean"),
        mean_s24=("s24", "mean"),
    ).reset_index()
    g["cold_both_pct"] = (g.cold_both / g.n_oa * 100).round(1)
    g["cold24_pct"] = (g.cold24 / g.n_oa * 100).round(1)
    seoul24 = df.s24.mean()
    g["s24_vs_seoul"] = (g.mean_s24 / seoul24).round(2)
    g = g.sort_values(["cold_both", "cold_both_pct"], ascending=False)
    g.to_csv(f"{OUT}/행정동별_지속Cold_k20.csv", index=False, encoding="utf-8-sig")

    gu_sum = df.groupby("gu").agg(n_oa=("oa_code", "size"), cold_both=("cold_both", "sum")).sort_values(
        "cold_both", ascending=False)
    gu_sum.to_csv(f"{OUT}/구별_지속Cold_k20.csv", encoding="utf-8-sig")
    pd.set_option("display.width", 200)
    P.pr("\n=== 구별 지속 Cold ===\n", gu_sum.head(12).to_string())
    P.pr("\n=== 행정동 상위 25 (지속 Cold 수) ===\n", g.head(25).to_string(index=False))
    P.pr("\n=== 지속 Cold 비율 80% 이상, 집계구 10개 이상 ===\n",
         g[(g.cold_both_pct >= 80) & (g.n_oa >= 10)].to_string(index=False))
    P.pr("저장:", OUT)


if __name__ == "__main__":
    main()
