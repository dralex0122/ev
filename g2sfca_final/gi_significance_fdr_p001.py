"""
2026-12-27: 교수님 코멘트(12/12 발표) 1번 — Gi* 유의성 기준 비교.
2SFCA 점수·KNN(k=20)·Gi*(star=True, 정규근사 z)는 최종판 그대로 두고 유의성 판정만 바꿈.
  p05  : 현재 기준. 양측 p<0.05
  fdr05: Benjamini-Hochberg FDR 5% (연도별로 전체 집계구를 한 묶음으로 보정)
  fdr01: 같은 방법, FDR 1%
  p001 : 양측 p<0.001
실행: 인자 없이 = 전부, main = 표·지도, sens = 이웃 수 민감도 (둘을 동시에 돌릴 수 있음)
출력: NAS output/gi_significance_2026-12-27/ (기존 결과는 건드리지 않음)
"""
import os
import sys

import numpy as np
import pandas as pd
import libpysal
import esda
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from scipy.stats import norm, false_discovery_control

import paper_figures_v5 as P
import rerun_gistar95 as G
import map_style as MS
from new_supply_location_analysis import GU2REGION

OUT = f"{P.NAS}/output/gi_significance_2026-12-27"
os.makedirs(OUT, exist_ok=True)
YEARS = [2021, 2022, 2023, 2024]
METHODS = {"p05": "p < 0.05 (현재)", "fdr05": "FDR 5%", "fdr01": "FDR 1%", "p001": "p < 0.001"}
gdf, N = P.gdf, P.N
gu = gdf["TOT_REG_CD"].str[:5].map(G.R.GU_MAP).values
region = pd.Series(gu).map(GU2REGION).values
downtown = np.isin(gu, P.DOWNTOWN)


def zscores(k):
    w = libpysal.weights.KNN.from_array(P.pts, k=k)
    return {y: esda.getisord.G_Local(P.score(y).reindex(P.codes).fillna(0).values, w, transform="B",
                                     star=True, permutations=0).Zs for y in YEARS}


def classify(z, m):
    p = 2 * norm.sf(np.abs(z))
    q = false_discovery_control(p, method="bh")
    sig = {"p05": p < 0.05, "fdr05": q < 0.05, "fdr01": q < 0.01, "p001": p < 0.001}[m]
    return np.where(sig & (z > 0), "Hot Spot", np.where(sig & (z < 0), "Cold Spot", "Not Sig")), np.abs(z[sig]).min()


def counts(cls, mask):
    c = cls[mask]
    return int((c == "Hot Spot").sum()), int((c == "Cold Spot").sum())


def save(df, name):
    df.to_csv(f"{OUT}/{name}.csv", index=False, encoding="utf-8-sig")


def main():
    Z = zscores(20)
    C, rows, grp = {}, [], []
    for m in METHODS:
        for y in YEARS:
            c, zmin = classify(Z[y], m)
            C[m, y] = c
            h, cd = counts(c, np.ones(N, bool))
            dh, dc = counts(c, downtown)
            rows.append({"method": m, "year": y, "z_cut": round(zmin, 3), "p_cut": round(2 * norm.sf(zmin), 5),
                         "hot": h, "cold": cd, "notsig": N - h - cd, "hot_pct": round(h / N * 100, 1),
                         "cold_pct": round(cd / N * 100, 1), "notsig_pct": round((N - h - cd) / N * 100, 1),
                         "downtown_hot": dh, "downtown_cold": dc})
            for kind, arr in (("권역", region), ("구", gu)):
                for g in sorted(set(arr)):
                    h, cd = counts(c, arr == g)
                    grp.append({"method": m, "year": y, "kind": kind, "group": g, "n": int((arr == g).sum()),
                                "hot": h, "cold": cd})
    # 현재 기준이 기존 최종 파일과 같은지 확인
    for y in YEARS:
        assert (C["p05", y] == P.gi_year(y)).all(), f"{y} 기존 최종 분류와 다름"
    P.pr("검산: p05 분류가 기존 최종 파일과 4개년 모두 일치")
    summ = pd.DataFrame(rows); save(summ, "연도별_개수"); P.pr(summ.to_string(index=False))
    grp = pd.DataFrame(grp); save(grp, "권역_구별_개수")

    tr = []
    for m in METHODS:
        a, b = C[m, 2021], C[m, 2024]
        H, K = "Hot Spot", "Cold Spot"
        tr.append({"method": m, "hot_keep": ((a == H) & (b == H)).sum(), "hot_loss": ((a == H) & (b != H)).sum(),
                   "hot_new": ((a != H) & (b == H)).sum(), "cold_keep": ((a == K) & (b == K)).sum(),
                   "cold_loss": ((a == K) & (b != K)).sum(), "cold_new": ((a != K) & (b == K)).sum(),
                   "hot_to_cold": ((a == H) & (b == K)).sum(), "cold_to_hot": ((a == K) & (b == H)).sum()})
    tr = pd.DataFrame(tr); save(tr, "전이_2021_2024"); P.pr("\n", tr.to_string(index=False))
    for kind in ("권역", "구"):
        d = grp[(grp.kind == kind) & grp.year.isin([2021, 2024])]
        for v in ("hot", "cold"):
            P.pr(f"\n{kind} {v}\n", d.pivot(index="group", columns=["method", "year"], values=v).to_string())

    save(pd.concat([pd.DataFrame({"year": y, "oa_code": P.codes, "gu": gu, "z": Z[y].round(5),
                                  **{m: C[m, y] for m in METHODS}}) for y in YEARS]), "집계구별_분류")
    figures(C, summ)


def sensitivity():
    Z = zscores(20)
    C = {(m, y): classify(Z[y], m)[0] for m in METHODS for y in YEARS}
    sens = []
    for k in (10, 15, 20, 25, 30):
        zk = Z if k == 20 else zscores(k)
        for m in METHODS:
            for y in YEARS:
                c, _ = classify(zk[y], m)
                sens.append({"k": k, "method": m, "year": y, "notsig_pct": round((c == "Not Sig").mean() * 100, 1),
                             "agree_k20_pct": round((c == C[m, y]).mean() * 100, 1), "downtown_hot": counts(c, downtown)[0]})
    sens = pd.DataFrame(sens); save(sens, "이웃수_민감도")
    P.pr("\n유의하지 않음 %\n", sens.pivot(index="k", columns=["method", "year"], values="notsig_pct").to_string())
    P.pr("\nk=20과 일치 %\n", sens.pivot(index="k", columns=["method", "year"], values="agree_k20_pct").to_string())


def figures(C, summ):
    poly = MS.clean_gu(P.gu_poly)
    pct = summ.set_index(["method", "year"])
    fig, axes = plt.subplots(4, 4, figsize=(17, 16.6))
    for i, m in enumerate(METHODS):
        for j, y in enumerate(YEARS):
            ax = axes[i, j]
            P.fill(ax, C[m, y], P.CLS_COLOR)
            MS.frame(ax, poly, scale=0.74)
            r = pct.loc[(m, y)]
            ax.text(0.5, -0.01, f"Hot {r.hot_pct:.1f}%   Cold {r.cold_pct:.1f}%", transform=ax.transAxes,
                    ha="center", va="top", fontsize=14, color="black")
            if i == 0:
                ax.set_title(f"{y}년", fontsize=20, fontweight="bold", color="black", pad=6)
        axes[i, 0].text(-0.05, 0.5, METHODS[m], transform=axes[i, 0].transAxes, rotation=90, ha="center",
                        va="center", fontsize=18, fontweight="bold", color="black")
    fig.legend(handles=[mpatches.Patch(facecolor=P.CLS_COLOR[k], edgecolor="#999", label=l) for k, l in
                        (("Hot Spot", "Hot Spot"), ("Cold Spot", "Cold Spot"), ("Not Sig", "유의하지 않음"))],
               loc="lower center", ncol=3, frameon=False, fontsize=16)
    fig.subplots_adjust(left=0.035, right=0.995, top=0.955, bottom=0.055, wspace=0.02, hspace=0.09)
    fig.savefig(f"{OUT}/지도_기준별_연도별.png", dpi=200, facecolor="white"); plt.close(fig)

    fig, axes = plt.subplots(2, 2, figsize=(13, 12))
    for ax, m in zip(axes.flat, METHODS):
        t = np.array([P.transition(a, b) for a, b in zip(C[m, 2021], C[m, 2024])])
        P.fill(ax, t, P.TRANS_COLOR)
        MS.frame(ax, poly, scale=0.74)
        ax.set_title(METHODS[m], fontsize=20, fontweight="bold", color="black", pad=4)
        ax.text(0.5, -0.01, "   ".join(f"{k.replace('Hot ', '').replace(' Hot', '')} {(t == k).sum():,}"
                                       for k in ("Hot 유지", "Hot 이탈", "신규 Hot")),
                transform=ax.transAxes, ha="center", va="top", fontsize=15, color="black")
    fig.legend(handles=[mpatches.Patch(facecolor=P.TRANS_COLOR[k], edgecolor="#999", label=k)
                        for k in ("Hot 유지", "Hot 이탈", "신규 Hot", "그 외")],
               loc="lower center", ncol=4, frameon=False, fontsize=16)
    fig.subplots_adjust(left=0.005, right=0.995, top=0.955, bottom=0.085, wspace=0.02, hspace=0.14)
    fig.savefig(f"{OUT}/지도_Hot전이_2021_2024.png", dpi=200, facecolor="white"); plt.close(fig)
    P.pr("저장:", OUT)


if __name__ == "__main__":
    steps = sys.argv[1:] or ["main", "sens"]
    if "main" in steps: main()
    if "sens" in steps: sensitivity()
