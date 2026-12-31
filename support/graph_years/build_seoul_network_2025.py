"""2025년 서울 도로망 그래프(평일 낮 11~13시, normal=30% 속도) 생성: 월별 24개 -> 시간별 연평균 -> 낮 평균.

- 도로망 처리와 속도 결합은 build_seoul_network_years.py, 평균은 average_monthly_graphs.py와
  average_timeperiods.py의 함수를 그대로 사용(최종 분석이 읽는 week_낮_normal만 생성)
- 속도 원본은 열 이름이 영문 코드인 viewt_percentile_speed_nationwide 파일(spped_30th = 30% 주행속도)
- 사용법: python build_seoul_network_2025.py <연도> <출력 폴더>
  검증: 2024를 다른 폴더에 만들어 기존 최종 그래프와 비교
"""
import glob
import os
import sys
from multiprocessing import Pool

import geopandas as gpd
import networkx as nx
import osmnx as ox
import pandas as pd

import average_monthly_graphs as AM
import average_timeperiods as AT

HERE = os.path.dirname(os.path.abspath(__file__))
SPEED_DIR = f"{HERE}/../viewt_outputs/viewt_percentile_speed_nationwide"
RANK_DEFAULT = {"101": 100, "102": 80, "103": 50, "104": 50, "105": 50, "106": 50, "107": 50, "108": 40}
HOURS = ["11", "12"]
YEAR, OUT = int(sys.argv[1]), os.path.abspath(sys.argv[2])
MONTHLY, HOURLY, PERIOD = f"{OUT}/서울_연도별", f"{OUT}/서울_연도별_월평균", f"{OUT}/서울_연도별_시간대통합"


def load_network():
    d = f"{HERE}/network_raw/{YEAR}"
    nodes = gpd.read_file(glob.glob(f"{d}/*node*.shp")[0], encoding="cp949")
    links = gpd.read_file(glob.glob(f"{d}/*link*.shp")[0], encoding="cp949")
    assert nodes.crs is not None and links.crs is not None, "좌표계 인식 실패"
    nodes["node_id"] = nodes["node_id"].astype(int).astype(str)
    nodes["node_type"] = nodes["node_type"].astype(int).astype(str)
    nodes["y"], nodes["x"] = nodes.geometry.y, nodes.geometry.x
    nodes = nodes[["node_id", "node_type", "geometry", "x", "y"]].set_index("node_id")

    two = links["oneway"] == 0
    cols = ["max_speed", "road_name", "road_rank", "link_type", "geometry"]

    def part(mask, p):
        return links.loc[mask, [f"{p}_v_link", f"{p}_f_node", f"{p}_t_node"] + cols].rename(
            columns={f"{p}_v_link": "link_id", f"{p}_f_node": "f_node", f"{p}_t_node": "t_node"})

    back = part(two, "dw")
    back["geometry"] = back["geometry"].apply(lambda g: g.reverse())
    e = gpd.GeoDataFrame(pd.concat([part(two, "up"), back, part(~two, "up")], ignore_index=True),
                         geometry="geometry", crs=links.crs)
    e["length"] = e.geometry.length
    for c in ["link_id", "f_node", "t_node", "road_rank", "link_type"]:
        e[c] = e[c].astype(int).astype(str)
    e["max_speed"] = e["max_speed"].astype(int)
    return nodes, e


def build_month(month):
    s = pd.read_csv(f"{SPEED_DIR}/{YEAR % 100}{month:02d}_seoul_week_percentileSpeed.csv", encoding="utf-8-sig",
                    usecols=["v_link_id", "peak_time", "spped_30th"], dtype={"v_link_id": str, "peak_time": str})
    msg = []
    for h in HOURS:
        sp = s[s["peak_time"] == h].groupby("v_link_id")["spped_30th"].mean().rename("speed")
        e = EDGES.merge(sp, left_on="link_id", right_index=True, how="left")
        miss = e["speed"].isna() | (e["speed"] == 0)
        e.loc[miss, "speed"] = e.loc[miss, "road_rank"].map(RANK_DEFAULT)
        e["speed"] = e["speed"].fillna(50)
        e["travel_time"] = e["length"] / (e["speed"] * 1000 / 3600)
        e = e.rename(columns={"f_node": "u", "t_node": "v"})
        e["key"] = 0
        e = e[e["u"].isin(NODES.index) & e["v"].isin(NODES.index)].set_index(["u", "v", "key"])
        G = ox.graph_from_gdfs(NODES, e)
        G = G.subgraph(max(nx.strongly_connected_components(G), key=len)).copy()
        ox.save_graphml(G, f"{MONTHLY}/{YEAR}/seoul_{YEAR}{month:02d}_week_{h}시_normal.graphml")
        msg.append(f"{YEAR}-{month:02d} {h}시 노드 {len(G):,} 엣지 {G.number_of_edges():,} 속도 결측 {miss.mean():.2%}")
    return msg


def hourly(h):
    return AM.average_combo(YEAR, "week", h, "normal")


if __name__ == "__main__":
    os.makedirs(f"{MONTHLY}/{YEAR}", exist_ok=True)
    NODES, EDGES = load_network()
    print(f"노드 {len(NODES):,} 엣지(양방향) {len(EDGES):,}", flush=True)
    with Pool(6) as p:
        for m in p.imap(build_month, range(1, 13)):
            print("\n".join(m), flush=True)
    AM.SRC_BASE, AM.OUT_BASE, AT.SRC_BASE, AT.OUT_BASE = MONTHLY, HOURLY, HOURLY, PERIOD
    with Pool(2) as p:
        print(p.map(hourly, HOURS), flush=True)
    print(AT.average_combo(YEAR, "week", "낮", HOURS, "normal"), flush=True)
