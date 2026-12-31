"""2026-12-29: 주소와 등록 좌표가 다른 충전소 20곳(37대)의 좌표를 고쳐 5개년 접근성·Gi*·불평등을 다시 계산.
수정 목록: NAS output/chargers_2025/충전소_좌표수정_20261229.csv (주소->좌표 변환과 시설명으로 확인한 곳만)
원본 충전기 파일과 기존 결과는 바꾸지 않음.
실행: python fix_station_coords_1229.py        -> 좌표만 수정, 출력 NAS output/five_year_2026-12-29/coord_fix/
      python fix_station_coords_1229.py excl   -> 좌표 수정 + 테스트용·외부인 사용 불가 6곳 제외, 출력 .../corrected_final/
제외 목록: NAS output/chargers_2025/충전소_추가제외_20261229.csv"""
import os
import sys
from multiprocessing import Pool
import five_year_2021_2025 as F      # PROJ 경로 설정 포함
import esda, libpysal, networkx as nx, numpy as np, pandas as pd
from pyproj import Transformer
from scipy.spatial import cKDTree
from scipy.stats import norm, false_discovery_control
from inequality_gini_palma import weighted_gini, weighted_share
from recompute_exclude_nonpublic import CAND_FP
from rerun_gistar95 import boundary
from new_supply_location_analysis import GU2REGION

FIX = f"{F.NAS}/output/chargers_2025/충전소_좌표수정_20261229.csv"
EXC = f"{F.NAS}/output/chargers_2025/충전소_추가제외_20261229.csv"
EXCL = sys.argv[1:] == ["excl"]
OUT = f"{F.OUT}/{'corrected_final' if EXCL else 'coord_fix'}"


def reach(net):
    """수정 충전소를 옛 좌표(검산용)와 새 좌표에서 각각 계산. five_year od()와 같은 방식."""
    G = nx.read_graphml(f"{F.GRAPH}/{net}/seoul_{net}_week_낮_normal_연평균.graphml")
    for _, _, d in G.edges(data=True): d["travel_time"] = float(d["travel_time"])
    ids = list(G); tree = cKDTree([(float(G.nodes[n]["x"]), float(G.nodes[n]["y"])) for n in ids])
    tf = Transformer.from_crs("EPSG:4326", "EPSG:5179", always_xy=True)
    near = lambda lon, lat: [ids[i] for i in tree.query(np.column_stack(tf.transform(np.asarray(lon), np.asarray(lat))))[1]]
    d1 = pd.read_csv(F.D1_25, dtype={"집계구코드": str}); at = {}
    for oa, n in zip(d1["집계구코드"], near(d1.lon, d1.lat)): at.setdefault(n, []).append(oa)
    fx = pd.read_csv(FIX, dtype={"station_id": str}); r = {}
    for v in ("old", "new"):
        rows = [(s, oa, round(t, 1)) for s, n0 in zip(fx.station_id, near(fx[f"lng_{v}"], fx[f"lat_{v}"]))
                for n, t in nx.single_source_dijkstra_path_length(G, n0, cutoff=F.CUTOFF_SEC, weight="travel_time").items() if n in at for oa in at[n]]
        r[v] = pd.DataFrame(rows, columns=["station_id", "oa_code", "travel_time_sec"])
    return net, r


def load(fp): return fp, F.read_od(fp)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    fx = pd.read_csv(FIX, dtype={"station_id": str}); ids = set(fx.station_id)
    path = {("base", y): f"{F.GAUSSIAN_OD_DIR}/od_{y}_week_낮_normal.csv" if y < 2025 else f"{F.OUT}/od_stations2025_net2025.csv" for y in F.YEARS}
    path |= {("fixed24", y): f"{F.OUT}/od_stations2025_net2024.csv" for y in F.YEARS}
    with Pool(6) as p:
        a, b = p.map_async(reach, F.YEARS, chunksize=1), p.map_async(load, sorted(set(path.values())), chunksize=1)
        near, od = dict(a.get()), dict(b.get())
    for y in F.YEARS:                                   # 옛 좌표로 계산한 값이 저장된 이동시간과 같은지 검산
        t = od[path["base", y]]; t = t[t.station_id.isin(ids)]; n = near[y]["old"]; n = n[n.station_id.isin(set(t.station_id))]
        m = t.merge(n, on=["station_id", "oa_code"], how="outer", suffixes=("", "_n"), indicator=True)
        print(f"[검산] {y} 충전소 {t.station_id.nunique()} 짝 안 맞는 쌍 {(m._merge != 'both').sum()} / {len(m)}, 최대 차이 {(m.travel_time_sec - m.travel_time_sec_n).abs().max():.2f}초", flush=True)

    d = F.demand_all(); apt = pd.read_csv(F.APT_FP, dtype={"station_id": str}); apt = set(apt[apt.is_apt_v3].station_id)
    k = pd.read_csv(CAND_FP, dtype={"station_id": str}); ex = set(k[k.final_label == "제외"].station_id); f25 = pd.read_csv(F.FLAGS25, dtype={"station_id": str})
    g = boundary(); code = g.TOT_REG_CD.values; gu = g.TOT_REG_CD.str[:5].map(F.R.GU_MAP).values; reg = pd.Series(gu).map(GU2REGION).values
    w = libpysal.weights.KNN.from_array(np.array([[c.x, c.y] for c in g.geometry.centroid]), k=20)
    old = pd.read_csv(f"{F.OUT}/집계구별_점수_분류.csv", dtype={"oa_code": str}); oi = pd.read_csv(f"{F.OUT}/불평등_연도별.csv").set_index(["version", "year"])
    sig = {"p05": lambda p: p < .05, "fdr01": lambda p: false_discovery_control(p) < .01, "p001": lambda p: p < .001}
    drop = set(pd.read_csv(EXC, dtype={"station_id": str}).station_id) if EXCL else set()
    iq, gi, L = [], [], []
    for (v, y), fp in path.items():
        e = f25[f25.is_effective] if y == 2025 else F.R.load_stations(y)
        if y < 2025: e = e[~e.station_id.isin(apt | ex) & e.is_open & (e.UseLimitation != "Y")]
        n_drop = int(e.station_id.isin(drop).sum()); e = e[~e.station_id.isin(drop)]
        eff = dict(zip(e.station_id, e.fast_count)); net = y if v == "base" else 2024
        t = pd.concat([od[fp][~od[fp].station_id.isin(ids)], near[net]["new"]]); q = d[d.year == y].set_index("집계구코드")["낮_avg"].astype(float)
        s = F.R.g2sfca(eff, q.to_dict(), t[t.station_id.isin(eff)]).reindex(code).fillna(0).values; q = q.reindex(code).fillna(0).values
        z = esda.getisord.G_Local(s, w, transform="B", star=True, permutations=0).Zs; p_ = 2 * norm.sf(np.abs(z))
        o = old[(old.version == v) & (old.year == y)].set_index("oa_code").reindex(code)
        r = {"version": v, "year": y, "stations": len(eff), "chargers": sum(eff.values()), "dropped": n_drop, "sum_AxD": (s * q).sum(), "fixed_n": len(ids & set(eff)), "fixed_chargers": sum(eff[i] for i in ids & set(eff)), "gini_old": oi.loc[(v, y), "gini_pop"], "gini_new": weighted_gini(s, q),
             "palma_old": oi.loc[(v, y), "palma_pop"], "palma_new": weighted_share(s, q, .9, 1) / weighted_share(s, q, 0, .4), "corr": np.corrcoef(s, o.score)[0, 1], "chg10%": (np.abs(s / o.score.values - 1) > .1).sum()}
        D = {"version": v, "year": y, "oa_code": code, "gu": gu, "region": reg, "score": s, "z": z}
        for m, fn in sig.items():
            ok = fn(p_); c = np.where(ok & (z > 0), "Hot Spot", np.where(ok & (z < 0), "Cold Spot", "Not Sig")); D[m] = c; r[f"{m}_same%"] = (c == o[m].values).mean() * 100
            for G_, mk in (("전체", np.ones(len(c), bool)), ("종로·중구", np.isin(gu, ["종로구", "중구"])), ("서남권", reg == "서남권")):
                gi.append({"version": v, "method": m, "group": G_, "year": y, "hot_old": int((o[m].values[mk] == "Hot Spot").sum()), "hot_new": int((c[mk] == "Hot Spot").sum()), "cold_old": int((o[m].values[mk] == "Cold Spot").sum()), "cold_new": int((c[mk] == "Cold Spot").sum())})
        iq.append(r); L.append(pd.DataFrame(D))
    iq, gi, L = pd.DataFrame(iq), pd.DataFrame(gi), pd.concat(L)
    for n, x in (("불평등_수정전후", iq), ("gi_개수_수정전후", gi), ("집계구별_점수_분류", L)): x.to_csv(f"{OUT}/{n}.csv", index=False, encoding="utf-8-sig")
    pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
    print(iq.round(4).to_string(index=False)); print(gi.pivot_table(index=["version", "group", "method"], columns="year", values=["hot_old", "hot_new"]).astype(int).to_string())
    for v in ("base", "fixed24"):
        for m in sig: print("5년 Cold", v, m, sum((L[(L.version == v) & (L.year == y)][m].values == "Cold Spot").astype(int) for y in F.YEARS).__eq__(5).sum())
