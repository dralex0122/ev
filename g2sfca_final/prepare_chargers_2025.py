"""
2025년 충전기를 2021~2024년 최종 기준과 같은 규칙으로 정리(5개년 시계열용).

1. 급속 선별: fast_count >= 1 (yearly_snapshots_fastonly와 동일)
2. 아파트 v3: 2024년 목록에 있는 충전소는 기존 판정을 그대로 쓰고, 2025년 신규분만 새로 판정
   신호 6개(이름·주소 '아파트', 브랜드명, 역지오코딩, note, 건축물대장 50m, 한국부동산원 단지명)
   -- 2026-08-18~19에 임시 스크립트로 만든 v3 규칙을 재구성한 것. 같은 규칙을 2024년 급속
      충전소에 적용해 기존 v3와 일치하는지 매번 확인함
3. 비공용 제외: UseLimitation=Y + 충전소명 키워드(기존 확정 목록 + 신규 후보 규칙 판정)
4. 평일 11-13시 운영 여부

기존 2021~2024 파일은 읽기만 하고, 결과는 모두 2025 이름의 새 파일로 저장.
"""
import json
import os
import time

import numpy as np
import pandas as pd
import requests
from pyproj import Transformer
from scipy.spatial import cKDTree

from g2sfca_final_supply import NAS, APT_FP, CHARGER_DIR_FASTONLY
from nonpublic_keyword_candidates import CANDIDATE_RE, judge
from recheck_uselimitation_week_day import load_stations

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BLDG_DIR = f"{REPO}/support/building_register"
SNAP_DIR = f"{NAS}/input/processed/yearly_snapshots"
REB_FP = f"{NAS}/input/raw/공동주택단지_식별정보/한국부동산원_공동주택 단지 식별정보_기본정보_20250918.csv"
REV24_FP = f"{BLDG_DIR}/seoul_chargers_2024_reverse_geocoded.csv"
BLDG_FP = f"{BLDG_DIR}/building_register_seoul_geocoded.csv"
CAND24_FP = f"{NAS}/output/recheck_2026-10-13/nonpublic_keyword_candidates.csv"

OUT_DIR = f"{NAS}/output/chargers_2025"
FAST25_FP = f"{CHARGER_DIR_FASTONLY}/metro7_ev_chargers_2025_fastonly.geojson"
APT25_FP = f"{NAS}/output/apt_charger_flags/seoul_chargers_2025_apt_v3_final.csv"
REV25_FP = f"{OUT_DIR}/seoul_chargers_2025_new_reverse_geocoded.csv"

BRANDS = ["아파트", "자이", "래미안", "푸르지오", "힐스테이트", "e편한세상", "이편한세상", "아이파크", "SK뷰",
          "롯데캐슬", "데시앙", "더샵", "위브", "센트레빌", "호반써밋", "호반베르디움", "e-편한세상", "쌍용예가",
          "코오롱하늘채", "금호어울림", "동부센트레빌", "우미린", "신동아파밀리에", "현대아이파크", "엘리시안",
          r"파크\d?자이"]
NOT_APT_WORDS = ["호텔", "백화점", "오피스텔", "비즈타워", "타워", "센터", "빌딩", "병원", "학교", "공원",
                 "주차장(공영", "공영주차장", "쇼핑몰", "마트", "전시장", "연구소", "박물관", "도서관", "터미널", "차고지"]
# 신규 후보 수기 판정(2026-12-27)
MANUAL_LABEL = {
    "PK000180": "제외",  # 메트로버스: 같은 주소의 같은 회사 충전소가 버스전용(UseLimitation=Y)
    "PK000182": "제외",  # 관악교통: 같은 주소의 같은 회사 충전소가 버스전용(UseLimitation=Y)
    "ME25A403": "유지",  # 김포공항 화물청사 주차장 2: '화물' 키워드 오탐, 공항 주차장(2026-10-13 고객전용주차장 유지와 같은 기준)
    "ME25A404": "유지",  # 김포공항 화물청사 주차장
}
SIGNALS = ["is_apt_keyword", "is_apt_brand", "is_apt_reverse", "is_apt_note", "is_apt_bldgreg", "is_apt_reb"]


def load_geojson(fp):
    with open(fp, encoding="utf-8") as f:
        return json.load(f)


def seoul_df(data):
    rows = []
    for feat in data["features"]:
        p = feat["properties"]
        if p.get("city") == "서울특별시":
            lon, lat = feat["geometry"]["coordinates"]
            rows.append({**{k: p.get(k) for k in ["station_id", "name", "address", "total_count", "fast_count",
                                                  "note", "year", "UseLimitation"]}, "lat": lat, "lon": lon})
    return pd.DataFrame(rows)


def reverse_geocode(session, sid, lon, lat):
    """VWorld 역지오코딩. 통신 실패는 '결과 없음(NOT_FOUND)'과 구분해 ERROR로 남김"""
    params = {"service": "address", "request": "getAddress", "version": "2.0", "crs": "epsg:4326",
              "point": f"{lon},{lat}", "format": "json", "type": "road", "simple": "false",
              "key": os.environ["VWORLD_API_KEY"]}
    try:
        r = session.get("https://api.vworld.kr/req/address", params=params, timeout=5).json()["response"]
    except Exception:
        return sid, "", "", "ERROR"
    if r.get("status") != "OK":
        return sid, "", "", r.get("status", "ERROR")
    x = r["result"][0] if isinstance(r["result"], list) else r["result"]
    return sid, x.get("text", ""), x.get("structure", {}).get("detail", ""), "OK"


def get_reverse(new):
    """순차 조회(실패 5회 연속이면 중단). 성공분을 저장하고, 다시 실행하면 남은 것만 조회"""
    done = {}
    if os.path.exists(REV25_FP):
        old = pd.read_csv(REV25_FP, dtype=str).fillna("")
        done = {r[0]: r for r in old.itertuples(index=False, name=None) if r[3] in ("OK", "NOT_FOUND")}
    fails = 0
    with requests.Session() as session:
        for rec in new[["station_id", "lon", "lat"]].itertuples(index=False, name=None):
            if rec[0] in done:
                continue
            res = reverse_geocode(session, *rec)
            fails = fails + 1 if res[3] == "ERROR" else 0
            if res[3] != "ERROR":
                done[rec[0]] = res
            if fails >= 5:  # 서버 장애로 보고 중단
                break
            time.sleep(0.12)
    rev = pd.DataFrame(list(done.values()), columns=["station_id", "road_text", "building_detail", "status"])
    rev.to_csv(REV25_FP, index=False, encoding="utf-8-sig")
    return rev


def classify_apt(df, rev):
    df = df.merge(rev[["station_id", "road_text", "building_detail"]], on="station_id", how="left")
    for c in ["name", "address", "note", "road_text", "building_detail"]:
        df[c] = df[c].fillna("").astype(str)
    df["is_apt_keyword"] = df.name.str.contains("아파트") | df.address.str.contains("아파트")
    df["is_apt_brand"] = df.name.str.contains("|".join(BRANDS))
    df["is_apt_reverse"] = df.road_text.str.contains("아파트") | df.building_detail.str.contains("아파트")
    df["is_apt_note"] = df.note.str.contains("입주민|입주자|거주자")

    b = pd.read_csv(BLDG_FP, usecols=["lon", "lat", "main_use"]).dropna(subset=["lon", "lat"])
    tf = Transformer.from_crs("EPSG:4326", "EPSG:5179", always_xy=True)
    tree = cKDTree(np.column_stack(tf.transform(b.lon.values, b.lat.values)))
    dist, idx = tree.query(np.column_stack(tf.transform(df.lon.values, df.lat.values)))
    df["is_apt_bldgreg"] = (dist <= 50) & (b.main_use.values[idx] == "공동주택")
    df["is_apt_v2"] = df[SIGNALS[:5]].any(axis=1)

    reb = pd.read_csv(REB_FP, encoding="utf-8-sig", low_memory=False)
    reb = reb[reb.주소.str.startswith("서울", na=False) & (reb.단지종류 == 1)]
    names = set()
    for c in ["단지명_공시가격", "단지명_건축물대장", "단지명_도로명주소"]:
        names |= set(reb[c].dropna().unique())
    # 짧은 이름·행정동 이름 오탐 방지(v3 최종 규칙)
    names = sorted((n for n in names if len(n) >= 4 and not n.endswith(("동", "가", "리", "읍", "면"))), key=lambda n: (-len(n), n))
    text = df.name + " " + df.building_detail
    df["matched_reb_name"] = text.apply(lambda t: next((n for n in names if n in t), None))
    conflict = df.name.apply(lambda n: any(w in n for w in NOT_APT_WORDS))
    df["is_apt_reb"] = df.matched_reb_name.notna() & ~conflict
    df["is_apt_v3"] = df.is_apt_v2 | df.is_apt_reb
    return df


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    pd.set_option("display.width", 250, "display.max_rows", 500, "display.max_colwidth", 45)

    # 1. 급속 선별
    raw = load_geojson(f"{SNAP_DIR}/metro7_ev_chargers_2025.geojson")
    fast = {**raw, "features": [f for f in raw["features"] if (f["properties"].get("fast_count") or 0) >= 1]}
    with open(FAST25_FP, "w", encoding="utf-8") as f:
        json.dump(fast, f, ensure_ascii=False)
    s25 = seoul_df(raw)
    s24 = seoul_df(load_geojson(f"{SNAP_DIR}/metro7_ev_chargers_2024.geojson"))
    print(f">> 급속 보유 충전소(7개 도시) {len(fast['features'])}곳")

    # 2. 아파트 판정: 규칙 재현 검증(2024 급속) -> 신규분 적용
    apt24 = pd.read_csv(APT_FP, dtype={"station_id": str})
    chk = classify_apt(s24[s24.fast_count >= 1], pd.read_csv(REV24_FP, dtype=str))
    m = chk.merge(apt24, on="station_id", suffixes=("", "_old"))
    print(f">> 2024 급속 {len(m)}곳 재현 검증, 기존 v3와 불일치:",
          {c: int((m[c] != m[c + "_old"]).sum()) for c in SIGNALS + ["is_apt_v3"]})
    bad = m[m.is_apt_v3 != m.is_apt_v3_old]
    if len(bad):
        print(bad[["name", "address", "is_apt_v3", "is_apt_v3_old", "matched_reb_name"]].to_string(index=False))

    assert not len(bad), "v3 규칙 재현 실패"
    new = s25[~s25.station_id.isin(apt24.station_id)].reset_index(drop=True)
    rev = get_reverse(new[new.fast_count >= 1])  # 공급은 급속만 쓰므로 급속만 조회(완속 신규분은 역지오코딩 신호 없음)
    print(">> 신규 역지오코딩 상태", rev.status.value_counts().to_dict())
    n_missing = int((~new[new.fast_count >= 1].station_id.isin(rev.station_id)).sum())
    if n_missing:  # 2024년 급속 1,796곳 중 역지오코딩 단독으로 아파트가 된 곳은 1곳(2대)
        print(f"!! 역지오코딩 미완 {n_missing}곳(잠정 결과) - 키 갱신 후 다시 실행")
    newc = classify_apt(new, rev)
    apt25 = pd.concat([apt24, newc[apt24.columns]], ignore_index=True)
    assert apt25.station_id.is_unique and set(apt25.station_id) == set(s25.station_id)
    apt25.to_csv(APT25_FP, index=False, encoding="utf-8-sig")
    nf = newc[newc.fast_count >= 1]
    print(f">> 신규 {len(newc)}곳 중 아파트 {newc.is_apt_v3.sum()} / 신규 급속 {len(nf)}곳 중 아파트 {nf.is_apt_v3.sum()}",
          nf[SIGNALS].sum().to_dict())

    # 3·4. 이용제한·운영시간·비공용 키워드
    st = load_stations(2025)
    st["is_new_2025"] = ~st.station_id.isin(apt24.station_id)
    st["is_apt"] = st.station_id.isin(set(apt25[apt25.is_apt_v3].station_id))
    st["is_limit"] = st.UseLimitation == "Y"
    base = ~st.is_apt & st.is_open & ~st.is_limit

    old = pd.read_csv(CAND24_FP, dtype={"station_id": str}).set_index("station_id").final_label
    cand = st[base & st.name.str.contains(CANDIDATE_RE, na=False)].copy()
    cand[["rule_label", "reason"]] = cand.name.apply(lambda n: pd.Series(judge(n)))
    cand["prev_label"] = cand.station_id.map(old)
    # 기존 확정 라벨 우선. 신규는 2026-10-13 기준(제외만 제외, 검토필요는 유지)을 따르고 목록으로 남김
    cand["final_label"] = cand.prev_label.fillna(cand.rule_label.map({"제외": "제외", "유지": "유지", "검토필요": "유지"}))
    cand["final_label"] = cand.station_id.map(MANUAL_LABEL).fillna(cand.final_label)
    cand[["station_id", "name", "address", "fast_count", "is_new_2025", "rule_label", "reason", "prev_label",
          "final_label"]].to_csv(f"{OUT_DIR}/nonpublic_keyword_candidates_2025.csv", index=False, encoding="utf-8-sig")
    print("\n=== 신규 키워드 후보 ===")
    print(cand[cand.prev_label.isna()][["name", "address", "fast_count", "is_new_2025", "rule_label", "final_label"]].to_string(index=False))

    st["is_nonpublic_kw"] = st.station_id.isin(cand[cand.final_label == "제외"].station_id)
    st["is_effective"] = base & ~st.is_nonpublic_kw
    st.drop(columns="open_parsed").to_csv(f"{OUT_DIR}/seoul_fast_chargers_2025_flags.csv", index=False, encoding="utf-8-sig")

    # 5. 연도별 단계 비교
    excl = set(old[old == "제외"].index)
    rows = []
    for y in [2021, 2022, 2023, 2024, 2025]:
        d = st if y == 2025 else load_stations(y)
        aset, ex = apt25[apt25.is_apt_v3].station_id, (set(st[st.is_nonpublic_kw].station_id) if y == 2025 else excl)
        r, k = {"year": y}, pd.Series(True, index=d.index)
        for lab, cond in [("raw", k), ("no_apt", ~d.station_id.isin(aset)), ("open", d.is_open),
                          ("no_limit", d.UseLimitation != "Y"), ("effective", ~d.station_id.isin(ex))]:
            k = k & cond
            r[f"{lab}_st"], r[f"{lab}_ch"] = int(k.sum()), int(d[k].fast_count.sum())
        rows.append(r)
    audit = pd.DataFrame(rows)
    audit.to_csv(f"{OUT_DIR}/supply_audit_2021_2025.csv", index=False, encoding="utf-8-sig")
    print("\n=== 연도별 공급(st=충전소, ch=급속 대수) ===\n" + audit.to_string(index=False))

    e = st[st.is_effective & st.is_new_2025]
    print(f"\n2025 신규 유효: {len(e)}곳 {int(e.fast_count.sum())}대, 설치연도 {s25[s25.station_id.isin(e.station_id)].year.value_counts().to_dict()}")
    print("좌표 서울 범위 밖:", int((~(st.lat.between(37.41, 37.72) & st.lng.between(126.76, 127.19))).sum()),
          "/ station_id 중복:", int(st.station_id.duplicated().sum()))
    print("구별 신규 유효 대수:", e.groupby(e.address.str.split().str[1]).fast_count.sum().sort_values(ascending=False).to_dict())
    print("\n=== 신규 유효 중 대수 상위 25 ===\n" + e.nlargest(25, "fast_count")[["name", "address", "fast_count"]].to_string(index=False))
    a = nf[nf.is_apt_v3]
    print("\n=== 신규 급속 중 아파트 판정 ===\n" + a[["name", "address", "fast_count", "matched_reb_name"] + SIGNALS].replace({True: "O", False: ""}).to_string(index=False))


if __name__ == "__main__":
    main()
