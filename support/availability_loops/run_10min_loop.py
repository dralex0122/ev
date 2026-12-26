"""
10분마다 district_availability_snapshot.py를 실행하고 NAS에 자동 업로드하는 루프.
run_monthly_hourly.py(1시간 간격)를 대체해서 더 촘촘한 간격으로 전환.

- district_availability_snapshot.py의 저장 폴더명은 "HH시MM분"(분 단위 포함)으로
  이미 수정되어 있어, 10분마다 실행해도 서로 덮어쓰지 않고 다 남음
- NAS 업로드 로직은 기존과 동일
- 원래 2026-07-22~2026-08-18 계획된 4주 수집이었으나(WINDOW_END로 종료 시각 하드코딩),
  4주 완료 후 계속 수집할지 결정 전까지 임시로 하루씩 연장하는 중(2026-08-19)
- 2026-12-27 같은 조건(7개 도시·10분·NAS 업로드)으로 4주 재개: 2026-12-27~2027-01-24
"""

import os
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone

KST = timezone(timedelta(hours=9))
INTERVAL_MINUTES = 10
SNAPSHOT_SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "district_availability_snapshot.py")

WINDOW_END = datetime(2027, 1, 24, 23, 50, 0, tzinfo=KST)

NAS_SHARE = f"//{os.environ.get('NAS_HOST')}/cowork"
NAS_USER = "dralex01"
NAS_REMOTE_ROOT = "EV/input/raw/charger_accessibility"


def next_run_time(now):
    minute = (now.minute // INTERVAL_MINUTES + 1) * INTERVAL_MINUTES
    base = now.replace(second=0, microsecond=0)
    if minute >= 60:
        base = base.replace(minute=0) + timedelta(hours=1)
    else:
        base = base.replace(minute=minute)
    return base


def upload_hour_to_nas(date_folder, hour_label, minute_label):
    """<date_folder>/<도시>/<hour_label>/<minute_label>/*.json 과
    <date_folder>/anomalies/anomalies_<hour_label><minute_label>.json 을 NAS로 업로드."""
    nas_password = os.environ.get("NAS_PASSWORD")
    if not nas_password:
        print("  NAS_PASSWORD 환경변수가 없어 NAS 업로드를 건너뜁니다.", file=sys.stderr)
        return

    local_root = os.path.abspath(os.path.join("charger_accessibility", date_folder))
    if not os.path.isdir(local_root):
        print(f"  {local_root} 없음, NAS 업로드 건너뜀", file=sys.stderr)
        return

    cmds = [f"cd {NAS_REMOTE_ROOT}", f"mkdir {date_folder}"]
    found_any = False

    for city in sorted(os.listdir(local_root)):
        minute_dir = os.path.join(local_root, city, hour_label, minute_label)
        if not os.path.isdir(minute_dir):
            continue
        cmds.append(f"mkdir {date_folder}/{city}")
        cmds.append(f"mkdir {date_folder}/{city}/{hour_label}")
        cmds.append(f"mkdir {date_folder}/{city}/{hour_label}/{minute_label}")
        for fn in sorted(os.listdir(minute_dir)):
            local_path = os.path.join(minute_dir, fn)
            remote_path = f"{date_folder}/{city}/{hour_label}/{minute_label}/{fn}"
            cmds.append(f"put {local_path} {remote_path}")
            found_any = True

    anomalies_fn = f"anomalies_{hour_label}{minute_label}.json"
    anomalies_path = os.path.join(local_root, "anomalies", anomalies_fn)
    if os.path.isfile(anomalies_path):
        cmds.append(f"mkdir {date_folder}/anomalies")
        cmds.append(f"put {anomalies_path} {date_folder}/anomalies/{anomalies_fn}")
        found_any = True

    if not found_any:
        print(f"  {hour_label}/{minute_label} 관련 파일이 없어 NAS 업로드 건너뜀", file=sys.stderr)
        return

    cmd_str = "; ".join(cmds)
    env = os.environ.copy()
    env["PASSWD"] = nas_password
    result = subprocess.run(
        ["smbclient", NAS_SHARE, "-U", NAS_USER, "-c", cmd_str],
        env=env, capture_output=True, text=True,
    )
    # 이미 있는 날짜/도시/시간 폴더에 매번 mkdir을 다시 시도하다 보니
    # NT_STATUS_OBJECT_NAME_COLLISION이 흔히 뜨는데, 이는 "이미 존재해서 못 만듦"일
    # 뿐 실제 업로드 실패가 아니므로 무시. 그 외 다른 NT_STATUS 오류만 진짜 문제로 취급
    real_error = result.returncode != 0 or any(
        "NT_STATUS" in line and "NAME_COLLISION" not in line
        for line in (result.stdout + result.stderr).splitlines()
    )
    if real_error:
        print(f"  NAS 업로드 중 문제 발생:\n{result.stdout}\n{result.stderr}", file=sys.stderr)
    else:
        print(f"  NAS 업로드 완료: {NAS_REMOTE_ROOT}/{date_folder}/*/{hour_label}/{minute_label}/")


def main():
    print(f"=== 10분 간격 수집 루프 시작 ({datetime.now(KST).isoformat()}) ===")
    print(f"=== 종료 시각: {WINDOW_END.strftime('%Y-%m-%d %H:%M')} KST ===")
    sys.stdout.flush()

    run_no = 0
    while True:
        now = datetime.now(KST)
        if now >= WINDOW_END:
            break
        run_time = next_run_time(now)
        if run_time > WINDOW_END:
            break

        run_no += 1
        wait_sec = (run_time - now).total_seconds()
        print(f"[{run_no}] 다음 실행 예정: {run_time.strftime('%Y-%m-%d %H:%M')} KST ({wait_sec:.0f}초 대기)")
        sys.stdout.flush()
        if wait_sec > 0:
            time.sleep(wait_sec)

        actual_run_time = datetime.now(KST)
        date_folder = actual_run_time.strftime("%y%m%d")
        hour_label = actual_run_time.strftime("%H시")
        minute_label = actual_run_time.strftime("%M분")
        print(f"[{run_no}] === {actual_run_time.strftime('%Y-%m-%d %H:%M')} KST 실행 ===")
        sys.stdout.flush()
        result = subprocess.run(["python3", "-u", SNAPSHOT_SCRIPT])
        print(f"[{run_no}] 종료 코드: {result.returncode}")
        sys.stdout.flush()

        if result.returncode == 0:
            print(f"[{run_no}] NAS 업로드 시작: {date_folder}/{hour_label}/{minute_label}")
            upload_hour_to_nas(date_folder, hour_label, minute_label)
        else:
            print(f"[{run_no}] 수집 실패로 NAS 업로드 건너뜀", file=sys.stderr)
        sys.stdout.flush()

    print(f"=== 전체 종료 ({datetime.now(KST).isoformat()}) ===")


if __name__ == "__main__":
    main()
