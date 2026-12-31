"""2026-12-31: 분석 선택의 모든 조합에서 결론이 유지되는지 확인.
방향3 x 시간기준3(10·15·20분) x 도로망2 x 속도결측3 x 인구2 x 거리함수2 x 공급6 x (Gi* 이웃수5 x 유의성4 | 지니 가중2), 5개년.
출력: NAS output/five_year_2026-12-29/multiverse/"""
import os, sys, json, gzip
from multiprocessing import Pool
sys.argv = ["x", "lib"]
import numpy as np, pandas as pd
import rerun_inbound_1231 as I
import speed_gap_fill_check as G
F, C = I.F, I.C; S = {"station_id": str}; OUT = f"{C.BASE}/multiverse"; os.makedirs(OUT, exist_ok=True); YS = F.YEARS
from recompute_exclude_nonpublic import CAND_FP
from rerun_gistar95 import boundary
from new_supply_location_analysis import GU2REGION
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree
from scipy.special import erfc
from scipy.stats import false_discovery_control
from pyproj import Transformer

# ---- 공급 6가지
raw = pd.DataFrame(json.load(gzip.open(f"{F.NAS}/output/chargers_2025/서울_충전기별_원자료_20261231.json.gz", "rt", encoding="utf-8")))
raw = raw[pd.to_numeric(raw.output, errors="coerce") >= 50].assign(y=lambda d: pd.to_numeric(d.year, errors="coerce"))
MULTI = raw.groupby("statId").y.nunique(); MULTI = set(MULTI[MULTI > 1].index); CNT = {y: raw[raw.y <= y].groupby("statId").size() for y in YS}
f25 = pd.read_csv(F.FLAGS25, dtype=S).set_index("station_id")
A = pd.read_csv(f"{F.NAS}/output/apt_charger_flags/seoul_chargers_2025_apt_v3_final.csv", dtype=S).set_index("station_id")
SG = ["is_apt_keyword", "is_apt_brand", "is_apt_reverse", "is_apt_note", "is_apt_reb"]
APT = set(A[A.is_apt_v3].index); APT50 = {s for s in APT if not A.loc[s, SG].astype(bool).any()}
APT50 -= set(f25[f25.name.str.contains("택시|여객|운수|상운|교통", na=False)].index)       # 운수사는 되살리지 않음
HD, CLOSED = "ST117118", {"BNBN0543"}                                                    # 흥덕기업(문구 오독), KBS 연구동(비개방)
RESTRICT = {"HY000003", "RE000182", "JA110196", "EV006267", "HM001114", "ST114704", "PC000474", "RE000355"}   # 관계자·거주자·직원 외 이용 불가
DUP = {"ST601468", "ST601469", "ST601470", "ST601472", "ST601473", "BNBN0904"}            # 이중 등록 의심 5, 둔촌주공
kc = pd.read_csv(CAND_FP, dtype=S); EX = set(kc[kc.final_label == "제외"].station_id) | set(f25[f25.is_nonpublic_kw].index)


def supply(y, fix, strict, apt):
    q = F.R.load_stations(y); ok = (q.UseLimitation != "Y") & ~q.station_id.isin(EX) & (q.is_open | (fix & (q.station_id == HD)))
    ok &= ~q.station_id.isin(APT - (APT50 if apt == "50m 제외" else APT if apt == "없음" else set()))
    if fix: ok &= ~q.station_id.isin(CLOSED)
    if strict: ok &= ~q.station_id.isin(RESTRICT | DUP)
    e = dict(zip(q.station_id[ok], q.fast_count[ok]))
    if fix:
        full = F25CNT
        q5 = LOAD25[~LOAD25.station_id.isin(APT - (APT50 if apt == "50m 제외" else APT if apt == "없음" else set())) & (LOAD25.UseLimitation != "Y") & ~LOAD25.station_id.isin(EX | CLOSED | (RESTRICT | DUP if strict else set())) & (LOAD25.is_open | (LOAD25.station_id == HD))]
        for s in MULTI & set(q5.station_id):
            n = min(int(CNT[y].get(s, 0)), int(full[s])); e.pop(s, None)
            if n: e[s] = n
    return e


LOAD25 = F.R.load_stations(2025); F25CNT = LOAD25.set_index("station_id").fast_count
SUP = {"1 v5": (0, 0, "v3"), "2 오류수정": (1, 0, "v3"), "3 오류수정+제한·중복 제외": (1, 1, "v3"), "4 오류수정+50m 공영주차장 포함": (1, 0, "50m 제외"), "5 모두(3+4)": (1, 1, "50m 제외"), "6 아파트 제외 안함": (1, 0, "없음")}
g = boundary(); CODE = g.TOT_REG_CD.values; gu = g.TOT_REG_CD.str[:5].map(F.R.GU_MAP); SW = (gu.map(GU2REGION) == "서남권").values; DT = gu.isin(["종로구", "중구"]).values
XY = np.array([[p.x, p.y] for p in g.geometry.centroid]); NB = cKDTree(XY).query(XY, 31)[1]; KS = (10, 15, 20, 25, 30)
D = F.demand_all(); W = {y: D[D.year == y].set_index("집계구코드")["낮_avg"].astype(float).reindex(CODE).values for y in YS}
tf = Transformer.from_crs("EPSG:4326", "EPSG:5179", always_xy=True)
SID = LOAD25.station_id.values; SXY = np.column_stack(tf.transform(LOAD25.lng.values, LOAD25.lat.values)); q = D[D.year == 2025].set_index("집계구코드").reindex(CODE); OXY = np.column_stack(tf.transform(q.lon.values, q.lat.values))
E = {k: {y: pd.Series(supply(y, *v)).reindex(SID).fillna(0).values for y in YS} for k, v in SUP.items()}


def gi(a):
    n = len(a); m, s = a.mean(), a.std(); r = []; cs = np.cumsum(a[NB], 1)
    for k in KS:
        w = k + 1; z = (cs[:, k] - w * m) / (s * np.sqrt((n * w - w * w) / (n - 1))); p = erfc(np.abs(z) / 2 ** .5); q = false_discovery_control(p)
        for nm, ok in (("p05", p < .05), ("fdr05", q < .05), ("fdr01", q < .01), ("p001", p < .001)):
            h = ok & (z > 0); r.append((k, nm, h[DT].sum(), h[SW].sum(), h.sum(), (ok & (z < 0))[DT].sum()))
    return r


def ineq(a, w):
    o = np.argsort(a); a, w = a[o], w[o] / w.sum(); xw = a * w; t = xw.sum(); cw = np.cumsum(w); gini = 2 * (xw * (cw - w / 2)).sum() / t - 1
    sh = lambda lo, hi: (xw * np.clip((np.minimum(cw, hi) - np.maximum(cw - w, lo)) / w, 0, 1)).sum() / t
    return gini, sh(.9, 1) / sh(0, .4)


def job(x):
    net, fill, e, spd, xy = x; ids = list(xy); pos = {n: i for i, n in enumerate(ids)}; T = cKDTree(list(xy.values())); js, io = T.query(SXY)[1], T.query(OXY)[1]
    M = csr_matrix((e.L.values / (spd.values * 1000 / 3600), (e.u.map(pos).values, e.v.map(pos).values)), shape=(len(ids),) * 2)
    uj, inv = np.unique(js, return_inverse=True); out = dijkstra(M, indices=uj, limit=1800)[:, io][inv].astype("f4"); inn = dijkstra(M.T.tocsr(), indices=uj, limit=1800)[:, io][inv].astype("f4")
    TT = {"집계구→충전소": inn, "충전소→집계구": out, "왕복평균": (inn + out) / 2}; gr, ir = [], []
    todo = [("그해", net)] + ([("2024고정", y) for y in YS] if net == 2024 else [])
    for dr, t in TT.items():
        for cut in (600, 900, 1200):
            r = t / cut
            for dc in ("가우시안", "지수"):
                fm = np.where(r <= 1, (np.exp(-r * r / 2) - np.exp(-.5)) / (1 - np.exp(-.5)) if dc == "가우시안" else np.exp(-t / 300), 0).astype("f4")
                for nv, y in todo:
                    for pv, py in (("그해", y), ("2024고정", 2024)):
                        den = fm @ W[py].astype("f4")
                        for sp in SUP:
                            s = E[sp][y]; a = (np.divide(s, den, out=np.zeros(len(s)), where=den > 0).astype("f4") @ fm).astype(float); key = (dr, cut // 60, nv, fill, pv, dc, sp, y)
                            gr += [key + z for z in gi(a)]; ir += [key + (nw,) + ineq(a, ww) for nw, ww in (("인구가중", W[py]), ("비가중", np.ones(len(a))))]
    return gr, ir


if __name__ == "__main__":
    for k, v in E.items(): print(k, {y: (int((v[y] > 0).sum()), int(v[y].sum())) for y in YS}, flush=True)
    with Pool(5) as p: P = p.map(G.prep, YS, chunksize=1)
    jobs = [(y, f, e, v[f], xy) for y, e, v, _, xy in P for f in ("default", "rank", "own")]; jobs.sort(key=lambda j: j[0] != 2024)
    with Pool(8) as p: R = p.map(job, jobs, chunksize=1)
    K = ["방향", "분", "도로망", "속도결측", "인구", "거리함수", "공급", "year"]
    pd.DataFrame(sum([r[0] for r in R], []), columns=K + ["k", "기준", "도심Hot", "서남Hot", "전체Hot", "도심Cold"]).to_parquet(f"{C.CACHE}/mv_gi.parquet")
    pd.DataFrame(sum([r[1] for r in R], []), columns=K + ["가중", "gini", "palma"]).to_parquet(f"{C.CACHE}/mv_ineq.parquet"); print("완료")
