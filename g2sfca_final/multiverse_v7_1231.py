"""2026-12-31: multiverse_1231의 모든 조합을 최종 공급 v7a·v7b·v7c로 다시 계산. 출력: NAS output/five_year_2026-12-29/multiverse_v7/"""
import os
from multiprocessing import Pool
import numpy as np, pandas as pd
import multiverse_1231 as M
O = f"{M.C.BASE}/multiverse_v7"; os.makedirs(O, exist_ok=True)
T = {v: pd.read_csv(f"{M.C.BASE}/inbound_final_{v}/공급_최종.csv", dtype=M.S).set_index("station_id") for v in ("v7a", "v7b", "v7c")}
A = pd.concat(T.values()); A = A[~A.index.duplicated()]
M.SID = A.index.values; M.SXY = np.column_stack(M.tf.transform(A.lng.values, A.lat.values)); M.SUP = {v: 0 for v in T}
M.E = {v: {y: t[f"n{y}"].reindex(A.index).fillna(0).values for y in M.YS} for v, t in T.items()}
for k, v in M.E.items(): print(k, {y: (int((v[y] > 0).sum()), int(v[y].sum())) for y in M.YS}, flush=True)
with Pool(5) as p: P = p.map(M.G.prep, M.YS, chunksize=1)
J = [(y, f, e, v[f], xy) for y, e, v, _, xy in P for f in ("default", "rank", "own")]; J.sort(key=lambda j: j[0] != 2024)
with Pool(8) as p: R = p.map(M.job, J, chunksize=1)
K = ["방향", "분", "도로망", "속도결측", "인구", "거리함수", "공급", "year"]
pd.DataFrame(sum([r[0] for r in R], []), columns=K + ["k", "기준", "도심Hot", "서남Hot", "전체Hot", "도심Cold"]).to_parquet(f"{M.C.CACHE}/mv7_gi.parquet")
pd.DataFrame(sum([r[1] for r in R], []), columns=K + ["가중", "gini", "palma"]).to_parquet(f"{M.C.CACHE}/mv7_ineq.parquet"); print("완료")
