"""2026-12-31: 충전소 자료 오류를 모두 고친 최종판(면담자료 v7). 이동 방향은 집계구 -> 충전소.
v5(inbound_final) 대비: 충전기별 설치연도, 운영시간 오독 2곳, 관계자·거주자 전용과 정비용·버스전용 제외, 이중 등록 제외, 50m 규칙으로 빠진 공영주차장 등 74곳 포함.
v6 대비: 둔촌주공(BNBN0904)은 강동중앙도서관·동주민센터 충전소로 확인되어 포함, 창동상계17단지 2곳은 아파트 단지라 제외.
v7a: v7 + 2,051곳 전수 검토에서 찾은 것(되살림 24곳, 제외 4곳, 판단 항목) / v7b: v7a + 7월 15일 이후 등록돼 우리 목록에 없던 일반 급속(2025년 이전 설치) / v7c: v7b + 테슬라(민감도)
v8: v7b를 모두 충전기 단위 원자료(급속·이용제한 없음·삭제 안 됨, 충전기별 설치연도)로 다시 셈. 완속 연도가 쓰인 곳, 이중 등록(한전 지사 6·이마트 2·갤러리아), 섞인 제한 충전기를 바로잡음
v9: v8 + 번호가 바뀐 충전소를 새 번호의 대수·연도로(동작구청 12대, 장교빌딩 2022, 농심 2023, 서울대75동 제한 전환), 국민대 앞 이중 등록 제거, 아파트로 잘못 빠진 업무시설 3곳 포함. 실시간 기록으로 따로 쓰인 것이 확인된 쌍(이수·장영당길·구룡산)은 유지
v10: v9 + 테슬라 슈퍼차저 중 콤보 겸용(타입 10)만, 타사 차량에 개방된 2023년부터 포함
v11: v10 + 이용 제한이 풀린 3곳 포함, 안내문이 입주민·정기등록 차량 전용인 2곳 제외
실행: EV_SET=a|b|c|8|9|10|11 python rerun_final_1231.py supply | od | score | cross | check | why_flat_2025 | demand_shift_check | speed_gap_fill_check | speed_2023_source_check
출력: NAS output/five_year_2026-12-29/inbound_final_v7{a,b,c}/ (기존 결과는 읽기만 함)"""
import os, runpy, sys
what = sys.argv[1]; sys.argv = [what, "lib"] if what != "supply" else ["x", "lib"]
from multiprocessing import Pool
import numpy as np, pandas as pd
import rerun_inbound_1231 as I
F, C = I.F, I.C; S = {"station_id": str}
V = {"a": "v7a", "b": "v7b", "c": "v7c", "8": "v8", "9": "v9", "10": "v10", "11": "v11"}[os.environ["EV_SET"]]
FIN = f"{C.BASE}/inbound_final_{V}"; os.makedirs(f"{FIN}/od", exist_ok=True); FP = f"{FIN}/공급_최종.csv"
SERVICE = {"HE001020", "HE001021"}                 # 기아 서비스센터: '정비용 고객사용 불가' 충전기만 뺌
OUT_ = {"CRCR0033": "버스전용", "PC000260": "공동주택(크라운타워팰리스)"}
APT_MISS = {"IN120044", "PIS00050"}                 # 창동상계17단지(1709·1710동 앞)
BACK = set("ME19A151 BNBN0890 BNBN0599 SE000054 SE000055 SE000069 SE000163 ST112605 ST600100 ST600507 EP020103 PC001262 CV003731 HRA00036 JA110020 JA110022 NT100477 PK000114 PC001220 ST116505 PC000186 OB000047 EV008984 ST117407".split())
OUT2 = {**dict.fromkeys(("PEEBS009", "PEEBS010"), "버스전용(타입 11)"), **dict.fromkeys(("IN120074", "IN120109"), "삭제 후 PIS00062·PIS00092로 재등록"), **dict.fromkeys(("CV001282", "CV001291", "CV001359", "CV001360", "EV010099"), "택시회사 차고지"), "SOEM0004": "충전 기록 없음(언틸포에이엠)", "JA110177": "거주자 전용(시그니엘 레지던스)"}
NEW_X = {**dict.fromkeys(("BNBN0092", "MX000019", "PIS00010", "PIS00031", "PIS00045"), "이미 다른 번호로 있음"), "PI204022": "직원전용", "EV012384": "택시회사", "EV013028": "아파트", "PI204136": "아파트", "KP003057": "주소·좌표 불일치"}

DUP8 = {"KP000011": "KP008118", "KP000012": "KP005805", "KP000013": "KP008116", "KP000014": "KP008119", "KP000015": "KP008113", "KP000141": "KP008117", "IN120092": "PIS00083", "IN120093": "PIS00084"}   # 급속이 다른 번호로 등록됨(완속만 남거나 삭제)
LESS = {"KP002947", "KP003849", "KP004628", "PI645471"}   # 7월 이후 일부 철거된 것으로 보임: 7월 수 유지

REN9 = {"NX000025": ("MX000008", 1), "HW000011": ("PL031137", 2), "HW000012": ("PL031137", 2), "IM000139": ("PIIMK040", 1), "KE001185": ("ST001185", 1)}   # 옛 번호: (새 번호, 나눌 수)
OFFICE9 = ["BNAG3302", "BNBN0382", "PC001221"]   # 지식산업센터 2곳, 강동아이파크더리버 업무동

LIFT11 = ["CO000019", "LU000186", "LU000638"]   # 7월 뒤 이용 제한이 풀림: 한전KDN, KM타워, 웰컴저축은행
TEXT11 = ["SE000163", "CV003963"]   # 안내문: 입주민 전용, 정기등록·교육 차량만


def recount(n):
    """7월 목록의 충전소 단위 값을 쓰지 않고 충전기별로 다시 셈. 지금 목록에 급속이 없는 곳은 7월 값 유지"""
    import multiverse_1231 as M
    q = M.raw[(M.raw.limitYn != "Y") & (M.raw.delYn != "Y")]; c = pd.DataFrame({y: q[q.y <= y].groupby("statId").size() for y in F.YEARS}).fillna(0).astype(int)
    for a, b in DUP8.items(): assert n.loc[b, 2025] > 0 and n.loc[a, 2025] > 0, (a, b)
    m = n.copy(); m.loc[list(DUP8)] = 0; k = m.index[(m[2025] > 0) & m.index.isin(c.index) & ~m.index.isin(LESS)]; m.loc[k] = c.loc[k]; return m


def extra():
    """7월 목록에 없던 충전소. 연도별 수는 충전기별 설치연도로 셈"""
    a = pd.read_pickle(f"{C.CACHE}/missing_new_g.pkl"); a = a[a.그룹.isin(["일반"] + (["테슬라"] if V in ("v7c", "v10", "v11") else [])) & ~a.index.isin(NEW_X)]; 
    if V in ("v10", "v11"):
        import multiverse_1231 as M
        t10 = set(M.raw.statId[M.raw.chgerType == "10"]); a = a[(a.그룹 != "테슬라") | a.index.isin(t10)]
    return a if V != "v7a" else a.iloc[:0]


def supply():
    import multiverse_1231 as M
    n = pd.DataFrame({y: M.E["5 모두(3+4)"][y] for y in F.YEARS}, index=M.SID).astype(int); v5 = pd.DataFrame({y: pd.Series(I.E[y]).reindex(M.SID).fillna(0) for y in F.YEARS}).astype(int)
    for s in SERVICE:
        q = M.raw[(M.raw.statId == s) & (M.raw.limitYn == "N")]; n.loc[s] = [int((q.y <= y).sum()) for y in F.YEARS]
    n.loc[list(OUT_) + list(APT_MISS)] = 0; b = "BNBN0904"; n.loc[b] = v5.loc[b]; assert n.loc[b, 2025] == 10 and v5.loc[list(APT_MISS), 2025].sum() == 2
    cnt = lambda s: [int(M.CNT[y].get(s, 0)) for y in F.YEARS]
    for s in BACK:
        assert n.loc[s].sum() == 0, s; n.loc[s] = np.minimum(cnt(s), int(M.F25CNT[s])) if s in M.CNT[2025].index else [int(dict(zip(q.station_id, q.fast_count)).get(s, 0)) for q in map(F.R.load_stations, F.YEARS)]; assert n.loc[s, 2025] > 0, s
    assert (n.loc[list(OUT2), 2025] > 0).all(), n.loc[list(OUT2)]; n.loc[list(OUT2)] = 0; assert n.loc["ST601467"].sum() == 0 and (n.loc[["PIS00062", "PIS00092"], 2025] > 0).all(), n.loc[["ST601467", "PIS00062", "PIS00092"]]
    x = extra(); assert not x.index.isin(n.index).any(); n = pd.concat([n, pd.DataFrame([cnt(s) for s in x.index], index=x.index, columns=n.columns, dtype=int)]); v5 = v5.reindex(n.index).fillna(0).astype(int)
    if V in ("v8", "v9", "v10", "v11"):
        o = n; n = recount(o)
        if V in ("v9", "v10", "v11"):
            q = M.raw[(M.raw.limitYn != "Y") & (M.raw.delYn != "Y")]
            for a, (b, k) in REN9.items(): t = [int(((q.statId == b) & (q.y <= y)).sum()) for y in F.YEARS]; assert n.loc[a, 2025] > 0 and t[-1] % k == 0, (a, t); n.loc[a] = [i // k for i in t]
            for a in OFFICE9: assert n.loc[a].sum() == 0, a; n.loc[a] = [int(((q.statId == a) & (q.y <= y)).sum()) for y in F.YEARS]; assert n.loc[a, 2025] > 0, a
            assert n.loc["BNBN0205", 2025] == 2 and n.loc["BNAI4405", 2025] == 2; n.loc["BNAI4405"] = 0
        if V in ("v10", "v11"):
            te = x.index[x.그룹 == "테슬라"]; n.loc[te, [2021, 2022]] = 0; assert len(te) == 23 and n.loc[te, 2025].sum() == 151, (len(te), n.loc[te, 2025].sum())
        if V == "v11":
            for a in LIFT11: assert n.loc[a].sum() == 0, a; n.loc[a] = [int(((q.statId == a) & (q.y <= y)).sum()) for y in F.YEARS]; assert n.loc[a, 2025] > 0, a
            assert (n.loc[TEXT11, 2025] == 1).all(); n.loc[TEXT11] = 0
        z = (o != n).any(axis=1); print("충전기 단위로 다시 세어 바뀐 곳", int(z.sum())); print(pd.DataFrame({"이전": o[z].values.tolist(), "새": n[z].values.tolist()}, index=o.index[z]).to_string())
    assert (n.diff(axis=1).iloc[:, 1:] >= 0).all().all(), "연도가 갈수록 줄어드는 충전소 있음"
    why = pd.Series("", index=n.index)
    def tag(ids, t):
        for s in ids:
            if s in why.index and (n.loc[s] != v5.loc[s]).any(): why[s] += (" / " if why[s] else "") + t
    tag(M.MULTI, "충전기별 설치연도"); tag({M.HD}, "운영시간 오독으로 제외했던 곳 포함"); tag(M.CLOSED, "비개방"); tag(M.RESTRICT, "관계자·거주자 외 이용 불가")
    tag(M.DUP - {"BNBN0904"}, "이중 등록 의심"); tag(M.APT50, "50m 규칙으로 빠진 공영주차장 등 포함"); tag(SERVICE, "정비용 충전기 제외"); tag(OUT_, "버스전용"); tag(APT_MISS, "아파트 단지(창동상계17단지)")
    if V in ("v8", "v9", "v10", "v11"): tag(z.index[z], "충전기 단위로 다시 셈")
    if V in ("v10", "v11"): tag(te, "테슬라 개방형(2023년부터)")
    tag(BACK, "전수 검토에서 되살림"); tag(x.index, "7월 목록 이후 등록"); [tag([s], t) for s, t in OUT2.items()]
    d = M.LOAD25.set_index("station_id")[["address", "lng", "lat"]].assign(name=M.f25.name); d = pd.concat([d, pd.DataFrame({"address": x.ad, "lng": x.lng.astype(float), "lat": x.lat.astype(float), "name": x.nm})]); d.index.name = "station_id"; d = d.join(n.add_prefix("n")).join(v5.add_prefix("v5_")).assign(변경사유=why)
    d = d[(n.sum(axis=1) + v5.sum(axis=1)) > 0]; ch = (n.loc[d.index] != v5.loc[d.index]).any(axis=1); assert (d.변경사유[ch] != "").all(), d[ch & (d.변경사유 == "")]
    d.reset_index().to_csv(FP, index=False, encoding="utf-8-sig"); d[ch].reset_index().to_csv(f"{FIN}/공급_변경목록.csv", index=False, encoding="utf-8-sig")
    print("바뀐 충전소", int(ch.sum())); print(d[ch].groupby("변경사유").agg(곳=("n2025", "size"), v5_2025=("v5_2025", "sum"), 새_2025=("n2025", "sum")).to_string())
    print({y: (int((n[y] > 0).sum()), int(n[y].sum())) for y in F.YEARS})
    a = pd.read_csv(F.APT_FP, dtype=S); print("아파트 표시 풀림", int((a.station_id.isin(n.index[n[2025] > 0]) & a.is_apt_v3).sum())); a.loc[a.station_id.isin(n.index[n[2025] > 0]), "is_apt_v3"] = False; a.to_csv(f"{C.CACHE}/apt_{V}.csv", index=False)
    f = pd.read_csv(F.FLAGS25, dtype=S); f = pd.concat([f, pd.DataFrame({"station_id": x.index, "name": x.nm.values, "address": x.ad.values, "fast_count": x.n.values, "lng": x.lng.astype(float).values, "lat": x.lat.astype(float).values, "is_new_2025": False, "is_apt": False, "is_limit": False, "is_nonpublic_kw": False, "UseLimitation": "N", "is_open": True})], ignore_index=True); k = f.station_id.map(n[2025]).fillna(0); f["is_effective"] = k > 0; f.loc[k > 0, "fast_count"] = k[k > 0].astype(int); f.to_csv(f"{C.CACHE}/flags25_{V}.csv", index=False, encoding="utf-8-sig")
    assert f.is_effective.sum() == (n[2025] > 0).sum()


def patch():
    d = pd.read_csv(FP, dtype=S); I.E = {y: dict(zip(d.station_id[d[f"n{y}"] > 0], d[f"n{y}"][d[f"n{y}"] > 0])) for y in F.YEARS}
    base = I.F.R.load_stations(2025).set_index("station_id"); m = d.set_index("station_id")[["name", "address", "lng", "lat"]]; base = pd.concat([base, m[~m.index.isin(base.index)]])
    def load(y):
        q = base.loc[list(I.E[y])].copy(); q["fast_count"] = pd.Series(I.E[y]); q["is_open"] = True; q["UseLimitation"] = "N"; return q.reset_index()
    F.R.load_stations = load; F.FLAGS25 = f"{C.CACHE}/flags25_{V}.csv"; F.APT_FP = f"{C.CACHE}/apt_{V}.csv"; I.CORR, I.FIN = f"{C.BASE}/inbound_final", FIN


def chk1(y):
    """그래프·점수·Gi*·불평등을 다른 코드(scipy 행렬, 직접 쓴 식)로 다시 계산"""
    import multiverse_1231 as M
    net, e, v, _, xy = M.G.prep(y); ids = list(xy); pos = {n: i for i, n in enumerate(ids)}; T = M.cKDTree(list(xy.values())); d = pd.read_csv(FP, dtype=S); d = d[d[f"n{y}"] > 0]
    js, io = T.query(np.column_stack(M.tf.transform(d.lng.values, d.lat.values)))[1], T.query(M.OXY)[1]
    A = M.csr_matrix((e.L.values / (v["default"].values * 1000 / 3600), (e.u.map(pos).values, e.v.map(pos).values)), shape=(len(ids),) * 2); uj, inv = np.unique(js, return_inverse=True)
    q = M.dijkstra(A.T.tocsr(), indices=uj, limit=900)[:, io][inv] / 900; f = np.where(q <= 1, (np.exp(-q * q / 2) - np.exp(-.5)) / (1 - np.exp(-.5)), 0); w = M.W[y]; dn = f @ w
    s = d[f"n{y}"].values.astype(float); a = np.divide(s, dn, out=np.zeros(len(s)), where=dn > 0) @ f; g, p = M.ineq(a, w)
    L = pd.read_csv(f"{FIN}/집계구별_점수_분류.csv", dtype={"oa_code": str}); L = L[(L.version == "base") & (L.year == y)].set_index("oa_code").reindex(M.CODE); r = pd.read_csv(f"{FIN}/불평등_수정전후.csv").set_index(["version", "year"]).loc[("base", y)]
    h = {z[1]: z[2:5] for z in M.gi(a) if z[0] == 20}; o = {m: tuple(int(((L[m] == "Hot Spot").values & k).sum()) for k in (M.DT, M.SW, np.ones(len(L), bool))) for m in ("p05", "fdr01", "p001")}
    return f"{y}: 점수 최대차/평균 {np.abs(a - L.score.values).max() / a.mean():.1e} 지니차 {g - r.gini_new:.1e} Palma차 {p - r.palma_new:.1e} | Hot 수(다시 계산/저장) " + str({m: (tuple(map(int, h[m])), o[m]) for m in o})


if __name__ == "__main__":
    if what == "supply": supply(); sys.exit()
    patch(); print("[검산] 공급", {y: (len(e), int(sum(e.values()))) for y, e in I.E.items()}, flush=True)
    if what in ("od", "check"):
        with Pool(5) as p: print("\n".join(p.map(I.od if what == "od" else chk1, F.YEARS, chunksize=1)))
    elif what in ("score", "cross"): {"score": I.score, "cross": I.cross}[what]()
    else:
        F.OUT = FIN; F.read_od = lambda fp: I.OD(2024) if fp.endswith("od_stations2025_net2024.csv") else C._od(fp)
        runpy.run_path(f"{os.path.dirname(os.path.abspath(__file__))}/{what}.py", run_name="__main__")
