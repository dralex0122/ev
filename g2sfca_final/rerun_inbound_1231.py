"""2026-12-31: 이동 방향을 집계구 -> 충전소로 바로잡아 5개년 분석 전체를 다시 계산(기존은 충전소 -> 집계구).
공급·인구·도로망·속도는 corrected_final과 같음. 역방향 그래프에서 충전소를 출발점으로 두면 집계구 -> 충전소 시간이 됨.
실행: python rerun_inbound_1231.py od | score | cross | why_flat_2025 | demand_shift_check | speed_gap_fill_check | speed_2023_source_check
      (이웃 수·시퀀스·그림은 EV_FINAL=inbound_final 로 각 스크립트를 직접 실행)
출력: NAS output/five_year_2026-12-29/inbound_final/ (기존 결과는 읽기만 함)"""
import os, runpy, sys
from multiprocessing import Pool
what = sys.argv[1]; os.environ["EV_DIR"] = "in"
import numpy as np, pandas as pd
import rerun_corrected_1230 as C
F = C.F; S = {"station_id": str, "oa_code": str}
CORR, FIN = C.FIN, f"{C.BASE}/inbound_final"; os.makedirs(f"{FIN}/od", exist_ok=True)
F.R.load_stations = lambda y: (lambda d: C.fix(d[~d.station_id.isin(C.DROP)]))(C._load(y))
F.FLAGS25 = f"{C.CACHE}/flags25.csv"; E = C.effs()


def OD(net): return pd.read_csv(f"{FIN}/od/od_{net}_집계구에서충전소.csv", dtype=S)


def od(net):
    import networkx as nx
    from pyproj import Transformer
    from scipy.spatial import cKDTree
    from scipy.sparse import csr_matrix
    from scipy.sparse.csgraph import dijkstra
    G = nx.read_graphml(f"{F.GRAPH}/{net}/seoul_{net}_week_낮_normal_연평균.graphml", force_multigraph=False)
    ed = [(u, v, float(d["travel_time"])) for u, v, d in G.edges(data=True)]
    R = nx.DiGraph(); R.add_nodes_from(G); R.add_weighted_edges_from([(v, u, t) for u, v, t in ed], weight="t")
    ids = list(G); pos = {n: i for i, n in enumerate(ids)}; tree = cKDTree([(float(G.nodes[n]["x"]), float(G.nodes[n]["y"])) for n in ids])
    tf = Transformer.from_crs("EPSG:4326", "EPSG:5179", always_xy=True); near = lambda a, b: tree.query(np.column_stack(tf.transform(a.values, b.values)))[1]
    d = F.demand_all(); d = d[d.year == 2025]; io = near(d.lon, d.lat); at = {}
    for c, i in zip(d["집계구코드"], io): at.setdefault(ids[i], []).append(c)
    st = F.R.load_stations(2025); st = st[st.station_id.isin(set().union(*E.values()))]; js = near(st.lng, st.lat)
    rows = [(s, c, round(t, 1)) for s, i in zip(st.station_id, js) for n, t in nx.single_source_dijkstra_path_length(R, ids[i], cutoff=F.CUTOFF_SEC, weight="t").items() if n in at for c in at[n]]
    t = pd.DataFrame(rows, columns=["station_id", "oa_code", "travel_time_sec"]).sort_values(["station_id", "oa_code"])
    # 검산: 원래 그래프에서 집계구를 출발점으로 직접 계산(scipy)
    M = csr_matrix(([x[2] for x in ed], ([pos[x[0]] for x in ed], [pos[x[1]] for x in ed])), shape=(len(ids),) * 2)
    k = np.random.default_rng(0).choice(len(d), 200, replace=False); T = dijkstra(M, indices=io[k], limit=F.CUTOFF_SEC)[:, js]
    a = pd.DataFrame(T, index=d["집계구코드"].values[k], columns=st.station_id.values).stack(); a = a[np.isfinite(a)]
    b = t[t.oa_code.isin(set(d["집계구코드"].values[k]))].set_index(["oa_code", "station_id"]).travel_time_sec
    j = pd.concat([a, b], axis=1); msg = f"{net}: 충전소 {t.station_id.nunique()} 쌍 {len(t):,} 중앙값 {t.travel_time_sec.median()}초 | [검산] 200개 집계구 {len(j):,}쌍 짝 안 맞음 {j.isna().any(axis=1).sum()} 최대 차이 {(j.iloc[:, 0] - j.iloc[:, 1]).abs().max():.3f}초"
    t.to_csv(f"{FIN}/od/od_{net}_집계구에서충전소.csv", index=False, encoding="utf-8-sig"); return msg


def score():
    import esda, libpysal
    from scipy.stats import norm, false_discovery_control
    from inequality_gini_palma import weighted_gini, weighted_share
    from rerun_gistar95 import boundary
    from new_supply_location_analysis import GU2REGION
    with Pool(5) as p: T = dict(zip(F.YEARS, p.map(OD, F.YEARS)))
    g = boundary(); code = g.TOT_REG_CD.values; gu = g.TOT_REG_CD.str[:5].map(F.R.GU_MAP).values; reg = pd.Series(gu).map(GU2REGION).values
    w = libpysal.weights.KNN.from_array(np.array([[c.x, c.y] for c in g.geometry.centroid]), k=20); d = F.demand_all()
    old = pd.read_csv(f"{CORR}/집계구별_점수_분류.csv", dtype=S).set_index(["version", "year"]); oi = pd.read_csv(f"{CORR}/불평등_수정전후.csv").set_index(["version", "year"])
    sig = {"p05": lambda p: p < .05, "fdr01": lambda p: false_discovery_control(p) < .01, "p001": lambda p: p < .001}; iq, gi, L = [], [], []
    for v in ("base", "fixed24"):
        for y in F.YEARS:
            e = E[y]; t = T[y if v == "base" else 2024]; t = t[t.station_id.isin(e)]; q = d[d.year == y].set_index("집계구코드")["낮_avg"].astype(float)
            s = F.R.g2sfca(e, q.to_dict(), t).reindex(code).fillna(0).values; q = q.reindex(code).fillna(0).values; o = old.loc[(v, y)].set_index("oa_code").reindex(code)
            z = esda.getisord.G_Local(s, w, transform="B", star=True, permutations=0).Zs; p_ = 2 * norm.sf(np.abs(z)); D = {"version": v, "year": y, "oa_code": code, "gu": gu, "region": reg, "score": s, "z": z}
            r = {"version": v, "year": y, "stations": len(e), "chargers": sum(e.values()), "no_od": len(set(e) - set(t.station_id)), "sum_AxD": (s * q).sum(), "zero": (s == 0).sum(), "gini_old": oi.loc[(v, y), "gini_new"], "gini_new": weighted_gini(s, q),
                 "palma_old": oi.loc[(v, y), "palma_new"], "palma_new": weighted_share(s, q, .9, 1) / weighted_share(s, q, 0, .4), "spearman": pd.Series(s).corr(pd.Series(o.score.values), method="spearman")}
            for m, fn in sig.items():
                ok = fn(p_); c = np.where(ok & (z > 0), "Hot Spot", np.where(ok & (z < 0), "Cold Spot", "Not Sig")); D[m] = c; r[f"{m}_same%"] = (c == o[m].values).mean() * 100
                for G_, mk in [("전체", np.ones(len(c), bool)), ("종로·중구", np.isin(gu, ["종로구", "중구"]))] + [(k, reg == k) for k in sorted(set(reg))] + [(k, gu == k) for k in sorted(set(gu))]:
                    n = lambda a, h: int((a[mk] == h).sum()); gi.append({"version": v, "method": m, "group": G_, "year": y, "hot_old": n(o[m].values, "Hot Spot"), "hot_new": n(c, "Hot Spot"), "cold_old": n(o[m].values, "Cold Spot"), "cold_new": n(c, "Cold Spot")})
            iq.append(r); L.append(pd.DataFrame(D))
    iq, gi, L = pd.DataFrame(iq), pd.DataFrame(gi), pd.concat(L)
    for n, x in (("불평등_수정전후", iq), ("gi_개수_수정전후", gi), ("집계구별_점수_분류", L)): x.to_csv(f"{FIN}/{n}.csv", index=False, encoding="utf-8-sig")
    pd.set_option("display.width", 250, "display.max_columns", 30); print(iq.round(4).to_string(index=False))
    x = gi[gi.group.isin(["전체", "종로·중구", "종로구", "중구"] + list(set(reg)))]; print(x.pivot_table(index=["version", "group", "method"], columns="year", values=["hot_new", "cold_new"]).astype(int).to_string())
    k = pd.read_pickle(f"{C.CACHE}/dir_scores.pkl"); k = k[k.dir == "들어옴"]; m = L.merge(k, left_on=["version", "year", "oa_code"], right_on=["ver", "year", "oa"]); print("[검산] 먼저 한 별도 계산과 점수 최대 상대차", ((m.score_x - m.score_y).abs() / m.score_x.mean()).max(), len(m))


def cross():
    from inequality_gini_palma import weighted_gini
    d = F.demand_all(); rows = []
    for net in F.YEARS:
        t = OD(net)
        for y in F.YEARS:
            w = d[d.year == y].set_index("집계구코드")["낮_avg"].astype(float); s = F.R.g2sfca(E[y], w.to_dict(), t[t.station_id.isin(E[y])]).reindex(w.index).fillna(0)
            rows.append({"net": net, "year": y, "gini": weighted_gini(s.values, w.values)})
    r = pd.DataFrame(rows).pivot(index="net", columns="year", values="gini"); r.to_csv(f"{FIN}/불평등_도로망고정_교차표.csv", encoding="utf-8-sig"); print(r.round(4).to_string())


if __name__ == "__main__":
    print("[검산] 공급", {y: (len(e), int(sum(e.values()))) for y, e in E.items()}, flush=True)
    if what == "od":
        with Pool(5) as p: print("\n".join(p.map(od, F.YEARS, chunksize=1)))
    elif what in ("score", "cross"): {"score": score, "cross": cross}[what]()
    else:
        F.OUT = FIN; F.read_od = lambda fp: OD(2024) if fp.endswith("od_stations2025_net2024.csv") else C._od(fp)
        runpy.run_path(f"{os.path.dirname(os.path.abspath(__file__))}/{what}.py", run_name="__main__")
