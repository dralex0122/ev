"""2026-12-29: 시퀀스 분석 시험 2단계. sequence_analysis_1229.py 의 계산을 씀.
check : 검산(집계구를 묶지 않은 scipy Ward, 정의대로 계산한 실루엣, 동점 처리 순서에 따른 차이)
types : Gi* 상태열을 변화 규칙으로 나눈 유형(표·지도), 수정 Z점수 5단계 군집(표·지도)"""
import os
import sys
import numpy as np, pandas as pd
import sequence_analysis_1229 as S

L3 = np.array(list("CNH"))
TYPES = {"계속 Hot": "#b2182b", "신규 Hot": "#fb8c3c", "Hot 이탈": "#f6c9a8", "계속 Cold": "#2c6fb0", "신규 Cold": "#7fcdbb", "Cold 이탈": "#c6dbef", "오르내림": "#b9a5cf", "계속 비유의": "#ecebe6"}


def rule(s):
    r = "".join(c for i, c in enumerate(s) if i == 0 or c != s[i - 1])     # 연속 중복 제거
    return {"H": "계속 Hot", "C": "계속 Cold", "N": "계속 비유의", "HN": "Hot 이탈", "NH": "신규 Hot", "CN": "Cold 이탈", "NC": "신규 Cold"}.get(r, "오르내림")


def check():
    from scipy.cluster.hierarchy import linkage, fcluster
    from scipy.spatial.distance import pdist, squareform
    from sklearn.metrics import adjusted_rand_score, silhouette_score
    rng = np.random.default_rng(0)
    for kind in ("fdr01", "z5"):
        _, X, U, inv, w, H, L, sil = S.run(("base", kind))
        # 1) 동점이 없도록 자리마다 가중치를 조금 다르게 준 거리로 비교하면 두 구현이 같아야 함
        ix = rng.choice(len(X), 6000, replace=False); wt = np.array([1, 1.013, 1.029, 1.0471, 1.0633])
        Uu, iv, ww = np.unique(X[ix], axis=0, return_inverse=True, return_counts=True); iv = iv.ravel()
        jit = rng.uniform(0, .02, (len(Uu), len(Uu))); jit = np.triu(jit, 1); jit += jit.T
        Hu = ((Uu[:, None] != Uu[None]) * wt).sum(2) + jit * ~np.eye(len(Uu), dtype=bool)
        mine = S.ward(Hu, ww, S.KS); Z = linkage(squareform(Hu[iv][:, iv], checks=False), "ward")
        print(kind, "표본 6,000 전개 Ward와 일치(ARI)", {k: round(adjusted_rand_score(mine[k][iv], fcluster(Z, k, "maxclust")), 4) for k in (3, 5, 8, 12)})
        # 2) 실루엣
        P_ = squareform(pdist(X[ix], "hamming") * 5); lab = L[8][inv][ix]
        Hs = (Uu[:, None] != Uu[None]).sum(2); lu = np.array([lab[iv == i][0] for i in range(len(Uu))]); lu = np.unique(lu, return_inverse=True)[1]
        print(kind, "실루엣 k=8 sklearn", round(silhouette_score(P_, lab, metric="precomputed"), 5), "직접", round(S.silhouette(Hs, ww, lu)[0], 5))
        # 3) 동점 처리: 상태열 순서를 섞어 20번
        r = {k: [] for k in (3, 5, 8, 14)}
        for _ in range(20):
            p = rng.permutation(len(U)); q = S.ward(H[p][:, p], w[p], S.KS)
            for k in r: a = np.empty(len(U), int); a[p] = q[k]; r[k].append((adjusted_rand_score(a[inv], L[k][inv]), S.silhouette(H, w, a)[0]))
        print(kind, "순서를 섞었을 때 (ARI 최소~최대, 실루엣 최소~최대)", {k: tuple(np.round([min(x[0] for x in v), max(x[0] for x in v), min(x[1] for x in v), max(x[1] for x in v)], 3).tolist()) for k, v in r.items()})


def types():
    import matplotlib.pyplot as plt, matplotlib.patches as mp
    import paper_figures_v5 as P, map_style as MS
    out = pd.DataFrame({"oa_code": S.OA, "gu": S.GU, "region": S.REG}); dt = np.isin(S.GU, ["종로구", "중구"])
    for v in ("base", "fixed24"):
        for m in ("fdr01", "p05", "p001"):
            X = S.states(S.T[S.T.version == v], m); q = ["".join(x) for x in L3[X]]; out[f"열_{v}_{m}"] = q; out[f"유형_{v}_{m}"] = [rule(s) for s in q]
    z = {}
    for v in ("base", "fixed24"):
        _, X, U, inv, w, H, L, sil = S.run((v, "z5")); lab = L[5][inv]; mean = np.array([X[lab == i].mean() for i in range(5)])
        out[f"z5군집_{v}"] = np.argsort(np.argsort(mean))[lab]; z[v] = X
    tab = pd.DataFrame({(v, m): out[f"유형_{v}_{m}"].value_counts() for v in ("base", "fixed24") for m in ("fdr01", "p05", "p001")}).reindex(TYPES).fillna(0).astype(int)
    print(tab.to_string()); tab.to_csv(f"{S.OUT}/유형별_개수.csv", encoding="utf-8-sig")
    c = "유형_base_fdr01"; f = "유형_fixed24_fdr01"
    print("\n두 도로망 유형 일치 %", round((out[c] == out[f]).mean() * 100, 1)); print(pd.crosstab(out[c], out[f]).reindex(TYPES)[list(TYPES)].to_string())
    for col in (c, f):
        reg = pd.crosstab(out.region, out[col])[list(TYPES)]; reg.loc["(종로·중구)"] = out[dt][col].value_counts().reindex(reg.columns).fillna(0).astype(int)
        print("\n", col); print(reg.to_string()); reg.to_csv(f"{S.OUT}/권역별_{col}.csv", encoding="utf-8-sig")
        q = out["열" + col[2:]]
        for t_, ch, lab in (("Hot 이탈", "H", "처음 벗어난 해"), ("신규 Hot", "N", "처음 Hot이 된 해")):
            yr = q.map(lambda s: 2021 + len(s) - len(s.lstrip(ch))); mk = out[col] == t_
            x = pd.crosstab(out.region[mk], yr[mk]); x.loc["(종로·중구)"] = yr[mk & dt].value_counts().reindex(x.columns).fillna(0).astype(int); x.loc["전체"] = yr[mk].value_counts().reindex(x.columns); print(f"{t_} {lab}\n", x.to_string())
        gu = pd.crosstab(out.gu, out[col])
        for t_ in ("신규 Hot", "Hot 이탈", "계속 Cold", "신규 Cold"): print(t_, gu[t_].nlargest(5).to_dict())
    print("\n도심 상태열", out[dt]["열_base_fdr01"].value_counts().head(10).to_dict())
    print("\nz5 군집", pd.crosstab(out.region, out.z5군집_base).to_string(), "\n도심", out[dt].z5군집_base.value_counts().to_dict())
    out.to_csv(f"{S.OUT}/집계구별_상태열_유형.csv", index=False, encoding="utf-8-sig")

    poly = MS.clean_gu(P.gu_poly); o = out.set_index("oa_code").reindex(P.codes)
    def legend(ax, items): ax.legend(handles=[mp.Patch(facecolor=k, edgecolor="#777", label=l) for l, k in items], loc="center left", frameon=False, fontsize=17, labelspacing=.75, handlelength=1.6); ax.set_axis_off()
    fig, ax = plt.subplots(1, 2, figsize=(15.5, 9), width_ratios=[4.2, 1]); P.fill(ax[0], o[c].values, TYPES); MS.frame(ax[0], poly, scale=.7)
    n = out[c].value_counts(); legend(ax[1], [(f"{k}\n{n[k]:,}곳 ({n[k] / len(out) * 100:.1f}%)", v) for k, v in TYPES.items()])
    fig.subplots_adjust(left=.005, right=.985, top=.99, bottom=.01, wspace=.01); fig.savefig(f"{S.OUT}/그림1_GiStar_변화유형_FDR1.png", dpi=180, facecolor="white"); plt.close(fig)
    ZC = ["#2166ac", "#92c5de", "#ecebe6", "#f4a582", "#b2182b"]; ZN = ["매우 낮음", "낮음", "보통", "높음", "매우 높음"]
    fig = plt.figure(figsize=(17, 9)); gs = fig.add_gridspec(5, 2, width_ratios=[3, 1], left=.005, right=.985, top=.93, bottom=.12, wspace=.06, hspace=.75)
    a = fig.add_subplot(gs[:, 0]); P.fill(a, o.z5군집_base.map(dict(enumerate(range(5)))).values, dict(enumerate(ZC))); MS.frame(a, poly, scale=.7)
    X = z["base"]; g = out.z5군집_base.values
    for r, i in enumerate(range(4, -1, -1)):
        b = fig.add_subplot(gs[r, 1]); sh = np.array([[(X[g == i][:, j] == s).mean() * 100 for j in range(5)] for s in range(5)]); bt = np.zeros(5)
        for s in range(5): b.bar(S.YEARS, sh[s], bottom=bt, color=ZC[s], width=.96, edgecolor="white", lw=.5); bt += sh[s]
        b.set_title(f"군집 {5 - i}: {ZN[i]} 중심, {(g == i).sum():,}곳", fontsize=15, color="black", loc="left"); b.set_ylim(0, 100); b.set_yticks([0, 100]); b.tick_params(labelsize=12, colors="black", length=0); b.spines[:].set_visible(False); b.set_xticks(S.YEARS)
    fig.legend(handles=[mp.Patch(facecolor=k, edgecolor="#777", label=l) for l, k in zip(ZN, ZC)], loc="lower center", ncol=5, frameon=False, fontsize=16)
    fig.savefig(f"{S.OUT}/그림2_접근성5단계_군집.png", dpi=180, facecolor="white"); plt.close(fig)


os.makedirs(S.OUT, exist_ok=True)
{"check": check, "types": types}[sys.argv[1]]()
