"""2026-12-29: 2023년 불평등 반등의 원인 확인 — View-T 속도 결측을 채우는 방식만 바꿔 5개년 재계산(week_낮_normal).

default : 기존 방식(도로등급별 기본값, 대부분 50km/h) -> 기존 최종 그래프의 속도와 같은지 검산
rank    : 같은 달·시간대·도로등급의 관측 평균 속도(30% 속도, 링크 단순평균)
own     : 그 링크의 같은 해 관측 평균을 먼저 쓰고, 한 번도 관측되지 않은 링크만 rank
*_ex23  : 2023년 이상 월(9·11·12월)을 뺀 판(2023년만)
도로망 구조(노드·링크)는 해마다 그 해 최종 그래프를 그대로 사용. 출력: NAS output/five_year_2026-12-29/speed_gap/
"""
import glob
import os
from multiprocessing import Pool

import networkx as nx
import numpy as np
import pandas as pd
from pyproj import Transformer
from scipy.spatial import cKDTree

import five_year_2021_2025 as F
from inequality_gini_palma import weighted_gini, weighted_share
from recompute_exclude_nonpublic import CAND_FP

OUT = f"{F.OUT}/speed_gap"
S = os.path.expanduser("~/ev-charger-accessibility/support")
DEF = {"101": 100, "102": 80, "108": 40}
os.makedirs(OUT, exist_ok=True)


def prep(y):
    G = nx.read_graphml(f"{F.GRAPH}/{y}/seoul_{y}_week_낮_normal_연평균.graphml")
    e = pd.DataFrame([(u, v, str(d["link_id"]), str(d["road_rank"]), float(d["length"]), float(d["speed"]))
                      for u, v, d in G.edges(data=True)], columns=["u", "v", "id", "rk", "L", "spd"])
    parts = []
    for m in range(1, 13):
        fp = (glob.glob(f"{S}/graph_years/speed_raw/{y}/{y % 100}{m:02d}_seoul_week_*")
              + glob.glob(f"{S}/viewt_outputs/viewt_percentile_speed_nationwide/{y % 100}{m:02d}_seoul_week_*"))[0]
        d = pd.read_csv(fp, encoding="utf-8-sig"); d.columns = [c.strip() for c in d.columns]
        d = d.rename(columns={"level6 LINK ID": "v_link_id", "주요시간대": "peak_time", "30% 주행속도 (km/h)": "spped_30th"})
        d = d[d.peak_time.astype(int).isin([11, 12])]
        parts.append(d.assign(id=d.v_link_id.astype(str), k=m * 100 + d.peak_time.astype(int)).groupby(["id", "k"]).spped_30th.mean())
    s = pd.concat(parts).unstack()
    M = s.where(s > 0).reindex(e.id); M.index = e.index
    dv = e.rk.map(DEF).fillna(50)
    rank = M.groupby(e.rk).transform("mean").apply(lambda c: c.fillna(c.mean()))
    fills = {"default": M.apply(lambda c: c.fillna(dv)), "rank": M.fillna(rank),
             "own": M.apply(lambda c: c.fillna(M.mean(axis=1))).fillna(rank)}
    v = {k: f.mean(axis=1) for k, f in fills.items()}
    if y == 2023:
        keep = [c for c in M.columns if c // 100 not in (9, 11, 12)]
        v.update({f"{k}_ex23": f[keep].mean(axis=1) for k, f in fills.items()})
    info = {"year": y, "max_diff_vs_final": (v["default"] - e.spd).abs().max(), "gap_pct": M.isna().mean().mean() * 100,
            "obs_mean_rank104": M[e.rk == "104"].stack().mean(),
            **{f"net_kmh_{k}": e.L.sum() / (e.L / x).sum() for k, x in v.items()}}
    xy = {n: (float(d["x"]), float(d["y"])) for n, d in G.nodes(data=True)}
    return y, e[["u", "v", "L"]], v, info, xy


def run(job):
    """한 도로망 판의 이동시간 -> 점수."""
    y, ver, e, spd, xy, eff, dem, st, oa = job
    G = nx.DiGraph(); G.add_nodes_from(xy)
    a, b = (e.v, e.u) if os.environ.get("EV_DIR") == "in" else (e.u, e.v)   # in: 집계구 -> 충전소 시간(역방향 그래프에서 충전소 출발)
    G.add_weighted_edges_from(zip(a, b, e.L / (spd * 1000 / 3600)), weight="t")
    ids = list(xy); tree = cKDTree(list(xy.values()))
    on = {}
    for c, i in zip(oa.index, tree.query(oa.values)[1]):
        on.setdefault(ids[i], []).append(c)
    rows = []
    for sid, i in zip(st.index, tree.query(st.values)[1]):
        if sid in eff:
            for n, t in nx.single_source_dijkstra_path_length(G, ids[i], cutoff=F.CUTOFF_SEC, weight="t").items():
                rows += [(sid, c, round(t, 1)) for c in on.get(n, ())]
    s = F.R.g2sfca(eff, dem, pd.DataFrame(rows, columns=["station_id", "oa_code", "travel_time_sec"]))
    return y, ver, s


def main():
    import libpysal, esda
    from scipy.stats import norm, false_discovery_control
    from rerun_gistar95 import boundary
    from new_supply_location_analysis import GU2REGION
    with Pool(5) as p:
        P = p.map(prep, F.YEARS, chunksize=1)
    info = pd.DataFrame([x[3] for x in P]); print(info.round(3).T.to_string(), flush=True)
    assert info.max_diff_vs_final.max() < 1e-6, "기존 그래프 속도 재현 실패"

    d1 = F.demand_all(); tf = Transformer.from_crs("EPSG:4326", "EPSG:5179", always_xy=True)
    pt = lambda i, lon, lat: pd.DataFrame(np.column_stack(tf.transform(lon.values, lat.values)), index=i)
    a = d1[d1.year == 2025]; oa = pt(a["집계구코드"].values, a.lon, a.lat)
    s25 = F.R.load_stations(2025); st = pt(s25.station_id.values, s25.lng, s25.lat)
    apt = pd.read_csv(F.APT_FP, dtype={"station_id": str}); apt = set(apt[apt.is_apt_v3].station_id)
    c = pd.read_csv(CAND_FP, dtype={"station_id": str}); ex = set(c[c.final_label == "제외"].station_id)
    f = pd.read_csv(F.FLAGS25, dtype={"station_id": str})
    jobs, W = [], {}
    for y, e, v, _, xy in P:
        q = f[f.is_effective] if y == 2025 else F.R.load_stations(y)
        if y < 2025:
            q = q[~q.station_id.isin(apt | ex) & q.is_open & (q.UseLimitation != "Y")]
        eff = dict(zip(q.station_id, q.fast_count))
        W[y] = d1[d1.year == y].set_index("집계구코드")["낮_avg"].astype(float)
        jobs += [(y, k, e, x, xy, eff, W[y].to_dict(), st, oa) for k, x in v.items()]
    jobs.sort(key=lambda j: -len(j[5]))
    with Pool(10) as p:
        res = p.map(run, jobs, chunksize=1)

    gdf = boundary(); codes = gdf["TOT_REG_CD"].values
    gu = gdf["TOT_REG_CD"].str[:5].map(F.R.GU_MAP); reg = gu.map(GU2REGION).values; dt = gu.isin(["종로구", "중구"]).values
    w = libpysal.weights.KNN.from_array(np.array([[g.x, g.y] for g in gdf.geometry.centroid]), k=20)
    out, sc = [], []
    for y, ver, s in res:
        s = s.reindex(codes).fillna(0); d = W[y].reindex(codes).fillna(0).values
        z = esda.getisord.G_Local(s.values, w, transform="B", star=True, permutations=0).Zs
        p_ = 2 * norm.sf(np.abs(z)); r = {"version": ver, "year": y, "gini": weighted_gini(s.values, d),
            "palma": weighted_share(s.values, d, .9, 1) / weighted_share(s.values, d, 0, .4)}
        for m, sig in (("p05", p_ < .05), ("fdr01", false_discovery_control(p_) < .01)):
            h = sig & (z > 0)
            r.update({f"{m}_hot": h.sum(), f"{m}_도심": h[dt].sum(), f"{m}_서남": h[reg == "서남권"].sum(), f"{m}_서북": h[reg == "서북권"].sum()})
        out.append(r); sc.append(pd.DataFrame({"version": ver, "year": y, "oa_code": codes, "score": s.values}))
    out = pd.DataFrame(out).sort_values(["version", "year"])
    info.to_csv(f"{OUT}/속도_결측_요약.csv", index=False, encoding="utf-8-sig")
    out.to_csv(f"{OUT}/결측채움_비교.csv", index=False, encoding="utf-8-sig")
    pd.concat(sc).to_csv(f"{OUT}/집계구별_점수.csv", index=False, encoding="utf-8-sig")
    print(out.round(4).to_string(index=False))


if __name__ == "__main__":
    main()
