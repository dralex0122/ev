"""2026-12-29: 시퀀스 분석 시험(교수님 코멘트 3번 후보, 방법 확정 아님).
방법은 교수님 논문(Park et al. 2026, CEUS 128, 102458)을 따름: 상태열 -> 해밍 거리(치환 1, 삽입·삭제 10) -> Ward 군집 -> 실루엣으로 군집 수 선택.
상태 정의 두 가지: gi = Gi* 3단계(Hot/유의하지 않음/Cold), z5 = 연도별 수정 Z점수 5단계(중앙값·MAD, 경계 ±0.5, ±1.5)
같은 상태열은 묶어 개수를 가중치로 씀(집계구 19,153개 전체로 Ward를 한 것과 같은 결과).
출력: NAS output/five_year_2026-12-29/corrected_final/sequence/"""
import os
import sys
from multiprocessing import Pool
import numpy as np, pandas as pd

D = "/mnt/cowork/EV/output/five_year_2026-12-29/" + os.environ.get("EV_FINAL", "corrected_final"); OUT = f"{D}/sequence"
YEARS = [2021, 2022, 2023, 2024, 2025]; KS = range(2, 16)
GI = {"Cold Spot": 0, "Not Sig": 1, "Hot Spot": 2}; LET = {3: "CNH", 5: "abcde"}   # abcde = 매우 낮음~매우 높음


def states(t, kind):
    if kind != "z5": return np.column_stack([t[t.year == y][kind].map(GI).values for y in YEARS])
    X = np.column_stack([t[t.year == y].score.values for y in YEARS]); med = np.median(X, 0)
    return np.stack([np.digitize(0.6745 * (X[:, j] - med[j]) / np.median(np.abs(X[:, j] - med[j])), [-1.5, -.5, .5, 1.5]) for j in range(5)], 1)


def ward(H, w, ks):
    """가중 Ward(ward.D2): Lance-Williams 갱신. ks별 군집 번호를 돌려줌."""
    n = len(w); s = w.astype(float).copy()
    A = 2 * np.outer(s, s) / np.add.outer(s, s) * H.astype(float) ** 2   # 크기가 있는 점 사이의 ward.D2 거리 제곱
    np.fill_diagonal(A, np.inf); lab = np.arange(n); out = {}
    for m in range(n, 1, -1):
        if m in ks: out[m] = np.unique(lab, return_inverse=True)[1]
        i, j = np.unravel_index(np.argmin(A), A.shape); i, j = min(i, j), max(i, j)
        with np.errstate(invalid="ignore"):
            new = ((s[i] + s) * A[i] + (s[j] + s) * A[j] - s * A[i, j]) / (s[i] + s[j] + s)
        new[~np.isfinite(new)] = np.inf; new[[i, j]] = np.inf
        A[i], A[:, i] = new, new; A[j], A[:, j] = np.inf, np.inf; s[i] += s[j]; s[j] = 0; lab[lab == j] = i
    return out


def silhouette(H, w, lab):
    M = np.zeros((len(w), lab.max() + 1)); M[np.arange(len(w)), lab] = w
    S, n = H @ M, M.sum(0); own = n[lab]; r = np.arange(len(w))
    a = S[r, lab] / np.maximum(own - 1, 1); B = S / n; B[r, lab] = np.inf; b = B.min(1)
    s = np.where(own > 1, (b - a) / np.maximum(np.maximum(a, b), 1e-12), 0)
    return np.average(s, weights=w), s


def run(a):
    v, kind = a; t = T[T.version == v]; X = states(t, kind)
    U, inv, w = np.unique(X, axis=0, return_inverse=True, return_counts=True); inv = inv.ravel()
    H = (U[:, None] != U[None]).sum(2); L = ward(H, w, KS)
    return a, X, U, inv, w, H, L, {k: silhouette(H, w, L[k])[0] for k in L}


T = pd.read_csv(f"{D}/집계구별_점수_분류.csv", dtype={"oa_code": str}).sort_values(["version", "year", "oa_code"], kind="stable")
X0 = T[(T.version == "base") & (T.year == 2021)]; OA, GU, REG = X0.oa_code.values, X0.gu.values, X0.region.values
for _, x in T.groupby(["version", "year"]): assert (x.oa_code.values == OA).all()


def describe(kind, U, w, lab, inv, k):
    ab = LET[5 if kind == "z5" else 3]; c = lab[inv]
    for g in np.argsort(-np.bincount(c)):
        m = lab == g; o = np.argsort(-w * m)[:5]; mk = c == g
        top = " ".join(f"{''.join(ab[i] for i in U[j])}:{w[j]}" for j in o if m[j])
        r = pd.Series(REG[mk]).value_counts(normalize=True).head(2); r = " ".join(f"{a} {b*100:.0f}%" for a, b in r.items())
        print(f"   {g:2d} n={mk.sum():5d} 도심 {np.isin(GU[mk], ['종로구','중구']).sum():3d} | {r} | {top}")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    jobs = [(v, m) for v in ("base", "fixed24") for m in ("fdr01", "p05", "p001", "z5")]
    with Pool(8) as p: R = p.map(run, jobs, chunksize=1)
    rows = []
    for (v, kind), X, U, inv, w, H, L, sil in R:
        print(f"\n### {v} {kind}: 서로 다른 상태열 {len(U)}개, 5년 내내 같은 집계구 {(X == X[:, :1]).all(1).mean()*100:.1f}%")
        print("  실루엣", {k: round(sil[k], 3) for k in sorted(sil)})
        o = np.argsort(-w)[:14]; ab = LET[5 if kind == "z5" else 3]; print("  많은 상태열", [("".join(ab[i] for i in U[j]), int(w[j])) for j in o])
        rows += [{"version": v, "state": kind, "k": k, "silhouette": round(sil[k], 4)} for k in sorted(sil)]
        if kind in ("fdr01", "z5"):
            for k in sorted({max(sil, key=sil.get), 6, 8}): print(f"  -- k={k}"); describe(kind, U, w, L[k], inv, k)
    pd.DataFrame(rows).to_csv(f"{OUT}/실루엣.csv", index=False, encoding="utf-8-sig")
