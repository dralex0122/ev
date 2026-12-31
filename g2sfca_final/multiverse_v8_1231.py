"""2026-12-31: multiverse_1231의 모든 조합을 v8과 운수회사·공공 차고지 판단 변형으로 다시 계산"""
import os
from multiprocessing import Pool
import numpy as np, pandas as pd
import multiverse_1231 as M
R = M.raw[(M.raw.limitYn != "Y") & (M.raw.delYn != "Y")]; V8 = pd.read_csv(f"{M.C.BASE}/inbound_final_v8/공급_최종.csv", dtype=M.S).set_index("station_id"); L = M.LOAD25.set_index("station_id")
YC = [f"n{y}" for y in M.YS]
def add(d, ids):
    d = d.copy()
    for s in ids: d.loc[s, ["lng", "lat"]] = L.loc[s, ["lng", "lat"]].astype(float); d.loc[s, YC] = [int((R[R.statId == s].y <= y).sum()) for y in M.YS]; assert d.loc[s, "n2025"] > 0, s
    return d
def cut(d, ids): d = d.copy(); d.loc[ids, YC] = 0; return d
SW = ["SE000016"]; GOV = ["HE240180", "HY000353"]; OPEN = ["EV001807", "EV006265", "EV006281", "CV001105", "CV001321", "CV001550"]; OFF = ["CO000019", "LU000186", "LU000638"]; TAXI = ["GS000140", "ST113202", "ST115311", "ST116211", "ST117118", "ST117407", "ST601050"]
T = {"v8": V8, "v8+송월동": add(V8, SW), "v8+공공·개방·제한해제": add(V8, SW + GOV + OPEN + OFF), "v8 택시회사 모두 뺌": cut(V8, TAXI)}
A = pd.concat(T.values()); A = A[~A.index.duplicated()]
M.SID = A.index.values; M.SXY = np.column_stack(M.tf.transform(A.lng.values, A.lat.values)); M.SUP = {v: 0 for v in T}
M.E = {v: {y: t[f"n{y}"].reindex(A.index).fillna(0).values for y in M.YS} for v, t in T.items()}
for k, v in M.E.items(): print(k, {y: (int((v[y] > 0).sum()), int(v[y].sum())) for y in M.YS}, flush=True)
with Pool(5) as p: P = p.map(M.G.prep, M.YS, chunksize=1)
J = [(y, f, e, v[f], xy) for y, e, v, _, xy in P for f in ("default", "rank", "own")]; J.sort(key=lambda j: j[0] != 2024)
with Pool(8) as p: R = p.map(M.job, J, chunksize=1)
K = ["방향", "분", "도로망", "속도결측", "인구", "거리함수", "공급", "year"]
pd.DataFrame(sum([r[0] for r in R], []), columns=K + ["k", "기준", "도심Hot", "서남Hot", "전체Hot", "도심Cold"]).to_parquet(f"{M.C.CACHE}/mv8_gi.parquet")
pd.DataFrame(sum([r[1] for r in R], []), columns=K + ["가중", "gini", "palma"]).to_parquet(f"{M.C.CACHE}/mv8_ineq.parquet"); print("완료")
