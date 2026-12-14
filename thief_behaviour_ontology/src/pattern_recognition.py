"""Explainable behavioural similarity, grouping, and frequent / unusual behaviour combinations.

Reads features from the KNOWLEDGE GRAPH (SPARQL), not from the raw extraction, so the graph is the single source of truth.

Design decisions
  * Feature = (dimension, concept) pair, drawn from MostRecent + Typical accounts and offender-level facts.
    First-burglary accounts are excluded (they describe a different, earlier situation); inferred target-quality facts are
    excluded (they would double count the cues they derive from).
  * Similarity = Jaccard over features, restricted to dimensions that BOTH interviewees reported. Unreported dimensions are
    unknown, never treated as a mismatch. Pairs sharing fewer than MIN_DIMS dimensions get no score.
  * Grouping = average-linkage agglomerative clustering on 1 - similarity. A grouping is reported only if its silhouette
    reaches SIL_MIN (0.25, the conventional "weak structure" floor); otherwise the code says no meaningful grouping exists.
  * Groups get neutral numbers ("Group 1"), never personality labels.
  * Similarity is between interview accounts. It is NOT crime linkage and does not indicate co-offending or identity.
"""
import itertools
import random
from collections import Counter, defaultdict

import numpy as np
from scipy.cluster.hierarchy import linkage, fcluster
from scipy.spatial.distance import squareform
from sklearn.metrics import silhouette_score, adjusted_rand_score

from vocabulary import C, FEATURE_DIMS, feature_dim, BASE

MIN_DIMS = 4
SIL_MIN = 0.25
FEATURE_QUERY = f"""
PREFIX tb: <{BASE}>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
SELECT DISTINCT ?oid ?p ?c WHERE {{
  ?o a tb:Offender ; tb:anonymisedId ?oid .
  {{ ?o tb:hasAccount ?a . ?a a ?at . FILTER(?at IN (tb:MostRecentBurglaryAccount, tb:TypicalApproachAccount)) ?a ?p ?c . }}
  UNION {{ ?o ?p ?c . }}
  ?p rdfs:subPropertyOf tb:hasBehaviourConcept .
  FILTER(?p != tb:emphasisesTargetQuality)
}}"""


def load_features(graph):
    """graph must contain ontology + KG (needs rdfs:subPropertyOf)."""
    feats = defaultdict(lambda: defaultdict(set))
    for oid, p, c in graph.query(FEATURE_QUERY):
        prop, cid = str(p).split("#")[1], str(c).split("#")[1]
        feats[str(oid)][feature_dim(cid, prop)].add(cid)
    return {k: {d: set(v) for d, v in dd.items()} for k, dd in feats.items()}


def similarity(fa, fb, dims_universe=FEATURE_DIMS):
    dims = [d for d in dims_universe if fa.get(d) and fb.get(d)]
    if len(dims) < MIN_DIMS:
        return None
    A = {(d, c) for d in dims for c in fa[d]}
    B = {(d, c) for d in dims for c in fb[d]}
    inter, union = A & B, A | B
    return dict(score=len(inter) / len(union), dims=dims, shared=sorted(inter), only_a=sorted(A - B), only_b=sorted(B - A))


def sim_matrix(feats, ids, dims_universe=FEATURE_DIMS):
    n = len(ids)
    S = np.full((n, n), np.nan)
    for i in range(n):
        S[i, i] = 1.0
        for j in range(i + 1, n):
            r = similarity(feats[ids[i]], feats[ids[j]], dims_universe)
            if r:
                S[i, j] = S[j, i] = r["score"]
    return S


def _dist(S):
    D = 1 - np.where(np.isnan(S), 0.0, S)          # undefined pair -> maximal distance (explicitly counted in the report)
    np.fill_diagonal(D, 0.0)
    return D


def _cluster(D, k, method="average"):
    Z = linkage(squareform(D, checks=False), method=method)
    return fcluster(Z, k, "maxclust"), Z


def explain(a, b, r):
    lab = lambda cid: C[cid]["label"]
    sh = "; ".join(f"{d}: {lab(c)}" for d, c in r["shared"]) or "none"
    return (f"{a} and {b} were compared on {len(r['dims'])} dimensions both reported. They share {len(r['shared'])} of "
            f"{len(r['shared']) + len(r['only_a']) + len(r['only_b'])} distinct features (Jaccard {r['score']:.2f}). Shared: {sh}. "
            f"Behavioural similarity between interviewees only - not evidence of co-offending, serial linkage or identity.")


def analyse(graph, n_boot=100, seed=7):
    feats = load_features(graph)
    ids = sorted(feats)
    n = len(ids)
    S = sim_matrix(feats, ids)
    D = _dist(S)
    undefined = int(np.isnan(S[np.triu_indices(n, 1)]).sum())
    pairs = []
    for i, j in itertools.combinations(range(n), 2):
        r = similarity(feats[ids[i]], feats[ids[j]])
        if r:
            pairs.append(dict(a=ids[i], b=ids[j], **r, explanation=explain(ids[i], ids[j], r)))
    pairs.sort(key=lambda p: -p["score"])

    # ---- grouping with a validity gate
    best = None
    scan = []
    for k in range(2, min(6, n)):
        lab, _ = _cluster(D, k)
        if len(set(lab)) < 2:
            continue
        sil = silhouette_score(D, lab, metric="precomputed")
        sizes = sorted(Counter(lab).values(), reverse=True)
        scan.append(dict(k=k, silhouette=round(float(sil), 3), sizes=sizes))
        # singleton groups are outliers, not groups: require at least 3 members in each group
        if min(sizes) >= 3 and (best is None or sil > best[1]):
            best = (k, sil, lab)
    clusters, stability, accepted = [], None, False
    if best:
        accepted = best[1] >= SIL_MIN
        k, sil, lab = best
        # stability: resample 80% of dimensions, re-cluster, compare with the full solution
        rng = random.Random(seed)
        aris = []
        for _ in range(n_boot):
            dims = rng.sample(FEATURE_DIMS, int(0.8 * len(FEATURE_DIMS)))
            Sb = sim_matrix(feats, ids, dims)
            lb, _ = _cluster(_dist(Sb), k)
            aris.append(adjusted_rand_score(lab, lb))
        lc, _ = _cluster(D, k, "complete")
        stability = dict(mean_ari_dimension_resampling=round(float(np.mean(aris)), 3), ari_average_vs_complete=round(float(adjusted_rand_score(lab, lc)), 3))
        allf = {i: {(d, c) for d, cs in feats[i].items() for c in cs} for i in ids}
        for g_id in sorted(set(lab)):
            members = [ids[i] for i in range(n) if lab[i] == g_id]
            others = [i for i in ids if i not in members]
            cnt_in = Counter(f for m in members for f in allf[m]); cnt_out = Counter(f for m in others for f in allf[m])
            dist = []
            for f, c_in in cnt_in.items():
                p_in, p_out = c_in / len(members), cnt_out.get(f, 0) / max(1, len(others))
                if p_in >= 0.5 and p_in - p_out >= 0.3:
                    dist.append(dict(dim=f[0], cid=f[1], label=C[f[1]]["label"], in_group=round(p_in, 2), outside=round(p_out, 2)))
            dist.sort(key=lambda d: -(d["in_group"] - d["outside"]))
            clusters.append(dict(id=int(g_id), label=f"Group {g_id}", members=members, distinguishing=dist[:8]))
    chosen_k = best[0] if best else None

    # ---- frequent and unusual combinations (across different dimensions)
    allf = {i: {(d, c) for d, cs in feats[i].items() for c in cs} for i in ids}
    sup1 = Counter(f for fs in allf.values() for f in fs)
    sup2 = Counter()
    for fs in allf.values():
        for a, b in itertools.combinations(sorted(fs), 2):
            if a[0] != b[0]:
                sup2[(a, b)] += 1
    combos = []
    for (a, b), s in sup2.items():
        if s >= 3:
            lift = (s / n) / ((sup1[a] / n) * (sup1[b] / n))
            combos.append(dict(a=a, b=b, support=s, lift=round(lift, 2),
                               label=f"{C[a[1]]['label']} + {C[b[1]]['label']}"))
    combos.sort(key=lambda x: (-x["support"], -x["lift"]))
    absent = []
    common = [f for f, s in sup1.items() if s >= 5]
    for a, b in itertools.combinations(sorted(common), 2):
        if a[0] != b[0] and sup2.get((a, b), 0) == 0:
            exp = sup1[a] * sup1[b] / n
            if exp >= 1.5:
                absent.append(dict(a=a, b=b, expected=round(exp, 2), label=f"{C[a[1]]['label']} + {C[b[1]]['label']}"))
    absent.sort(key=lambda x: -x["expected"])
    rare = sorted([dict(feature=f, label=C[f[1]]["label"], offenders=[i for i in ids if f in allf[i]]) for f, s in sup1.items() if s == 1],
                  key=lambda r: r["feature"])
    mean_sim = {ids[i]: float(np.nanmean(np.delete(S[i], i))) if np.isfinite(np.nanmean(np.delete(S[i], i))) else None for i in range(n)}
    outliers = sorted(mean_sim.items(), key=lambda kv: (kv[1] is None, kv[1]))[:3]
    return dict(ids=ids, features=feats, S=S, pairs=pairs, top_pairs=pairs[:30], clusters=(clusters if accepted else []),
                exploratory=(clusters if (best and not accepted) else []), grouping_accepted=accepted,
                chosen_k=chosen_k, scan=scan, silhouette=(round(float(best[1]), 3) if best else None), stability=stability,
                undefined_pairs=undefined, combos=combos[:25], absent=absent[:10], rare=rare, outliers=outliers,
                labels=(dict(zip(ids, [int(x) for x in best[2]])) if best else {}))


def feature_table(res):
    """Rows: one per offender; columns: one per dimension (semicolon-separated concept labels). Blank = not reported."""
    rows = []
    for i in res["ids"]:
        row = {"offender": i}
        for d in FEATURE_DIMS:
            row[d] = "; ".join(sorted(C[c]["label"] for c in res["features"][i].get(d, ())))
        row["group"] = res["labels"].get(i, "")
        rows.append(row)
    return rows
