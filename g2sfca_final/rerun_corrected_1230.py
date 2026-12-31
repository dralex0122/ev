"""2026-12-30: 면담자료 본문 수치를 최종 공급(좌표 20곳 수정, 6곳 제외)으로 다시 계산. 기존 스크립트를 그대로 쓰고 입력만 바꿈.
실행: python rerun_corrected_1230.py prep | cross | why_flat_2025 | demand_shift_check | speed_gap_fill_check | speed_2023_source_check
출력: NAS output/five_year_2026-12-29/corrected_final/ 아래(기존 결과는 읽기만 함)"""
import os, runpy, sys
from multiprocessing import Pool
import pandas as pd
import five_year_2021_2025 as F
what = sys.argv[1]; sys.argv = [what]
CACHE = os.path.expanduser("~/.cache/ev_corrected_1230"); os.makedirs(CACHE, exist_ok=True)
C = f"{F.NAS}/output/chargers_2025"; S = {"station_id": str}
FX = pd.read_csv(f"{C}/충전소_좌표수정_20261229.csv", dtype=S).set_index("station_id")
DROP = set(pd.read_csv(f"{C}/충전소_추가제외_20261229.csv", dtype=S).station_id)
BASE, FIN = F.OUT, f"{F.OUT}/corrected_final"
_load, _od = F.R.load_stations, F.read_od


def fix(d):
    d = d.copy(); m = d.station_id.isin(FX.index)
    for c in ("lng", "lat"):
        if c in d: d.loc[m, c] = d.loc[m, "station_id"].map(FX[f"{c}_new"])
    return d


def od(net):
    fp = f"{F.GAUSSIAN_OD_DIR}/od_{net}_week_낮_normal.csv" if net == 2023 else f"{BASE}/od_stations2025_net{net}.csv"
    t = _od(fp); n = pd.read_pickle(f"{CACHE}/reach_{net}.pkl")
    return pd.concat([t[~t.station_id.isin(FX.index)], n], ignore_index=True)


def effs():
    from recompute_exclude_nonpublic import CAND_FP
    apt = pd.read_csv(F.APT_FP, dtype=S); k = pd.read_csv(CAND_FP, dtype=S); f = pd.read_csv(F.FLAGS25, dtype=S)
    ex = set(apt[apt.is_apt_v3].station_id) | set(k[k.final_label == "제외"].station_id); E = {}
    for y in F.YEARS:
        q = f[f.is_effective] if y == 2025 else F.R.load_stations(y)
        if y < 2025: q = q[~q.station_id.isin(ex) & q.is_open & (q.UseLimitation != "Y")]
        E[y] = dict(zip(q.station_id, q.fast_count))
    return E


if __name__ == "__main__":
    if what == "prep":
        import fix_station_coords_1229 as X
        with Pool(3) as p:
            for net, r in p.imap(X.reach, [2023, 2024, 2025]): r["new"].to_pickle(f"{CACHE}/reach_{net}.pkl")
        f = fix(pd.read_csv(F.FLAGS25, dtype=S)); f.loc[f.station_id.isin(DROP), "is_effective"] = False
        f.to_csv(f"{CACHE}/flags25.csv", index=False, encoding="utf-8-sig"); print("prep 완료"); sys.exit()
    F.R.load_stations = lambda y: (lambda d: fix(d[~d.station_id.isin(DROP)]))(_load(y))
    F.FLAGS25 = f"{CACHE}/flags25.csv"; F.OUT = FIN
    F.read_od = lambda fp: od(2024) if fp.endswith("od_stations2025_net2024.csv") else _od(fp)
    E = effs(); n = {y: (len(e), int(sum(e.values()))) for y, e in E.items()}; print("[검산] 충전소·충전기", n, flush=True)
    iq = pd.read_csv(f"{FIN}/불평등_수정전후.csv").set_index(["version", "year"])
    assert all(n[y] == (iq.loc[("base", y), "stations"], iq.loc[("base", y), "chargers"]) for y in F.YEARS)
    if what == "cross":
        from inequality_gini_palma import weighted_gini
        d = F.demand_all(); rows = []
        for net in (2023, 2024, 2025):
            t = od(net)
            for y in F.YEARS:
                if net == 2023 and y > 2023: continue        # 2023년 이동시간에는 이후 충전소가 없음
                w = d[d.year == y].set_index("집계구코드")["낮_avg"].astype(float)
                s = F.R.g2sfca(E[y], w.to_dict(), t[t.station_id.isin(E[y])]).reindex(w.index).fillna(0)
                rows.append({"net": net, "year": y, "missing": len(set(E[y]) - set(t.station_id)), "gini": weighted_gini(s.values, w.values)})
                ref = iq.gini_new.get(("fixed24", y)) if net == 2024 else iq.gini_new.get(("base", y)) if net == y else None
                if ref is not None: print("[검산]", net, y, "차이 %.1e" % abs(rows[-1]["gini"] - ref), flush=True)
        r = pd.DataFrame(rows); r.to_csv(f"{FIN}/불평등_도로망고정_교차표.csv", index=False, encoding="utf-8-sig")
        print(r.round(4).to_string(index=False))
    else:
        runpy.run_path(f"{os.path.dirname(os.path.abspath(__file__))}/{what}.py", run_name="__main__")
