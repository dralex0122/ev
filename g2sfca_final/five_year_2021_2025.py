"""2026-12-29: 2025년을 더한 5개년(2021~2025) 접근성 + 도로 속도 결측 영향 확인. week_낮_normal, 최종(nonpublic) 기준.

base    : 해마다 그 해 도로망 사용(기존 최종 방식). 2021~2024는 저장된 OD를 그대로 쓰고 기존 점수와 일치하는지 검산
fixed24 : 다섯 해 모두 2024년 도로망으로 고정 -> 연도별 속도 결측(기본값 대체) 비율 차이와 교통 변화를 제거한 확인용
*_x5    : 공용 여부가 확실하지 않은 2025년 충전소 5곳(36대)을 뺀 판(2025년만 계산)

실행: python five_year_2021_2025.py od   -> 2025년 급속 충전소 전체를 2025·2024 도로망에서 각각 이동시간 계산
      python five_year_2021_2025.py calc -> 점수, Gi*(k=20), 지니, Palma
출력: NAS output/five_year_2026-12-29/ (기존 결과는 읽기만 함)
"""
import os
import sys
from multiprocessing import Pool

import pyproj
os.environ.setdefault("PROJ_DATA", pyproj.datadir.get_data_dir())

import numpy as np
import pandas as pd

from g2sfca_final_supply import NAS, D1_FP, APT_FP, GAUSSIAN_OD_DIR, CUTOFF_SEC
import recheck_uselimitation_week_day as R

OUT = f"{NAS}/output/five_year_2026-12-29"
GRAPH = f"{NAS}/input/processed/도로망_그래프/서울_연도별_시간대통합"
D1_25 = f"{os.path.dirname(D1_FP)}/d1_final_2025.csv"
FLAGS25 = f"{NAS}/output/chargers_2025/seoul_fast_chargers_2025_flags.csv"
YEARS = [2021, 2022, 2023, 2024, 2025]
UNSURE = "EBS009|EBS010|언틸포에이엠|한진.*김포공항|김포공항.*한진|중랑공영차고지"
os.makedirs(OUT, exist_ok=True)
pr = lambda *a: print(*a, flush=True)


def demand_all():
    return pd.concat([pd.read_csv(f, dtype={"집계구코드": str}) for f in (D1_FP, D1_25)], ignore_index=True)


# ---------- 이동시간 ----------
def _reach(args):
    import networkx as nx
    sid, node = args
    reach = nx.single_source_dijkstra_path_length(G, node, cutoff=CUTOFF_SEC, weight="travel_time")
    return [(sid, oa, round(tt, 1)) for n, tt in reach.items() if n in OA_NODE for oa in OA_NODE[n]]


def od(net):
    """g2sfca_run.py의 이동시간 계산과 같은 방식(최근접 노드, 충전소에서 출발, 900초)."""
    global G, OA_NODE
    import networkx as nx
    from pyproj import Transformer
    from scipy.spatial import cKDTree
    G = nx.read_graphml(f"{GRAPH}/{net}/seoul_{net}_week_낮_normal_연평균.graphml")
    for _, _, d in G.edges(data=True):
        d["travel_time"] = float(d["travel_time"])
    ids = list(G.nodes())
    tree = cKDTree([(float(G.nodes[n]["x"]), float(G.nodes[n]["y"])) for n in ids])
    tf = Transformer.from_crs("EPSG:4326", "EPSG:5179", always_xy=True)
    near = lambda lon, lat: [ids[i] for i in tree.query(np.column_stack(tf.transform(np.asarray(lon), np.asarray(lat))))[1]]
    d1 = pd.read_csv(D1_25, dtype={"집계구코드": str})
    OA_NODE = {}
    for oa, n in zip(d1["집계구코드"], near(d1.lon, d1.lat)):
        OA_NODE.setdefault(n, []).append(oa)
    st = R.load_stations(2025)
    with Pool(8) as p:
        rows = [r for part in p.imap_unordered(_reach, list(zip(st.station_id, near(st.lng, st.lat))), chunksize=20) for r in part]
    df = pd.DataFrame(rows, columns=["station_id", "oa_code", "travel_time_sec"]).sort_values(["station_id", "oa_code"])
    df.to_csv(f"{OUT}/od_stations2025_net{net}.csv", index=False, encoding="utf-8-sig")
    pr(f"net{net}: 충전소 {len(st)} 쌍 {len(df):,} 중앙값 {df.travel_time_sec.median()}초")


# ---------- 점수·Gi*·불평등 ----------
def read_od(fp):
    return pd.read_csv(fp, dtype={"station_id": str, "oa_code": str})


def score_job(job):
    ver, year, eff, demand = job
    if ver.startswith("base") and year < 2025:
        t = read_od(f"{GAUSSIAN_OD_DIR}/od_{year}_week_낮_normal.csv")
    else:
        t = read_od(f"{OUT}/od_stations2025_net{2025 if ver.startswith('base') else 2024}.csv")
    miss = set(eff) - set(t.station_id)
    t = t[t.station_id.isin(eff)]
    return ver, year, R.g2sfca(eff, demand, t), len(miss)


def calc():
    import libpysal
    import esda
    from scipy.stats import norm, false_discovery_control
    from inequality_gini_palma import weighted_gini, weighted_share, OUT_FP as INEQ_FP
    from recompute_exclude_nonpublic import NONPUBLIC_DIR, CAND_FP
    from rerun_gistar95 import boundary, GS_DIR
    from new_supply_location_analysis import GU2REGION

    # 2024 도로망에서 새로 계산한 OD가 기존 2024 OD와 같은지 검산
    a = read_od(f"{GAUSSIAN_OD_DIR}/od_2024_week_낮_normal.csv")
    b = read_od(f"{OUT}/od_stations2025_net2024.csv")
    m = a.merge(b[b.station_id.isin(set(a.station_id))], on=["station_id", "oa_code"], how="outer", suffixes=("", "_n"), indicator=True)
    dif = (m.travel_time_sec - m.travel_time_sec_n).abs()
    pr(f"[검산] 2024 OD: 기존 {len(a):,}쌍, 짝 안 맞는 쌍 {(m._merge != 'both').sum()}, 최대 차이 {dif.max():.2f}초, 0.1초 초과 {(dif > .11).sum()}")

    d1 = demand_all()
    pr("집계구 좌표 연도 간 최대 차이:", d1.groupby("집계구코드")[["lon", "lat"]].agg(np.ptp).max().to_dict())
    apt = pd.read_csv(APT_FP, dtype={"station_id": str}); apt = set(apt[apt.is_apt_v3].station_id)
    cand = pd.read_csv(CAND_FP, dtype={"station_id": str}); excl = set(cand[cand.final_label == "제외"].station_id)
    f25 = pd.read_csv(FLAGS25, dtype={"station_id": str})
    unsure = f25[f25.is_effective & f25.name.str.contains(UNSURE, na=False)]
    pr("확실하지 않은 충전소:\n", unsure[["station_id", "name", "fast_count", "is_new_2025"]].to_string(index=False))
    assert len(unsure) == 5 and unsure.fast_count.sum() == 36

    jobs, sup = [], []
    for y in YEARS:
        if y == 2025:
            e = f25[f25.is_effective]
        else:
            s = R.load_stations(y)
            e = s[~s.station_id.isin(apt | excl) & s.is_open & (s.UseLimitation != "Y")]
        eff = dict(zip(e.station_id, e.fast_count))
        d = d1[d1.year == y]
        dem = dict(zip(d["집계구코드"], d["낮_avg"].astype(float)))
        sup.append({"year": y, "stations": len(eff), "chargers": int(sum(eff.values()))})
        jobs += [("base", y, eff, dem), ("fixed24", y, eff, dem)]
        if y == 2025:
            e5 = {k: v for k, v in eff.items() if k not in set(unsure.station_id)}
            jobs += [("base_x5", y, e5, dem), ("fixed24_x5", y, e5, dem)]
    pr(pd.DataFrame(sup).to_string(index=False))
    with Pool(6) as p:
        res = p.map(score_job, jobs, chunksize=1)

    gdf = boundary(); codes = gdf["TOT_REG_CD"].values
    gu = gdf["TOT_REG_CD"].str[:5].map(R.GU_MAP).values
    reg = pd.Series(gu).map(GU2REGION).values
    w = libpysal.weights.KNN.from_array(np.array([[c.x, c.y] for c in gdf.geometry.centroid]), k=20)
    old_gi = pd.read_csv(f"{GS_DIR}/gi_k20_gistar95.csv", dtype={"oa_code": str})
    old_in = pd.read_csv(INEQ_FP)

    ineq, gi, long = [], [], []
    for ver, y, s, miss in res:
        s = s.reindex(codes).fillna(0)
        if ver == "base" and y < 2025:
            o = pd.read_csv(f"{NONPUBLIC_DIR}/g2sfca_score_{y}_week_낮_normal.csv", dtype={"oa_code": str}).set_index("oa_code").accessibility_score
            pr(f"[검산] {y} 점수 최대 차이 {(s - o.reindex(codes)).abs().max():.1e}")
        d = d1[d1.year == y].set_index("집계구코드")["낮_avg"].astype(float).reindex(codes).fillna(0).values
        r = {"version": ver, "year": y, "missing_station": miss, "mean_x1000": s.mean() * 1000, "zero_pct": (s == 0).mean() * 100}
        for lab, ww in (("pop", d), ("oa", np.ones(len(s)))):
            r[f"gini_{lab}"] = weighted_gini(s.values, ww)
            r[f"palma_{lab}"] = weighted_share(s.values, ww, .9, 1) / weighted_share(s.values, ww, 0, .4)
        ineq.append(r)
        z = esda.getisord.G_Local(s.values, w, transform="B", star=True, permutations=0).Zs
        p_ = 2 * norm.sf(np.abs(z)); q = false_discovery_control(p_, method="bh")
        L = {"version": ver, "year": y, "oa_code": codes, "gu": gu, "region": reg, "score": s.values, "z": z}
        for meth, sig in (("p05", p_ < .05), ("fdr05", q < .05), ("fdr01", q < .01), ("p001", p_ < .001)):
            c = np.where(sig & (z > 0), "Hot Spot", np.where(sig & (z < 0), "Cold Spot", "Not Sig")); L[meth] = c
            if meth == "p05" and ver == "base" and y < 2025:
                assert (c == old_gi[old_gi.year == y].set_index("oa_code").nonpublic.reindex(codes).values).all()
            for g, mk in [("전체", np.ones(len(c), bool)), ("종로·중구", np.isin(gu, ["종로구", "중구"]))] + [(k, reg == k) for k in sorted(set(reg))] + [(k, gu == k) for k in sorted(set(gu))]:
                gi.append({"version": ver, "year": y, "method": meth, "group": g, "n": int(mk.sum()),
                           "hot": int((c[mk] == "Hot Spot").sum()), "cold": int((c[mk] == "Cold Spot").sum())})
        long.append(pd.DataFrame(L))
    ineq, gi, long = pd.DataFrame(ineq), pd.DataFrame(gi), pd.concat(long)
    o = old_in[old_in.weight == "낮인구"].set_index("year"); n = ineq[ineq.version == "base"].set_index("year")
    pr("[검산] 지니·Palma 기존값과 최대 차이", (n.gini_pop - o.gini).abs().max().round(5), (n.palma_pop - o.palma).abs().max().round(5), "/ Gi* p<0.05 분류 4개년 일치")
    ineq.to_csv(f"{OUT}/불평등_연도별.csv", index=False, encoding="utf-8-sig")
    gi.to_csv(f"{OUT}/gi_개수_연도별.csv", index=False, encoding="utf-8-sig")
    long.to_csv(f"{OUT}/집계구별_점수_분류.csv", index=False, encoding="utf-8-sig")
    pr(ineq.round(4).to_string(index=False))
    top = ["전체", "종로·중구"] + sorted(set(reg))
    for meth in ("p05", "fdr01", "p001"):
        t = gi[(gi.method == meth) & gi.group.isin(top)]
        for v in ("hot", "cold"):
            pr(f"\n[{meth}] {v}\n", t.pivot(index=["version", "year"], columns="group", values=v)[top].to_string())
    P = long.set_index(["version", "year"])
    for y in YEARS:
        x, f = P.loc[("base", y)], P.loc[("fixed24", y)]
        pr(y, "점수 순위상관 %.4f" % pd.Series(x.score.values).corr(pd.Series(f.score.values), method="spearman"),
           "분류 일치", {k: round((x[k].values == f[k].values).mean(), 3) for k in ("p05", "fdr01", "p001")})


if __name__ == "__main__":
    od(int(sys.argv[2])) if sys.argv[1] == "od" else calc()
