"""Run the whole pipeline.

    python main.py                      # synthetic fixture (default; FABRICATED data)
    python main.py --data transcripts   # your own transcripts in the documented logical format (no ground-truth evaluation)
"""
import argparse
import csv
import json
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, os.path.join(ROOT, "evaluation"))

from rdflib import Graph
from data_loader import load_transcripts
from behaviour_extraction import extract_all
from ontology_builder import save_ontology
from knowledge_graph_builder import build_kg, add_pattern_results
from pattern_recognition import analyse, feature_table
from sparql_queries import run_queries, to_markdown
import synthetic_data
from make_docs import write_field_mapping
import visualisation as viz
import evaluation as ev
from vocabulary import C, FEATURE_DIMS


def run_pipeline(txt_path, onto):
    cases = load_transcripts(txt_path)
    facts = extract_all(cases)
    kg = build_kg(cases, facts)
    u = Graph(); u += onto; u += kg
    an = analyse(u)
    add_pattern_results(kg, an)
    u = Graph(); u += onto; u += kg
    return dict(path=txt_path, cases=cases, facts=facts, kg=kg, union=u, analysis=an)


def dump_json(obj, path):
    def clean(o):
        if isinstance(o, dict):
            return {str(k): clean(v) for k, v in o.items() if k not in ("_iri", "S", "features")}
        if isinstance(o, (list, tuple, set)):
            return [clean(x) for x in o]
        return o
    with open(path, "w") as f:
        json.dump(clean(obj), f, indent=1, default=str)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", help="path to a transcript file in the documented logical format")
    args = ap.parse_args()
    for d in ("ontology", "knowledge_graph", "evaluation", "visualisation", "data/synthetic"):
        os.makedirs(os.path.join(ROOT, d), exist_ok=True)

    print("[1/7] ontology")
    onto = save_ontology(os.path.join(ROOT, "ontology"))
    print(f"      {len(onto)} triples -> ontology/thief_behaviour.owl, .ttl, shapes.ttl")

    syn_dir = os.path.join(ROOT, "data", "synthetic")
    if args.data:
        primary_path, truth, truth_low, low_path = args.data, None, None, None
    else:
        synthetic_data.generate(syn_dir)
        synthetic_data.generate(syn_dir, p_bundle=0.97, stem="synthetic_lownoise", truth_name="ground_truth_lownoise.json", seed=synthetic_data.SEED + 1)
        primary_path = os.path.join(syn_dir, "synthetic_interviews.txt"); low_path = os.path.join(syn_dir, "synthetic_lownoise.txt")
        truth = json.load(open(os.path.join(syn_dir, "ground_truth.json")))
        truth_low = json.load(open(os.path.join(syn_dir, "ground_truth_lownoise.json")))

    os.makedirs(os.path.join(ROOT, "docs"), exist_ok=True)
    write_field_mapping(os.path.join(ROOT, "docs", "field_mapping.md"))
    print("[2/7] extraction + knowledge graph + pattern analysis")
    P = run_pipeline(primary_path, onto)
    an = P["analysis"]
    P["kg"].serialize(os.path.join(ROOT, "knowledge_graph", "thief_behaviour.ttl"), format="turtle")
    print(f"      {len(P['cases'])} interviews, {len(P['facts'])} facts, KG {len(P['kg'])} triples -> knowledge_graph/thief_behaviour.ttl")
    rows = feature_table(an)
    with open(os.path.join(ROOT, "knowledge_graph", "extracted_features.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)

    print("[3/7] similarity / patterns")
    with open(os.path.join(ROOT, "evaluation", "similarity_pairs.csv"), "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["offender_a", "offender_b", "jaccard", "common_dimensions", "n_shared", "shared_concepts", "explanation"])
        for p in an["pairs"]:
            w.writerow([p["a"], p["b"], round(p["score"], 3), len(p["dims"]), len(p["shared"]),
                        "; ".join(C[c]["label"] for _, c in p["shared"]), p["explanation"]])
    dump_json({k: an[k] for k in ("grouping_accepted", "chosen_k", "silhouette", "scan", "stability", "undefined_pairs", "clusters", "exploratory",
                                  "combos", "absent", "rare", "outliers", "labels")}, os.path.join(ROOT, "evaluation", "pattern_results.json"))
    print(f"      grouping accepted: {an['grouping_accepted']} (best silhouette {an['silhouette']}); {len(an['pairs'])} scored pairs")

    print("[4/7] SPARQL")
    res = run_queries(P["union"])
    note = "Run on the primary fixture; every row is synthetic."
    md = to_markdown(res, "SPARQL competency questions and outputs", note)
    low = None
    if low_path:
        low = run_pipeline(low_path, onto)
        q8 = [r for r in run_queries(low["union"]) if r["id"] == "Q8"]
        md += "\n\n" + to_markdown(q8, "Q8 re-run on the LOW-NOISE test fixture (code-path demonstration only)",
                                   "The primary fixture produced no accepted groups, so Q8 returned nothing above. The same query on the low-noise fixture shows the "
                                   "mechanism working. These groups describe fabricated, bundle-generated data.")
    with open(os.path.join(ROOT, "evaluation", "sparql_results.md"), "w") as f:
        f.write(md)

    print("[5/7] visualisations")
    vd = os.path.join(ROOT, "visualisation")
    viz.class_hierarchy(os.path.join(vd, "ontology_class_hierarchy.png"))
    viz.property_diagram(os.path.join(vd, "ontology_properties.png"))
    viz.kg_sample(P["union"], an["ids"][0], os.path.join(vd, f"kg_sample_{an['ids'][0]}.png"))
    viz.similarity_figure(an, os.path.join(vd, "similarity_primary.png"), "SYNTHETIC DATA")
    if low:
        viz.similarity_figure(low["analysis"], os.path.join(vd, "similarity_lownoise_codepath_test.png"), "SYNTHETIC low-noise fixture - code-path test only")

    print("[6/7] evaluation")
    if truth is None:
        print("      --data given: ground-truth evaluation skipped (needs a labelled fixture).")
        print("[7/7] done")
        return
    onto_res = ev.ontology_checks(onto, P["kg"], os.path.join(ROOT, "ontology", "thief_behaviour.ttl"), os.path.join(ROOT, "ontology", "thief_behaviour.owl"))
    ex = ev.extraction_eval(P["facts"], truth, synthetic_data.UNTAGGED_CASE, synthetic_data.DISTRACTOR_CASES | {"S008"}, P["cases"])
    prov = ev.provenance_eval(P["kg"], P["facts"], P["cases"])
    seg = ev.segments_match_source(P["cases"], primary_path)
    cov = ev.coverage_eval(an, P["facts"], len(P["cases"]))
    pat = ev.pattern_eval(an, truth)
    pat_low = ev.pattern_eval(low["analysis"], truth_low); pat_low["chosen_k"] = low["analysis"]["chosen_k"]
    ex_low = ev.extraction_eval(low["facts"], truth_low, synthetic_data.UNTAGGED_CASE, synthetic_data.DISTRACTOR_CASES | {"S008"}, low["cases"])
    sparql_note = ("Thirteen SPARQL competency questions (motivations, target cues, entry methods, items, search behaviours, similar profiles, "
                   "frequent combinations, group-distinguishing concepts, deterrent hierarchy reasoning, explicit denials, provenance, missingness) "
                   "are in `evaluation/sparql_results.md` with full query text and output.")
    ev.write_report(os.path.join(ROOT, "evaluation", "evaluation_report.md"), onto_res, ex, prov, seg, cov, pat, pat_low, sparql_note, ex_low)
    dump_json(dict(ontology=onto_res, extraction=ex, provenance=prov, segments=seg, coverage=cov, patterns=pat, lownoise_patterns=pat_low,
                   lownoise_extraction=ex_low), os.path.join(ROOT, "evaluation", "evaluation_results.json"))
    print(f"      SHACL conforms={onto_res['shacl_conforms']}  domain/range violations={onto_res['domain_range_violations']}  "
          f"disjointness violations={onto_res['disjointness_violations_after_closure']}")
    print(f"      extraction P/R/F1 = {ex['overall']['precision']}/{ex['overall']['recall']}/{ex['overall']['f1']} (synthetic, optimistic)")
    print("[7/7] done -> evaluation/evaluation_report.md")


if __name__ == "__main__":
    main()
