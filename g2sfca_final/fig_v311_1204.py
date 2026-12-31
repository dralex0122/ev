"""2026-12-04 v3.11: 10쪽 범례 순서(상위 10%·하위 40%·그 외) + 상위 10%·하위 40% 집계구가 어느 구·행정동인지 집계(새 분석 아님, 기존 집단 정의 그대로)."""
import os
import numpy as np
import pandas as pd
import geopandas as gpd
import paper_figures_v5 as P
import fig_feedback_1202 as FB

D = f"{P.NAS}/manuscript/figures_2026-12-04_v311"
os.makedirs(D, exist_ok=True)
FB.OUT = D
FB.palma_map()

dong = gpd.read_file(f"{P.NAS}/input/raw/BND_ADM_DONG_PG/BND_ADM_DONG_PG.shp")
print(dong.columns.tolist(), dong.crs)
pts = P.gdf[["geometry"]].copy()
pts["geometry"] = pts.geometry.representative_point()
dong = dong.to_crs(pts.crs)
j = gpd.sjoin(pts, dong, how="left", predicate="within")
j = j[~j.index.duplicated()]
name_col = [c for c in dong.columns if "NM" in c.upper()][0]
gu = P.gdf["TOT_REG_CD"].str[:5].map(__import__("rerun_gistar95").R.GU_MAP).values
rows = []
for y in (2021, 2024):
    s = P.score(y).reindex(P.codes).fillna(0).values
    w = FB.pop(y)
    g = FB.groups(s, w)
    t = pd.DataFrame({"구": gu, "동": j[name_col].values, "집단": g, "낮인구": w})
    t["연도"] = y
    rows.append(t)
t = pd.concat(rows)
t.to_csv(f"{D}/Palma집단_집계구별_구동.csv", index=False, encoding="utf-8-sig")
for grp in ("상위 10%", "하위 40%"):
    for y in (2021, 2024):
        sub = t[(t.연도 == y) & (t.집단 == grp)]
        print(f"\n## {y} {grp}: 집계구 {len(sub)}곳")
        print("구(집계구 수, 집단 내 낮인구 비중%):",
              ", ".join(f"{k} {v} ({sub[sub.구 == k].낮인구.sum() / sub.낮인구.sum() * 100:.0f}%)" for k, v in sub.구.value_counts().head(8).items()))
        d = sub.groupby(["구", "동"]).size().sort_values(ascending=False).head(12)
        print("동:", ", ".join(f"{a} {b} {c}" for (a, b), c in d.items()))
P.pr("저장:", D)
