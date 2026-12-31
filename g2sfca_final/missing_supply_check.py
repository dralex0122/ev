"""2026-12-29: 2026년 목록으로 거슬러 만든 공급에서 빠진(철거 등) 급속 충전기가 결론에 주는 영향 모의 확인.
공식 누적(차지인포, 원자료 무공해차 통합누리집, 서울 급속, 각 연도 12월)과의 차이 비율만큼 유효 공급에 충전기를 더함. 2024년 도로망 고정.
같은곳: 그 해 충전소 위치에서 무작위 / 오래된곳: 2020년 이전 설치 충전소 위치에서 무작위 / 서남권만: 빠진 것이 모두 서남권에 있었다는 극단 가정
각 200회. 출력: NAS output/five_year_2026-12-29/누락공급_모의.csv"""
from multiprocessing import Pool
import json
import five_year_2021_2025 as F
import libpysal, numpy as np, pandas as pd
from scipy.stats import norm, false_discovery_control
from inequality_gini_palma import weighted_gini, weighted_share
from recompute_exclude_nonpublic import CAND_FP
from rerun_gistar95 import boundary
from new_supply_location_analysis import GU2REGION

RAW = {2021: 1179, 2022: 1967, 2023: 3401, 2024: 4351, 2025: 5124}
OFFI = {2021: 1621, 2022: 2211, 2023: 4079, 2024: 4545, 2025: 5600}
g = boundary(); code = g.TOT_REG_CD.values; gu = g.TOT_REG_CD.str[:5].map(F.R.GU_MAP).values; reg = pd.Series(gu).map(GU2REGION).values
dt, sw = np.isin(gu, ["종로구", "중구"]), reg == "서남권"
W = libpysal.weights.KNN.from_array(np.array([[c.x, c.y] for c in g.geometry.centroid]), k=20).sparse.tocsr(); n = len(code)


def gi(s):
    x = s.mean(); sd = np.sqrt((s ** 2).mean() - x ** 2)
    return (W @ s + s - 21 * x) / (sd * np.sqrt((n * 21 - 441) / (n - 1)))


def stat(s, q):
    z = gi(s); p = 2 * norm.sf(abs(z)); o = [weighted_gini(s, q), weighted_share(s, q, .9, 1) / weighted_share(s, q, 0, .4)]
    for m in (p < .05, false_discovery_control(p) < .01): h = m & (z > 0); o += [h.sum(), h[dt].sum(), h[sw].sum()]
    return o


def run(y):
    f = pd.read_csv(F.FLAGS25, dtype={"station_id": str}); apt = pd.read_csv(F.APT_FP, dtype={"station_id": str}); k = pd.read_csv(CAND_FP, dtype={"station_id": str})
    bad = set(apt[apt.is_apt_v3].station_id) | set(k[k.final_label == "제외"].station_id)
    e = f[f.is_effective] if y == 2025 else F.R.load_stations(y)
    if y < 2025: e = e[~e.station_id.isin(bad) & e.is_open & (e.UseLimitation != "Y")]
    e = e.reset_index(drop=True); q = D[y].reindex(code).values
    t = OD[OD.station_id.isin(e.station_id)]; K = np.zeros((len(e), n), "f8")
    K[t.station_id.map({s: i for i, s in enumerate(e.station_id)}).values, t.oa_code.map({c: i for i, c in enumerate(code)}).values] = (np.exp(-.5 * (t.travel_time_sec / 900) ** 2) - np.exp(-.5)) / (1 - np.exp(-.5))
    d = K @ q; U = K / np.where(d > 0, d, np.inf)[:, None]; c = e.fast_count.values.astype(float); r = [[y, "현재", 0, 0] + stat(c @ U, q)]
    yr = e.station_id.map(YR).fillna(9999).astype(int).values; rg = e.address.str.extract(r"(\S+구)(?:\s|$)")[0].map(GU2REGION).values
    pools = {"같은곳": np.ones(len(e), bool), "오래된곳": yr <= 2020, "서남권만": rg == "서남권"}; add = round(c.sum() * (OFFI[y] / RAW[y] - 1)); rng = np.random.default_rng(y)
    for nm, m in pools.items():
        ix = np.where(m)[0]
        for i in range(200):
            a = c.copy(); left = add
            while left > 0: j = rng.choice(ix); v = min(c[j], left); a[j] += v; left -= v
            r.append([y, nm, add, i] + stat(a @ U, q))
    return r


D = F.demand_all(); D = {y: D[D.year == y].set_index("집계구코드")["낮_avg"].astype(float) for y in F.YEARS}
OD = F.read_od(f"{F.OUT}/od_stations2025_net2024.csv")
YR = {x["properties"]["station_id"]: x["properties"].get("year") for x in json.load(open(f"{F.NAS}/input/processed/yearly_snapshots/metro7_ev_chargers_2025.geojson"))["features"]}
if __name__ == "__main__":
    with Pool(5) as p: R = pd.DataFrame(sum(p.map(run, F.YEARS, chunksize=1), []), columns="year case added rep gini palma p05 p05_도심 p05_서남 fdr01 fdr01_도심 fdr01_서남".split())
    R.to_csv(f"{F.OUT}/누락공급_모의.csv", index=False, encoding="utf-8-sig"); pd.set_option("display.width", 220)
    for v in ("gini", "palma", "p05_도심", "p05_서남", "fdr01", "fdr01_도심", "fdr01_서남"):
        x = R.groupby(["case", "year"])[v].quantile([.025, .5, .975]).unstack(); f = "{:.3f}" if v in ("gini", "palma") else "{:.0f}"
        print("\n" + v); print(x.apply(lambda r: f"{f.format(r[.5])} ({f.format(r[.025])}~{f.format(r[.975])})", axis=1).unstack().to_string())
    print(R.groupby(["year", "case"]).added.first().unstack())
