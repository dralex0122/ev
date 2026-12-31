"""2026-12-04: 집계구로 서울 25개 구 경계를 '빈틈·겹침 없는 분할(coverage)'로 다시 만든다.
기존 방식(구마다 dissolve 후 따로 버퍼)은 구끼리 겹침(경계 두 줄)·틈·가짜 구멍(용산)을 만들었음.
방법: 2m 닫힘 → 앞 구에서 빼서 서로소 → 모든 경계선을 잘라 면으로 다시 짓고 틈 면은 경계를 가장 길게 맞댄 구에 배정
→ 공유 경계 유지 단순화(3m). 출력: NAS input/processed/boundary_clean/seoul_gu_coverage.gpkg"""
import glob, time, sys
import numpy as np, geopandas as gpd, shapely
from shapely.geometry import Polygon
from shapely.ops import unary_union
t0 = time.time()
NAS = '/mnt/cowork/EV' if glob.os.path.exists('/mnt/cowork/EV') else '/Volumes/cowork/EV'
f = [x for x in glob.glob(f'{NAS}/input/raw/*/*.shp') if '2016' in x][0]
g = gpd.read_file(f).set_crs(epsg=5179, allow_override=True)
g["TOT_REG_CD"] = g["TOT_REG_CD"].astype(str); g = g[g.TOT_REG_CD.str.startswith("11")].reset_index(drop=True)
g["geometry"] = shapely.make_valid(g.geometry.values)
g["geometry"] = g.geometry.apply(lambda x: unary_union([p for p in getattr(x, "geoms", [x]) if p.geom_type in ("Polygon", "MultiPolygon")]))
g["gu"] = g.TOT_REG_CD.str[:5]
parts = lambda x: list(getattr(x, "geoms", [x]))

# 1) 서울 외곽: 합집합의 가장 큰 덩어리 바깥 테두리(내부 틈 없음)
u = unary_union(list(g.geometry)).buffer(30).buffer(-30)
city = Polygon(max(parts(u), key=lambda p: p.area).exterior)
# 2) 구 핵심부: 2m 닫힘으로 미세 틈 제거 → 외곽 안으로 자르고 겹침은 앞 구에서 빼서 서로소로
core = g.dissolve(by="gu").geometry.buffer(2).buffer(-2).intersection(city)
taken = None; cs = {}
for k in sorted(core.index):
    c = core[k] if taken is None else core[k].difference(taken)
    cs[k] = c; taken = c if taken is None else taken.union(c)
# 3) 모든 경계선을 잘라 면(face)으로 다시 짓고, 각 면을 구에 배정 → 이웃 구가 같은 선을 정확히 공유
cg = gpd.GeoSeries(cs)
lines = unary_union([shapely.set_precision(c.boundary, 0.01) for c in cs.values()] + [shapely.set_precision(city.boundary, 0.01)])
faces = [f for f in shapely.get_parts(shapely.polygonize(shapely.get_parts(lines))) if city.contains(f.representative_point())]
print("면", len(faces))
own = {k: [] for k in cs}; gapf = []
for fc in faces:
    hit = cg[cg.contains(fc.representative_point())]
    (own[hit.index[0]].append(fc) if len(hit) else gapf.append(fc))
print("틈 면", len(gapf), "면적합", round(sum(f.area for f in gapf)))
# 틈 면은 경계를 가장 길게 맞댄 구에 배정(배정된 면이 다음 틈의 이웃이 될 수 있어 여러 번 반복)
pending = gapf
for it in range(10):
    cur = {k: unary_union(v) for k, v in own.items()}
    nxt = []
    for fc in pending:
        L = {k: fc.boundary.intersection(c.boundary).length for k, c in cur.items() if c.intersects(fc)}
        L = {k: v for k, v in L.items() if v > 0}
        if L: own[max(L, key=L.get)].append(fc)
        else: nxt.append(fc)
    pending = nxt
    if not pending: break
print("배정 못 한 틈 면", len(pending))
cs = {k: unary_union(v) for k, v in own.items()}
# 4) 본체가 아닌 작은 조각은 경계를 가장 길게 맞댄 이웃 구로
for it in range(3):
    moved = 0
    for k in list(cs):
        ps = sorted(parts(cs[k]), key=lambda p: -p.area)
        for p in ps[1:]:
            L = {j: p.boundary.intersection(cs[j].boundary).length for j in cs if j != k and cs[j].intersects(p)}
            L = {j: v for j, v in L.items() if v > 0}
            if L:
                j = max(L, key=L.get); cs[j] = unary_union([cs[j], p]); cs[k] = cs[k].difference(p); moved += 1
    print("조각 이동", moved)
    if not moved: break
# 5) 공유 경계를 유지하며 3m 단순화(지그재그 제거)
arr = np.array([cs[k] for k in sorted(cs)])
print("단순화 전 coverage 유효:", shapely.coverage_is_valid(arr))
arr = shapely.coverage_simplify(arr, tolerance=3)
print("단순화 후 coverage 유효:", shapely.coverage_is_valid(arr))
out = gpd.GeoDataFrame({"gu_cd": sorted(cs)}, geometry=list(arr), crs=g.crs)
# 점검
uu = unary_union(list(out.geometry))
print("합집합 조각", len(parts(uu)), "내부 구멍", sum(len(p.interiors) for p in parts(uu)),
      "구별 조각수 최대", max(len(parts(x)) for x in out.geometry), "구 내부 구멍", sum(len(p.interiors) for x in out.geometry for p in parts(x)))
ov = sum(out.geometry[i].intersection(out.geometry[j]).area for i in range(25) for j in range(i + 1, 25))
print("겹침 면적", round(ov, 2), "외곽 대비 면적차", round(uu.area - city.area, 1), "초", round(time.time() - t0))
fp = sys.argv[1] if len(sys.argv) > 1 else f"{NAS}/input/processed/boundary_clean/seoul_gu_coverage.gpkg"
glob.os.makedirs(glob.os.path.dirname(fp), exist_ok=True)
out.to_file(fp, driver="GPKG")
print("저장", fp)
