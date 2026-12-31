"""2026-12-29 검토: 2021->2022 집계구 생활인구 급변이 결론에 미치는 영향. 도로망은 2024년 고정.
own: 해마다 그 해 인구 / within: 행정동 합계는 그 해 값, 동 안의 집계구 배분만 2024년 비율 / fix24: 인구도 2024년 고정(공급만 변화)
출력: NAS output/five_year_2026-12-29/인구배분_확인.csv"""
import numpy as np, pandas as pd, libpysal, esda
from scipy.stats import norm, false_discovery_control
import five_year_2021_2025 as F
from inequality_gini_palma import weighted_gini, weighted_share
from recompute_exclude_nonpublic import CAND_FP
from rerun_gistar95 import boundary
from new_supply_location_analysis import GU2REGION

d = F.demand_all(); W = {y: d[d.year == y].set_index("집계구코드")["낮_avg"].astype(float) for y in F.YEARS}
c = W[2024].index; dong = pd.Series(c.str[:7], index=c); gus = pd.Series(c.str[:5].map(F.R.GU_MAP), index=c)
W = {y: w.reindex(c) for y, w in W.items()}; T = {y: w.groupby(dong).transform("sum") for y, w in W.items()}


def load():
    apt = pd.read_csv(F.APT_FP, dtype={"station_id": str}); apt = set(apt[apt.is_apt_v3].station_id)
    k = pd.read_csv(CAND_FP, dtype={"station_id": str}); ex = set(k[k.final_label == "제외"].station_id)
    f = pd.read_csv(F.FLAGS25, dtype={"station_id": str}); E = {}
    for y in F.YEARS:
        q = f[f.is_effective] if y == 2025 else F.R.load_stations(y)
        if y < 2025: q = q[~q.station_id.isin(apt | ex) & q.is_open & (q.UseLimitation != "Y")]
        E[y] = dict(zip(q.station_id, q.fast_count))
    return E, F.read_od(f"{F.OUT}/od_stations2025_net2024.csv")


if __name__ == "__main__":
    for a, b in zip(F.YEARS[:-1], F.YEARS[1:]):
        half = W[b] / W[a] < .5; q = T[b] / T[a]
        print(a, b, "절반 이하", int(half.sum()), "구", gus[half].value_counts().head(5).to_dict(), "| 행정동 합계 ±20%% 밖 %d개" % ((q.groupby(dong).first() - 1).abs() > .2).sum(),
              "| 줄어든 집계구의 %d년 인구 중앙값 %.0f -> %.0f" % (a, W[a][half].median(), W[b][half].median()), "종로·중구 인구 %.0f -> %.0f" % (W[a][gus.isin(["종로구", "중구"])].sum(), W[b][gus.isin(["종로구", "중구"])].sum()))
    E, od = load()
    g = boundary(); code = g.TOT_REG_CD.values; gu = g.TOT_REG_CD.str[:5].map(F.R.GU_MAP); reg = gu.map(GU2REGION).values; dt = gu.isin(["종로구", "중구"]).values
    w20 = libpysal.weights.KNN.from_array(np.array([[p.x, p.y] for p in g.geometry.centroid]), k=20)
    D = {("own", y): W[y] for y in F.YEARS} | {("within", y): T[y] * W[2024] / T[2024] for y in F.YEARS} | {("fix24", y): W[2024] for y in F.YEARS}

    def one(k):
        v, y = k; s = F.R.g2sfca(E[y], D[k].to_dict(), od[od.station_id.isin(E[y])]).reindex(code).fillna(0); q = D[k].reindex(code).values
        z = esda.getisord.G_Local(s.values, w20, transform="B", star=True, permutations=0).Zs; p = 2 * norm.sf(abs(z)); r = {"demand": v, "year": y, "gini": weighted_gini(s.values, q), "palma": weighted_share(s.values, q, .9, 1) / weighted_share(s.values, q, 0, .4)}
        for m, sig in (("p05", p < .05), ("fdr01", false_discovery_control(p) < .01)):
            h = sig & (z > 0); r.update({f"{m}_전체": h.sum(), f"{m}_종로중구": h[dt].sum(), f"{m}_서남권": h[reg == "서남권"].sum()})
        return r
    R = pd.DataFrame([one(k) for k in D])
    R.to_csv(f"{F.OUT}/인구배분_확인.csv", index=False, encoding="utf-8-sig"); print(R.round(4).to_string(index=False))
