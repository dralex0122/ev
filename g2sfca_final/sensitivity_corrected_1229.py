"""2026-12-29: 좌표 수정·6곳 제외 반영 결과(corrected_final)로 민감도 재확인.
 1) Gi* 이웃 수 k=10·15·20·25·30 x 유의성 기준 3가지 x 도로망 2가지 x 5개년
 2) 지니계수·Palma 비: 낮인구 가중 / 비가중(집계구 단위), 0점 집계구 비율
새 분석 입력은 없음(점수 csv와 낮인구만 읽음). 출력: NAS output/five_year_2026-12-29/corrected_final/sensitivity/"""
import os
from multiprocessing import Pool
import five_year_2021_2025 as F
import esda, libpysal, numpy as np, pandas as pd
from scipy.stats import norm, false_discovery_control
from inequality_gini_palma import weighted_gini, weighted_share
from rerun_gistar95 import boundary

D = f"{F.OUT}/{os.environ.get('EV_FINAL', 'corrected_final')}"; OUT = f"{D}/sensitivity"
SIG = {"p05": lambda p: p < .05, "fdr01": lambda p: false_discovery_control(p) < .01, "p001": lambda p: p < .001}


def one(k):
    w = libpysal.weights.KNN.from_array(PTS, k=k); r = {}
    for key, s in S.items():
        z = esda.getisord.G_Local(s, w, transform="B", star=True, permutations=0).Zs; p = 2 * norm.sf(np.abs(z))
        for m, fn in SIG.items():
            ok = fn(p); r[key + (m,)] = np.where(ok & (z > 0), "Hot Spot", np.where(ok & (z < 0), "Cold Spot", "Not Sig"))
    return k, r


t = pd.read_csv(f"{D}/집계구별_점수_분류.csv", dtype={"oa_code": str})
g = boundary(); code = g.TOT_REG_CD.values
PTS = np.array([[c.x, c.y] for c in g.geometry.centroid])
B = {key: x.set_index("oa_code").reindex(code) for key, x in t.groupby(["version", "year"])}
S = {key: x.score.values for key, x in B.items()}

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    with Pool(5) as p: C = dict(p.map(one, (10, 15, 20, 25, 30), chunksize=1))
    print("[검산] k=20이 저장된 분류와 다른 칸:", sum((C[20][key + (m,)] != B[key][m].values).sum() for key in B for m in SIG))
    x0 = B[("base", 2021)]; dt = x0.gu.isin(["종로구", "중구"]).values; sw = (x0.region == "서남권").values
    rows = []
    for k, r in C.items():
        for (v, y, m), c in r.items():
            h, cd = c == "Hot Spot", c == "Cold Spot"
            rows.append({"k": k, "version": v, "method": m, "year": y, "hot": h.sum(), "cold": cd.sum(), "notsig_pct": (~h & ~cd).mean() * 100,
                         "downtown_hot": (h & dt).sum(), "downtown_cold": (cd & dt).sum(), "southwest_hot": (h & sw).sum(), "agree_k20_pct": (c == C[20][(v, y, m)]).mean() * 100})
    R = pd.DataFrame(rows); R.round(2).to_csv(f"{OUT}/이웃수_민감도_5개년.csv", index=False, encoding="utf-8-sig")
    pd.set_option("display.width", 220)
    for m in ("fdr01", "p05", "p001"):
        print(f"\n=== {m}\n", R[R.method == m].pivot(index=["version", "k"], columns="year", values=["downtown_hot", "southwest_hot", "hot", "cold"]).astype(int).to_string())
    print("\nk=20과 일치 % (최소)", R[R.k != 20].groupby(["method", "k"]).agree_k20_pct.min().round(1).to_dict())
    print(R[R.method == "fdr01"].pivot(index=["version", "k"], columns="year", values="notsig_pct").round(1).to_string())

    d = F.demand_all(); iq = []
    for (v, y), s in S.items():
        q = d[d.year == y].set_index("집계구코드")["낮_avg"].astype(float).reindex(code).fillna(0).values
        for n, w in (("낮인구 가중", q), ("비가중", np.ones(len(s)))):
            iq.append({"version": v, "year": y, "weight": n, "gini": weighted_gini(s, w), "palma": weighted_share(s, w, .9, 1) / weighted_share(s, w, 0, .4), "top10": weighted_share(s, w, .9, 1), "bottom40": weighted_share(s, w, 0, .4), "zero_pct": (s == 0).mean() * 100})
    iq = pd.DataFrame(iq); iq.round(5).to_csv(f"{OUT}/불평등_가중_비가중.csv", index=False, encoding="utf-8-sig")
    print(iq.round(4).sort_values(["version", "weight", "year"]).to_string(index=False))
