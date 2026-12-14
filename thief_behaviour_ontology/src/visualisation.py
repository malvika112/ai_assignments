"""Ontology, knowledge-graph and similarity visualisations (Graphviz + matplotlib; no graph DB needed)."""
import os
import subprocess

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from rdflib import RDF, RDFS, Namespace, Literal
from scipy.cluster.hierarchy import linkage, dendrogram
from scipy.spatial.distance import squareform

from vocabulary import CLASSES, PROPS, BASE, C, FRAMES

TB = Namespace(BASE)
CORE = {"Offender", "Account", "FirstBurglaryAccount", "MostRecentBurglaryAccount", "TypicalApproachAccount"}
PROV = {"InterviewSource", "SourceSegment", "Evidence", "ExtractedFact", "rdf:Statement"}
DERIVED = {"BehaviouralPattern", "SimilarityAssessment"}
COL = {"core": "#d5e8d4", "prov": "#ffe6cc", "derived": "#e1d5e7", "concept": "#dae8fc", "deter": "#f8cecc"}


def _family(name):
    if name in CORE: return "core"
    if name in PROV: return "prov"
    if name in DERIVED: return "derived"
    if name in ("DeterrentFactor", "SecurityMeasureCue", "ObserverCue"): return "deter"
    return "concept"


def _render(dot_src, path, dpi=110):
    dot_path = path.rsplit(".", 1)[0] + ".dot"
    with open(dot_path, "w") as f:
        f.write(dot_src)
    subprocess.run(["dot", "-Tpng", f"-Gdpi={dpi}", dot_path, "-o", path], check=True)
    os.remove(dot_path)


def class_hierarchy(path):
    L = ['digraph H { rankdir=LR; nodesep=0.12; ranksep=0.5; node [shape=box, style="rounded,filled", fontname="Helvetica", fontsize=11]; edge [arrowhead=empty, color="#555555"];',
         'labelloc=t; label="Class hierarchy (rdfs:subClassOf)  -  green: core, blue: behavioural concepts, red: deterrent, orange: provenance, purple: derived"; fontname="Helvetica";']
    for name, parents, label, _ in CLASSES:
        L.append(f'"{name}" [label="{label}", fillcolor="{COL[_family(name)]}"];')
        for p in parents:
            L.append(f'"{p}" -> "{name}";')
    L.append("}")
    _render("\n".join(L), path)


def property_diagram(path):
    skip = {"hasBehaviourConcept", "statesAbsenceOf", "hasProvenance", "belongsToOffender", "cueIndicatesQuality"}
    nodes, edges = set(), []
    for name, kind, dom, rng, label, _, _, _ in PROPS:
        if kind != "object" or name in skip or dom.startswith("UNION") or rng == "owl:Thing":
            continue
        nodes |= {dom, rng}
        edges.append((dom, rng, name))
    edges.append(("TargetCue", "TargetQuality", "cueIndicatesQuality"))
    nodes |= {"TargetCue", "TargetQuality"}
    L = ['digraph P { rankdir=LR; nodesep=0.15; ranksep=1.1; node [shape=box, style="rounded,filled", fontname="Helvetica", fontsize=11]; edge [fontname="Helvetica", fontsize=9, color="#555555"];',
         'labelloc=t; label="Object properties (domain -> range). Datatype properties and the subclass tree are omitted for readability."; fontname="Helvetica";']
    for n in sorted(nodes):
        L.append(f'"{n}" [fillcolor="{COL[_family(n)]}"];')
    for a, b, p in edges:
        style = ' style=dashed color="#9673a6"' if p in ("exhibitsBehaviourPattern", "hasDistinguishingConcept", "comparedOffender", "sharedConcept", "emphasisesTargetQuality", "cueIndicatesQuality") else ""
        L.append(f'"{a}" -> "{b}" [label="{p}"{style}];')
    L.append("}")
    _render("\n".join(L), path)


def kg_sample(graph, offender_id, path):
    off = [s for s in graph.subjects(TB.anonymisedId, Literal(offender_id))][0]
    L = ['digraph K { rankdir=LR; nodesep=0.12; ranksep=1.3; node [shape=box, style="rounded,filled", fontname="Helvetica", fontsize=10]; edge [fontname="Helvetica", fontsize=8, color="#666666"];',
         f'labelloc=t; label="Knowledge-graph excerpt for {offender_id} (direct triples only; dashed = inferred rule output). SYNTHETIC DATA when run on the fixture."; fontname="Helvetica";',
         f'"{offender_id}" [fillcolor="{COL["core"]}", label="Offender {offender_id}"];']
    seen = set()
    for acct in graph.objects(off, TB.hasAccount):
        frame = str(acct).rsplit("_", 1)[1]
        L.append(f'"{acct}" [fillcolor="{COL["core"]}", label="{frame} account"];')
        L.append(f'"{offender_id}" -> "{acct}" [label="hasAccount"];')
        for p, o in graph.predicate_objects(acct):
            pn = str(p).split("#")[-1]
            if pn in ("belongsToOffender",) or p == RDF.type or p == RDFS.label:
                continue
            if isinstance(o, Literal):
                L.append(f'"{acct}_{pn}_{o}" [label="{o}", shape=ellipse, fillcolor="#f5f5f5"];')
                L.append(f'"{acct}" -> "{acct}_{pn}_{o}" [label="{pn}"];')
            else:
                cid = str(o).split("#")[-1]
                lab = C[cid]["label"] if cid in C else cid
                fam = "deter" if cid in C and C[cid]["cls"] in ("SecurityMeasureCue", "ObserverCue", "DeterrentFactor") else "concept"
                L.append(f'"{cid}" [label="{lab}", fillcolor="{COL[fam]}"];')
                dashed = ' style=dashed' if pn == "emphasisesTargetQuality" else ""
                L.append(f'"{acct}" -> "{cid}" [label="{pn}"{dashed}];')
    for p, o in graph.predicate_objects(off):
        pn = str(p).split("#")[-1]
        if pn == "usesSubstance" or pn == "statesAbsenceOf":
            cid = str(o).split("#")[-1]
            L.append(f'"{cid}" [label="{C[cid]["label"]}", fillcolor="{COL["concept"]}"];')
            L.append(f'"{offender_id}" -> "{cid}" [label="{pn}"];')
    L.append("}")
    _render("\n".join(L), path, dpi=90)


def similarity_figure(res, path, title_note=""):
    ids, S = res["ids"], res["S"]
    D = 1 - np.where(np.isnan(S), 0.0, S); np.fill_diagonal(D, 0)
    Z = linkage(squareform(D, checks=False), "average")
    fig, axes = plt.subplots(1, 2, figsize=(14, 6.5), gridspec_kw={"width_ratios": [1, 2.2]})
    dn = dendrogram(Z, labels=ids, orientation="left", ax=axes[0], color_threshold=0, above_threshold_color="#4a6fa5")
    axes[0].set_title("Average-linkage dendrogram (1 - Jaccard)")
    order = [ids.index(l) for l in dn["ivl"]][::-1]
    M = S[np.ix_(order, order)]
    im = axes[1].imshow(np.ma.masked_invalid(M), cmap="viridis", vmin=0, vmax=1)
    axes[1].set_xticks(range(len(order))); axes[1].set_yticks(range(len(order)))
    lab = [ids[i] for i in order]
    axes[1].set_xticklabels(lab, rotation=90, fontsize=8); axes[1].set_yticklabels(lab, fontsize=8)
    fig.colorbar(im, ax=axes[1], fraction=0.046, label="Jaccard similarity (shared reported dimensions)")
    status = ("grouping ACCEPTED (silhouette %.2f)" % res["silhouette"]) if res["grouping_accepted"] else \
             ("no accepted grouping (best silhouette %s < 0.25)" % res["silhouette"])
    axes[1].set_title(f"Behavioural similarity between interviewees - {status}\n{title_note}", fontsize=10)
    fig.tight_layout(); fig.savefig(path, dpi=130); plt.close(fig)
