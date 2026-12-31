"""2025년 집계구 생활인구를 2021~2024와 같은 정의로 집계 (5년 시계열 확장용, 2026-12-12 교수님 코멘트).
- aggregate_oa_population_periods_2019.py와 동일: 12개월 전체 평일(월~금) 평균, 낮=11·12시, 심야=00~05시 등
- 2025-03은 2026-12-29에 31일 전체를 다시 받아 사용(12/27 계산은 21일치 partial 기준이었음)
- 월별 병렬 처리(계산식은 동일)
- 2025-09 zip은 csv가 LOCAL_PEOPLE_202509/ 하위 폴더에 있어 파일명(basename)으로 매칭
"""
import zipfile
import io
import datetime
import calendar
import time
from multiprocessing import Pool

import pandas as pd

SRC_DIR = '/mnt/cowork/EV/input/raw/서울시_생활인구/집계구_생활인구_원본(OA-14979)'
OUT_CSV = '/mnt/cowork/EV/input/processed/서울시_생활인구/집계구_생활인구_원본(OA-14979)/oa_population_periods_2025.csv'

PERIODS = {
    '오전': {'07', '08'},
    '낮': {'11', '12'},
    '밤': {'17', '18'},
    '심야': {'00', '01', '02', '03', '04', '05'},
}
YEAR = 2025
TARGET_HOURS = set().union(*PERIODS.values())


def read_day(raw):
    for enc in ('utf-8-sig', 'cp949'):
        try:
            return pd.read_csv(io.BytesIO(raw), encoding=enc,
                               usecols=['시간대구분', '집계구코드', '총생활인구수'],
                               dtype={'시간대구분': str, '집계구코드': str}, skipinitialspace=True,
                               index_col=False)  # 9/2~4·10/28~30 cp949 파일은 행 끝 빈 칸 5개 → 열 밀림 방지
        except (UnicodeDecodeError, ValueError):
            continue
    raise ValueError('인코딩 판별 실패')


def month_sum(month):
    last_day = calendar.monthrange(YEAR, month)[1]
    weekdays = [datetime.date(YEAR, month, d).strftime('%Y%m%d') for d in range(1, last_day + 1)
                if datetime.date(YEAR, month, d).weekday() < 5]
    accum, day_count, masked = None, 0, 0
    with zipfile.ZipFile(f'{SRC_DIR}/LOCAL_PEOPLE_{YEAR}{month:02d}.zip') as z:
        names = {n.rsplit('/', 1)[-1]: n for n in z.namelist()}  # 2025-09 zip은 하위 폴더 안에 csv가 있음
        for wd in weekdays:
            fname = f'LOCAL_PEOPLE_{wd}.csv'
            if fname not in names:
                print(f'  [누락] {fname}', flush=True)
                continue
            df = read_day(z.read(names[fname]))
            df['시간대구분'] = df['시간대구분'].str.zfill(2)
            df['집계구코드'] = df['집계구코드'].str.strip()
            df = df[df['시간대구분'].isin(TARGET_HOURS)]
            v = pd.to_numeric(df['총생활인구수'], errors='coerce')
            masked += int(v.isna().sum())
            df = df.assign(총생활인구수=v.fillna(0))
            g = df.groupby(['집계구코드', '시간대구분'])['총생활인구수'].sum()
            accum = g if accum is None else accum.add(g, fill_value=0)
            day_count += 1
    return month, accum, day_count, masked


accum, day_count, masked = None, 0, 0
t0 = time.time()
with Pool(6) as pool:
    for month, a, n, k in pool.imap(month_sum, range(1, 13)):
        accum = a if accum is None else accum.add(a, fill_value=0)
        day_count += n
        masked += k
        print(f'  {YEAR}-{month:02d} 완료 (누적 {day_count}일, {time.time()-t0:.0f}초)', flush=True)

pivot = (accum / day_count).reset_index().pivot(index='집계구코드', columns='시간대구분', values='총생활인구수')
result = pd.DataFrame(index=pivot.index)
for period, hours in PERIODS.items():
    result[f'{period}_avg'] = pivot[[h for h in hours if h in pivot.columns]].mean(axis=1)
result['year'] = YEAR
result = result.reset_index()
result.to_csv(OUT_CSV, index=False, encoding='utf-8-sig')
print(f'{YEAR}년: 집계구 {len(result)}개, 평일 {day_count}일 평균, 총생활인구수 비숫자(*) {masked}건')
print(f'저장 완료: {OUT_CSV}')
