"""2026-12-29: 2023년 반등이 어느 도로의 속도에서 오는지 확인. 2023년 그래프에서 일부 링크의 속도만 2024년 값으로 바꿔 지니 비교.
new  = 2022년에는 한 번도 관측되지 않았고 2023년에 관측된 링크, cont = 2022·2023년 모두 관측된 링크"""
import os
from multiprocessing import Pool
import networkx as nx, numpy as np, pandas as pd
from pyproj import Transformer
import five_year_2021_2025 as F
import speed_gap_fill_check as S
from inequality_gini_palma import weighted_gini, weighted_share
from recompute_exclude_nonpublic import CAND_FP


def load(y):
    import glob
    G = nx.read_graphml(f"{F.GRAPH}/{y}/seoul_{y}_week_낮_normal_연평균.graphml")
    e = pd.DataFrame([(u, v, str(d["link_id"]), str(d["road_rank"]), float(d["length"]), float(d["speed"]))
                      for u, v, d in G.edges(data=True)], columns=["u", "v", "id", "rk", "L", "spd"])
    ps = []
    for m in range(1, 13):
        fp = (glob.glob(f"{S.S}/graph_years/speed_raw/{y}/{y % 100}{m:02d}_seoul_week_*") + glob.glob(f"{S.S}/viewt_outputs/viewt_percentile_speed_nationwide/{y % 100}{m:02d}_seoul_week_*"))[0]
        d = pd.read_csv(fp, encoding="utf-8-sig"); d.columns = [c.strip() for c in d.columns]
        d = d.rename(columns={"level6 LINK ID": "id", "주요시간대": "h", "30% 주행속도 (km/h)": "v", "v_link_id": "id", "peak_time": "h", "spped_30th": "v"})
        d = d[d.h.astype(int).isin([11, 12]) & (d.v > 0)]
        ps.append(d.assign(id=d.id.astype(str), m=m)[["id", "m", "v"]])
    o = pd.concat(ps)
    return y, e, o.groupby("id").v.mean(), o.groupby("m").v.agg(["size", "mean"]), {n: (float(d["x"]), float(d["y"])) for n, d in G.nodes(data=True)}


if __name__ == "__main__":
    with Pool(5) as p:
        R = {r[0]: r for r in p.map(load, F.YEARS, chunksize=1)}
    O = {y: R[y][2] for y in F.YEARS}
    print("월별 관측 수(천)·평균속도\n", pd.concat({y: R[y][3].assign(size=lambda d: (d["size"] / 1000).round(1)).round(1) for y in F.YEARS}, axis=1).to_string())
    e = R[2023][1]; kmh = lambda L, v: L.sum() / (L / v).sum()
    i22, i23 = e.id.isin(O[2022].index), e.id.isin(O[2023].index)
    grp = pd.Series(np.select([i22 & i23, ~i22 & i23], ["cont", "new"], "other"), index=e.index)
    both = e.id.isin(O[2022].index) & i23 & e.id.isin(O[2021].index) & e.id.isin(O[2024].index) & e.id.isin(O[2025].index)
    print("집단", grp.value_counts().to_dict(), "길이(km)", (e.L.groupby(grp).sum() / 1000).round().to_dict(), "도로등급", pd.crosstab(grp, e.rk).to_dict("index"))
    print("5개년 모두 관측된 링크", both.sum(), {y: round(kmh(e.L[both], e.id[both].map(O[y])), 2) for y in F.YEARS}, "(길이/시간, km/h)")
    k = (grp == "new") & e.id.isin(O[2024].index) & e.id.isin(O[2025].index)
    print("2023 신규 관측 링크", k.sum(), {y: round(kmh(e.L[k], e.id[k].map(O[y])), 2) for y in (2023, 2024, 2025)}, "5km/h 미만 비율", {y: round((e.id[k].map(O[y]) < 5).mean(), 3) for y in (2023, 2024, 2025)})
    s24 = e.id.map(R[2024][1].drop_duplicates("id").set_index("id").spd)
    print("2024 값 없는 링크", int(s24.isna().sum())); s24 = s24.fillna(e.spd)
    V = {"그대로": e.spd, "new만 2024값": e.spd.where(grp != "new", s24), "cont만 2024값": e.spd.where(grp != "cont", s24), "전부 2024값": s24}
    d1 = F.demand_all(); tf = Transformer.from_crs("EPSG:4326", "EPSG:5179", always_xy=True)
    pt = lambda i, a, b: pd.DataFrame(np.column_stack(tf.transform(a.values, b.values)), index=i)
    d = d1[d1.year == 2023]; oa = pt(d["집계구코드"].values, d.lon, d.lat); W = d.set_index("집계구코드")["낮_avg"].astype(float)
    q = F.R.load_stations(2023); st = pt(q.station_id.values, q.lng, q.lat)
    apt = pd.read_csv(F.APT_FP, dtype={"station_id": str}); c = pd.read_csv(CAND_FP, dtype={"station_id": str})
    q = q[~q.station_id.isin(set(apt[apt.is_apt_v3].station_id) | set(c[c.final_label == "제외"].station_id)) & q.is_open & (q.UseLimitation != "Y")]
    eff = dict(zip(q.station_id, q.fast_count))
    with Pool(4) as p:
        r = p.map(S.run, [(2023, k, e, v, R[2023][4], eff, W.to_dict(), st, oa) for k, v in V.items()], chunksize=1)
    out = pd.DataFrame([{"판": k, "gini": weighted_gini(s.reindex(W.index).fillna(0).values, W.values),
                         "palma": weighted_share(s.reindex(W.index).fillna(0).values, W.values, .9, 1) / weighted_share(s.reindex(W.index).fillna(0).values, W.values, 0, .4)} for _, k, s in r])
    out.to_csv(f"{S.OUT}/2023_속도출처_확인.csv", index=False, encoding="utf-8-sig"); print(out.round(4).to_string(index=False))
