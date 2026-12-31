"""
2026-12-02 발표 v3.1: 발표 지도 테두리 통일.
모든 지도가 같은 구 경계(20m 버퍼로 슬리버 제거)와 같은 시 외곽선(가장 큰 덩어리의 바깥 테두리)을 쓰고,
슬라이드에 들어갔을 때 선 굵기가 같아 보이도록 그림마다 scale(= 슬라이드 표시 폭 / 그림 폭)로 보정한다.
슬라이드 표시 기준: 외곽선 0.75pt, 구 경계 0.35pt.
"""
import os
import geopandas as gpd
from shapely.geometry import Polygon

OUTLINE_C, GU_C = "#3a3a3a", "#8c8c8c"
OUTLINE_PT, GU_PT = 0.75, 0.35


GU_COVERAGE_FP = "input/processed/boundary_clean/seoul_gu_coverage.gpkg"  # build_gu_coverage.py
_COV = None


def coverage():
    global _COV
    if _COV is None:
        root = "/mnt/cowork/EV" if os.path.exists("/mnt/cowork/EV") else "/Volumes/cowork/EV"
        _COV = gpd.read_file(f"{root}/{GU_COVERAGE_FP}")
    return _COV


def clean_gu(gu):
    """12/4: 구마다 따로 20m 버퍼를 주던 방식은 구끼리 겹침(경계 두 줄)·틈·가짜 구멍을 만들어서,
    빈틈·겹침 없는 구 분할(build_gu_coverage.py)로 도형만 바꿔 끼움. 행·속성(구 이름 등)은 그대로."""
    cov = coverage().to_crs(gu.crs)
    gu = gu.copy()
    idx = [int(cov.geometry.intersection(g).area.values.argmax()) for g in gu.geometry]
    assert len(set(idx)) == len(idx) == len(cov), "구 매칭 실패"
    gu["geometry"] = cov.geometry.values[idx]
    return gu


def outer(gu):
    u = gu.union_all()
    if u.geom_type == "Polygon" and not list(u.interiors):  # 분할이면 합집합 바깥선 그대로(구 경계와 정확히 맞음)
        return gpd.GeoSeries([Polygon(u.exterior)], crs=gu.crs)
    u = u.buffer(30).buffer(-30)
    polys = list(u.geoms) if hasattr(u, "geoms") else [u]
    return gpd.GeoSeries([Polygon(max(polys, key=lambda p: p.area).exterior)], crs=gu.crs)


def frame(ax, gu, scale=1.0, zorder=5):
    """구 경계 + 시 외곽선. gu는 clean_gu 결과."""
    gu.boundary.plot(ax=ax, color=GU_C, linewidth=GU_PT / scale, zorder=zorder)
    outer(gu).boundary.plot(ax=ax, color=OUTLINE_C, linewidth=OUTLINE_PT / scale, zorder=zorder + 0.1)
    ax.set_axis_off()


def north_arrow(ax, x, y, h, scale=1.0, corner="sw"):
    """QGIS 기본 방위표 모양(화살촉 외곽 + 왼쪽 절반 빗금). 축척 막대 바로 위에 작게 두어 지도 요소로 묶음.
    x, y = 왼쪽 아래 위치(축 비율), h = 높이(축 높이 비율). 선 굵기·색은 시 외곽선과 같게."""
    import matplotlib.pyplot as plt
    from matplotlib.patches import Polygon as MPoly
    if corner == "ne":  # (x, y) = 오른쪽 위 모서리
        x, y = x - h, y - h
    iax = ax.inset_axes([x, y, h, h])
    iax.set_anchor("NE" if corner == "ne" else "SW")
    return _draw_arrow(iax, scale)


def north_arrow_at(ax, cx, y, size, scale=1.0):
    """지도 좌표(m) 기준 방위표: cx = 화살촉 가운데 x, y = 아래 끝, size = 높이. 축척 막대와 정확히 줄 맞춤용."""
    iax = ax.inset_axes([cx - 0.5 * size, y, size, size], transform=ax.transData)
    return _draw_arrow(iax, scale)


def _draw_arrow(iax, scale):
    import matplotlib.pyplot as plt
    from matplotlib.patches import Polygon as MPoly
    iax.set_xlim(-0.5, 0.5); iax.set_ylim(-0.02, 1.02); iax.set_aspect("equal", adjustable="box")
    iax.set_axis_off(); iax.patch.set_alpha(0)
    # 12/4: 좌우가 좁아 보인다는 의견 → 폭:높이 0.56 → 0.8, 가운데 정렬
    tip, right, notch, left = (0, 1), (0.40, 0), (0, 0.30), (-0.40, 0)
    with plt.rc_context({"hatch.linewidth": 0.3 / scale, "hatch.color": "#8c8c8c"}):
        iax.add_patch(MPoly([tip, notch, left], closed=True, facecolor="none", edgecolor="#8c8c8c",
                            hatch="//////", linewidth=0))
    iax.add_patch(MPoly([tip, right, notch, left], closed=True, facecolor="white", edgecolor=OUTLINE_C,
                        linewidth=OUTLINE_PT / scale, joinstyle="miter", zorder=0))
    iax.add_patch(MPoly([tip, right, notch, left], closed=True, facecolor="none", edgecolor=OUTLINE_C,
                        linewidth=OUTLINE_PT / scale, joinstyle="miter", zorder=3))
    iax.plot([tip[0], notch[0]], [tip[1], notch[1]], color=OUTLINE_C, linewidth=0.35 / scale, zorder=3)
    return iax
