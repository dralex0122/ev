"""2026-12-29: 2025년에 불평등이 더 줄지 않은 이유 — 신규 공급 위치와 지속 Cold(2024년 도로망 고정 결과 기준).
출력: NAS output/five_year_2026-12-29/why_flat_2025/"""
import os
import numpy as np, pandas as pd, geopandas as gpd
import five_year_2021_2025 as F
from inequality_gini_palma import weighted_gini, weighted_share
from recompute_exclude_nonpublic import CAND_FP
from rerun_gistar95 import boundary
from new_supply_location_analysis import GU2REGION
OUT = f"{F.OUT}/why_flat_2025"; os.makedirs(OUT, exist_ok=True)
sv = lambda d, n: d.to_csv(f"{OUT}/{n}.csv", encoding="utf-8-sig")
pd.set_option("display.width", 220, "display.max_columns", 40)

gdf = boundary(); gdf["gu"] = gdf.TOT_REG_CD.str[:5].map(F.R.GU_MAP); gdf["reg"] = gdf.gu.map(GU2REGION)
code = gdf.TOT_REG_CD.values
d1 = F.demand_all(); W = {y: d1[d1.year == y].set_index("집계구코드")["낮_avg"].astype(float).reindex(code).fillna(0) for y in F.YEARS}
t = pd.read_csv(f"{F.OUT}/집계구별_점수_분류.csv", dtype={"oa_code": str}); t = t[t.version == "fixed24"]
Sc = {y: t[t.year == y].set_index("oa_code").score.reindex(code) for y in F.YEARS}
C = {(m, y): t[t.year == y].set_index("oa_code")[m].reindex(code).values for m in ("p05", "fdr01") for y in F.YEARS}

apt = pd.read_csv(F.APT_FP, dtype={"station_id": str}); apt = set(apt[apt.is_apt_v3].station_id)
c = pd.read_csv(CAND_FP, dtype={"station_id": str}); ex = set(c[c.final_label == "제외"].station_id)
f = pd.read_csv(F.FLAGS25, dtype={"station_id": str}); E, xy = {}, {}
for y in F.YEARS:
    q = f[f.is_effective] if y == 2025 else F.R.load_stations(y)
    if y < 2025: q = q[~q.station_id.isin(apt | ex) & q.is_open & (q.UseLimitation != "Y")]
    E[y] = q.set_index("station_id").fast_count; xy.update({a: (b, d) for a, b, d in zip(q.station_id, q.lng, q.lat)})
pts = gpd.GeoDataFrame({"sid": list(xy)}, geometry=gpd.points_from_xy(*zip(*xy.values())), crs=4326).to_crs(5179)
j = gpd.sjoin_nearest(pts, gdf[["TOT_REG_CD", "gu", "reg", "ADM_NM", "geometry"]], distance_col="d").drop_duplicates("sid").set_index("sid")
print("집계구 밖(최근접 배정) 충전소", int((j.d > 0).sum()), "최대 거리 %.0fm" % j.d.max())

def tier(y):
    """생활인구 누적 기준 하위 40 / 중간 50 / 상위 10."""
    o = np.argsort(Sc[y].values); cw = np.empty(len(o)); w = W[y].values[o]; cw[o] = np.cumsum(w) / w.sum()
    return pd.Series(np.where(cw <= .4, "하위40", np.where(cw > .9, "상위10", "중간50")), index=code)

rows, regs, gus = [], [], []
for a, b in zip(F.YEARS[:-1], F.YEARS[1:]):
    d = E[b].sub(E[a], fill_value=0); add = d[d > 0]; T = tier(a); k = j.loc[add.index]
    loc = k.TOT_REG_CD.map(T); cl = k.TOT_REG_CD.map(pd.Series(C["fdr01", a], index=code))
    r = {"기간": f"{a}->{b}", "신규(대)": int(add.sum()), "감소(대)": int(-d[d < 0].sum()), "신규비율%": round(add.sum() / E[a].sum() * 100, 1)}
    r.update({f"위치_{n}%": round(add[(loc == n).values].sum() / add.sum() * 100, 1) for n in ("하위40", "중간50", "상위10")})
    r.update({f"위치_{n}%": round(add[(cl == n).values].sum() / add.sum() * 100, 1) for n in ("Hot Spot", "Cold Spot")})
    for n in ("하위40", "중간50", "상위10"):
        m = (T == n).values; wa = lambda s, w: (s[m] * w[m]).sum() / w[m].sum()
        r[f"점수배율_{n}"] = round(wa(Sc[b].values, W[b].values) / wa(Sc[a].values, W[a].values), 3)
    rows.append(r)
    for lst, col in ((regs, "reg"), (gus, "gu")):
        x = add.groupby(k[col].values).sum(); p = W[b].groupby(gdf[col].values).sum(); p = p / p.sum() * 100
        lst.append(pd.DataFrame({"신규": x, "신규%": x / add.sum() * 100, "낮인구%": p}).fillna(0).assign(기간=f"{a}->{b}"))
R = pd.DataFrame(rows).set_index("기간"); sv(R, "신규공급_접근성수준별"); print(R.T.to_string())
regs, gus = pd.concat(regs), pd.concat(gus); sv(regs, "신규공급_권역별"); sv(gus, "신규공급_구별")
print(regs.round(1).pivot(columns="기간", values=["신규%", "낮인구%"]).to_string())
g = gus[gus.기간 == "2024->2025"].copy(); m = lambda y: (Sc[y] * W[y]).groupby(gdf.gu.values).sum() / W[y].groupby(gdf.gu.values).sum() / ((Sc[y] * W[y]).sum() / W[y].sum())
for y in (2021, 2024, 2025): g[f"상대{y}"] = m(y)
g["변화"] = g["상대2025"] - g["상대2024"]; sv(g, "구별_2025"); print(g.drop(columns="기간").sort_values("상대2024").round(2).to_string())

# 2024->2025: 공급만/인구만 바꿨을 때
od = F.read_od(f"{F.OUT}/od_stations2025_net2024.csv")
for lab, e, w in (("2024 그대로", 2024, 2024), ("공급만 2025", 2025, 2024), ("인구만 2025", 2024, 2025), ("둘 다 2025", 2025, 2025)):
    s = F.R.g2sfca(E[e].to_dict(), W[w].to_dict(), od[od.station_id.isin(E[e].index)]).reindex(code).fillna(0).values; v = W[w].values
    print(lab, "gini %.4f palma %.4f" % (weighted_gini(s, v), weighted_share(s, v, .9, 1) / weighted_share(s, v, 0, .4)))

for meth in ("p05", "fdr01"):
    P5 = np.all([C[meth, y] == "Cold Spot" for y in F.YEARS], axis=0)
    q = gdf.assign(P5=P5, w=W[2025].values, s=Sc[2025].values)
    print(f"\n[{meth}] 5년 내내 Cold {P5.sum()} ({P5.mean():.1%}), 2025 낮인구 비중 {q.w[P5].sum() / q.w.sum():.1%}, 이 집계구 안 신규(24->25) {int(E[2025].sub(E[2024], fill_value=0).clip(lower=0).groupby(j.TOT_REG_CD).sum().reindex(code).fillna(0)[P5].sum())}대")
    print(q.groupby("gu").P5.agg(["sum", "size"]).query("sum>0").sort_values("sum", ascending=False).head(12).T.to_string())
    dg = q.groupby(["gu", "ADM_NM"]).agg(지속Cold=("P5", "sum"), 집계구=("P5", "size"), 낮인구=("w", "sum"), 점수비=("s", lambda x: x.mean() / Sc[2025].mean())).assign(비율=lambda d: d.지속Cold / d.집계구 * 100).sort_values("지속Cold", ascending=False)
    sv(dg, f"행정동_5년지속Cold_{meth}"); print(dg.head(15).round(2).to_string())
