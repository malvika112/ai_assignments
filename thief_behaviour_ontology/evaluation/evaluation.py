"""Evaluation: ontology validity, extraction correctness, provenance, coverage, pattern quality.

IMPORTANT: extraction accuracy is measured against a ground truth written by the same author as the extraction lexicon,
on FABRICATED text. It verifies that the code does what it was designed to do (including how it fails on negation,
attribution and out-of-lexicon phrasing). It is NOT evidence of accuracy on the real ICPSR interviews.
"""
import os
import re
import sys
from collections import Counter, defaultdict

import owlrl
import pyshacl
from rdflib import Graph, RDF, RDFS, OWL, XSD, BNode, URIRef, Literal
from rdflib.collection import Collection
from sklearn.metrics import adjusted_rand_score

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from vocabulary import C, DIMENSIONS, FEATURE_DIMS, BASE, canonical_prop
from ontology_builder import SHAPES_TTL

DEMO_PROPS = {"ageAtInterview", "sex", "maritalStatus", "hasDependentChildren", "employmentStatus", "burglaryArrestCount", "ageAtFirstBurglary"}
SECTIONS = {  # user-specified concept areas A-J -> feature dimensions
    "B Motivation": ["motivation"], "C Target selection": ["cue_seek", "cue_avoid"], "D Preparation & surveillance": ["approach", "surveillance"],
    "E Entry method": ["entry", "entry_point"], "F Search behaviour": ["search"], "G Stolen property": ["item", "item_reason"],
    "H Disposal": ["disposal"], "I Risk & deterrence": ["risk_level", "worry", "sentence", "knowledge", "deterrent"],
    "Substance involvement (A)": ["substance"], "Co-offending (A)": ["co_offending"],
}


def prf(tp, fp, fn):
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    return round(p, 3), round(r, 3), round(2 * p * r / (p + r), 3) if p + r else 0.0


# ------------------------------------------------------------------ ontology
def _supers(onto, c):
    return set(onto.transitive_objects(c, RDFS.subClassOf))


def _types(n, onto, kg):
    ts = set(kg.objects(n, RDF.type)) | set(onto.objects(n, RDF.type))
    out = set(ts)
    for t in ts:
        if isinstance(t, URIRef):
            out |= _supers(onto, t)
    return out


def ontology_checks(onto, kg, ttl_path, owl_path):
    res = {}
    a, b = Graph().parse(ttl_path, format="turtle"), Graph().parse(owl_path, format="xml")
    res["turtle_and_rdfxml_isomorphic"] = (len(a) == len(b))
    res["ontology_triples"] = len(onto)
    classes = set(onto.subjects(RDF.type, OWL.Class)); classes = {c for c in classes if isinstance(c, URIRef)}
    props = set(onto.subjects(RDF.type, OWL.ObjectProperty)) | set(onto.subjects(RDF.type, OWL.DatatypeProperty))
    res["classes"], res["properties"] = len(classes), len(props)
    res["classes_without_label"] = sorted(str(c).split("#")[-1] for c in classes if (c, RDFS.label, None) not in onto and str(c).startswith(BASE))
    res["properties_without_domain_or_range"] = sorted(str(p).split("#")[-1] for p in props if (p, RDFS.domain, None) not in onto or (p, RDFS.range, None) not in onto)
    inds = set(onto.subjects(RDF.type, OWL.NamedIndividual))
    res["vocabulary_individuals"] = len(inds)
    res["individuals_with_undeclared_class"] = sorted(str(i).split("#")[-1] for i in inds if not any(t in classes for t in onto.objects(i, RDF.type)))

    # domain / range check on asserted KG triples (before any reasoning)
    viol = []
    for p in props:
        dom, rng = onto.value(p, RDFS.domain), onto.value(p, RDFS.range)
        if isinstance(dom, BNode):
            dom_set = set(Collection(onto, onto.value(dom, OWL.unionOf)))
        else:
            dom_set = {dom}
        for s, o in kg.subject_objects(p):
            if not (_types(s, onto, kg) & dom_set):
                viol.append((str(s), str(p).split("#")[-1], "domain"))
            if (p, RDF.type, OWL.ObjectProperty) in onto:
                if rng != OWL.Thing and rng not in _types(o, onto, kg):
                    viol.append((str(s), str(p).split("#")[-1], "range"))
            else:
                dt = (o.datatype or XSD.string) if isinstance(o, Literal) else None   # RDF 1.1: plain literal == xsd:string
                if dt != rng:
                    viol.append((str(s), str(p).split("#")[-1], f"datatype {dt} != {rng}"))
    res["domain_range_violations"] = len(viol); res["domain_range_examples"] = viol[:5]

    # OWL-RL closure + disjointness check
    u = Graph(); u += onto; u += kg
    before = len(u)
    owlrl.DeductiveClosure(owlrl.OWLRL_Semantics).expand(u)
    res["triples_before_closure"], res["triples_after_owlrl_closure"] = before, len(u)
    dj_viol = 0
    for node in onto.subjects(RDF.type, OWL.AllDisjointClasses):
        members = list(Collection(onto, onto.value(node, OWL.members)))
        for ind in set(u.subjects(RDF.type, None)):
            hit = [m for m in members if (ind, RDF.type, m) in u]
            if len(hit) > 1:
                dj_viol += 1
    res["disjointness_violations_after_closure"] = dj_viol

    shapes = Graph().parse(data=SHAPES_TTL, format="turtle")
    conforms, _, text = pyshacl.validate(kg + onto, shacl_graph=shapes, inference="none")
    res["shacl_conforms"] = bool(conforms); res["shacl_report"] = "" if conforms else text[:1500]
    return res


# ------------------------------------------------------------------ extraction vs truth
def extraction_eval(facts, truth, untagged_case="S014", distractor_cases=(), cases=None):
    T, P = set(), set()
    for c, v in truth.items():
        for fr, prop, obj, pol in v["facts"]:
            T.add((c, fr, prop, str(obj), pol))
    for f in facts:
        if f["prop"] in DEMO_PROPS or f["method"] == "rule:cueIndicatesQuality":
            continue
        if f["status"] != "ok":
            # conflicting facts are reported but still counted as extracted statements
            pass
        P.add((f["case"], f["frame"], f["prop"], str(f["obj"]), f["polarity"]))
    tp, fp, fn = T & P, P - T, T - P
    out = dict(overall=dict(zip(("precision", "recall", "f1"), prf(len(tp), len(fp), len(fn))), tp=len(tp), fp=len(fp), fn=len(fn)))
    by = defaultdict(lambda: [0, 0, 0])
    for k in tp: by[k[2]][0] += 1
    for k in fp: by[k[2]][1] += 1
    for k in fn: by[k[2]][2] += 1
    out["by_property"] = {p: dict(zip(("precision", "recall", "f1"), prf(*v)), tp=v[0], fp=v[1], fn=v[2]) for p, v in sorted(by.items())}
    for name, sel in (("tagged_cases", lambda c: c != untagged_case), ("untagged_case_only", lambda c: c == untagged_case)):
        t, p_ = {k for k in T if sel(k[0])}, {k for k in P if sel(k[0])}
        out[name] = dict(zip(("precision", "recall", "f1"), prf(len(t & p_), len(p_ - t), len(t - p_))), cases=len({k[0] for k in t | p_}))
    out["false_positives"] = sorted(fp); out["false_negatives"] = sorted(fn)
    out["fp_in_planted_distractor_cases"] = sum(1 for k in fp if k[0] in distractor_cases)
    if cases is not None:                      # why were truths missed? is ANY lexicon pattern matching anywhere in that interview?
        import re as _re
        from data_preprocessing import resolve_frame
        text = defaultdict(str)
        for c in cases:
            for sg in c["segments"]:
                fr_ = resolve_frame(sg["tag_name"], sg["tag_num"])[0]
                text[(c["case_id"], fr_)] += " " + sg["text"]; text[(c["case_id"], "Offender")] += " " + sg["text"]
        out_lex = other = 0; other_list = []
        for (case, fr, prop, obj, pol) in fn:
            if obj in C and any(_re.search(p, text[(case, fr)], _re.I) for p in C[obj]["pats"]):
                other += 1; other_list.append((case, fr, prop, obj, pol))
            else:
                out_lex += 1
        out["fn_breakdown"] = dict(no_lexicon_pattern_matches_in_that_frame=out_lex, pattern_matches_but_not_extracted=other, examples_of_latter=other_list[:10])
    # demographics
    ok = tot = 0
    for f in facts:
        if f["prop"] in DEMO_PROPS:
            tot += 1; ok += int(truth[f["case"]]["demographics"][f["prop"]] == f["obj"])
    expected = len(truth) * len(DEMO_PROPS)
    out["demographics"] = dict(extracted=tot, expected=expected, correct=ok)
    return out


# ------------------------------------------------------------------ provenance
def provenance_eval(kg, facts, cases, onto_ns=BASE):
    from rdflib import Namespace
    TB = Namespace(onto_ns)
    res = {}
    nf = len(list(kg.subjects(RDF.type, TB.ExtractedFact)))
    res["facts_in_graph"] = nf
    res["facts_missing_evidence_or_premise"] = sum(1 for f in kg.subjects(RDF.type, TB.ExtractedFact)
                                                   if (f, TB.hasEvidence, None) not in kg and (f, TB.derivedFromFact, None) not in kg)
    res["facts_missing_evidence_type"] = sum(1 for f in kg.subjects(RDF.type, TB.ExtractedFact) if (f, TB.evidenceType, None) not in kg)
    # text-level traceability: every matched span occurs in the cited segment; segments equal source lines
    ok = bad = 0
    for e in kg.subjects(RDF.type, TB.Evidence):
        m = str(kg.value(e, TB.matchedText)); seg = kg.value(e, TB.derivedFromSegment); txt = str(kg.value(seg, TB.segmentText))
        if m.lower() in txt.lower(): ok += 1
        else: bad += 1
    res["evidence_spans_found_in_cited_segment"] = ok; res["evidence_spans_not_found"] = bad
    keys = Counter((f["case"], f["frame"], f["prop"], f["obj"], f["polarity"]) for f in facts)
    res["duplicate_fact_keys"] = sum(1 for v in keys.values() if v > 1)
    res["conflicting_facts_withheld_from_direct_triples"] = sum(1 for f in facts if f["status"] != "ok")
    res["inferred_facts"] = sum(1 for f in facts if f["evidence_type"] == "inferred")
    res["directly_stated_facts"] = sum(1 for f in facts if f["evidence_type"] == "directlyStated")
    res["negated_facts"] = sum(1 for f in facts if f["polarity"] == "negated")
    return res


def segments_match_source(cases, path):
    src = {}
    for no, line in enumerate(open(path, encoding="utf-8").read().splitlines(), 1):
        if line.startswith("INT:"):
            src[no] = re.sub(r"\s+", " ", line[4:]).strip()
    segs = [s for c in cases for s in c["segments"]]
    return dict(segments=len(segs), identical_to_source_line=sum(1 for s in segs if src.get(s["line_no"]) == s["text"]))


# ------------------------------------------------------------------ coverage
def coverage_eval(analysis, facts, n_cases):
    feats, ids = analysis["features"], analysis["ids"]
    out = {"concepts_total": len(C)}
    seen = {f["obj"] for f in facts if f["kind"] == "concept" and f["polarity"] == "affirmed" and f["obj"] in C}
    out["concepts_observed_affirmed"] = len(seen)
    out["concepts_never_observed"] = sorted(set(C) - seen)
    out["dimension_reporting_rate"] = {d: round(sum(1 for i in ids if feats[i].get(d)) / len(ids), 2) for d in FEATURE_DIMS}
    out["section_coverage"] = {s: round(sum(1 for i in ids if any(feats[i].get(d) for d in dims)) / len(ids), 2) for s, dims in SECTIONS.items()}
    dims_per = [sum(1 for d in FEATURE_DIMS if feats[i].get(d)) for i in ids]
    out["mean_dimensions_reported_per_offender"] = round(sum(dims_per) / len(dims_per), 1)
    out["min_dimensions_reported"] = min(dims_per)
    demo = Counter(f["prop"] for f in facts if f["prop"] in DEMO_PROPS)
    out["demographic_completeness"] = {p: round(demo[p] / n_cases, 2) for p in sorted(DEMO_PROPS)}
    return out


def pattern_eval(an, truth):
    out = dict(grouping_accepted=an["grouping_accepted"], best_silhouette=an["silhouette"], silhouette_scan=an["scan"],
               stability=an["stability"], undefined_pairs=an["undefined_pairs"])
    if an["labels"]:
        lab = [an["labels"][i] for i in an["ids"]]
        hid = [truth[i]["hidden_bundle"] for i in an["ids"]]
        out["ari_vs_hidden_bundles"] = round(adjusted_rand_score(hid, lab), 3)
    return out


LIMITATIONS = [
    "**No real data were analysed.** The ICPSR 6148 interview transcripts were not supplied (only the codebook and user guide). All numbers in this report describe a FABRICATED fixture.",
    "**Circular accuracy test.** The extraction lexicon, the synthetic phrasings and the ground truth share one author; reported precision/recall are optimistic and only verify code behaviour.",
    "**Assumed input format.** The transcript layout (Q:/INT:, tag line before the answer, tag syntax such as `<Motive 2>`) follows the codebook's description, but the real file's record layout was not seen. `load_icpsr_card_image` is a stub.",
    "**Keyword extraction limits.** No coreference or speaker attribution (a behaviour ascribed to a friend is still matched), a 5-word negation window, English-only regexes, no handling of slang or sarcasm. Real transcripts will be harder than the fixture.",
    "**Frame resolution rests on documented assumptions** (e.g. un-numbered `<Break>`/`<Probe>` = most recent burglary; untagged = typical). Each fact records its `frameBasis`.",
    "**Target quality is inferred** from cue->quality groupings in the guide (Q80-83); it is flagged `inferred`, confidence 0.5, and excluded from similarity.",
    "**Small sample.** The real study has 105 offenders from one city (St. Louis), 1989-90, recruited by snowball sampling, interviewed about self-reported undetected offences. Findings cannot be generalised to other places, periods or to offenders who were caught; statistical grouping on ~100 cases is fragile.",
    "**Similarity != serial linkage.** Interviewees are not linked incidents. A high score means similar *reported* behaviour, not shared offending, common identity or causation.",
    "**Not covered:** the activity diary (Part 7), spending of proceeds (`<Spend>`), emotional state (`<Feel>`), juvenile vs adult comparison and race (property defined, not populated).",
    "**Placeholder namespace** (`example.org`) and an unreviewed ontology: no domain-expert (criminologist) validation has taken place.",
]


def write_report(path, onto_res, ex, prov, seg, cov, pat, low, sparql_note, low_ex):
    f = lambda d: ", ".join(f"{k}={v}" for k, v in d.items())
    L = ["# Evaluation report", "",
         "> **All results below were produced on a FABRICATED synthetic fixture, not on ICPSR 6148 interview data.**", "",
         "## 1. Ontology consistency and validation", ""]
    L += [f"- Turtle and RDF/XML serialisations parse and agree on triple count: **{onto_res['turtle_and_rdfxml_isomorphic']}** ({onto_res['ontology_triples']} triples).",
          f"- {onto_res['classes']} classes, {onto_res['properties']} properties, {onto_res['vocabulary_individuals']} controlled-vocabulary individuals.",
          f"- Classes without label: {onto_res['classes_without_label'] or 'none'}; properties lacking domain/range: {onto_res['properties_without_domain_or_range'] or 'none'}; individuals with undeclared class: {onto_res['individuals_with_undeclared_class'] or 'none'}.",
          f"- Asserted-triple domain/range violations in the knowledge graph (checked before reasoning): **{onto_res['domain_range_violations']}**.",
          f"- OWL-RL closure: {onto_res['triples_before_closure']} -> {onto_res['triples_after_owlrl_closure']} triples; disjointness violations after closure: **{onto_res['disjointness_violations_after_closure']}**.",
          f"- SHACL validation of the knowledge graph against `ontology/shapes.ttl`: **conforms = {onto_res['shacl_conforms']}**.", ""]
    L += ["## 2. Correctness of extracted facts (vs synthetic ground truth)", "",
          f"- Overall: {f(ex['overall'])}",
          f"- Tagged cases only: {f(ex['tagged_cases'])}",
          f"- Fully untagged case (fallback to all dimensions, lower confidence): {f(ex['untagged_case_only'])}",
          f"- Demographic answers: {ex['demographics']['correct']}/{ex['demographics']['expected']} correct "
          f"({ex['demographics']['extracted']} extracted).",
          f"- {ex['fp_in_planted_distractor_cases']} of {ex['overall']['fp']} false positives occur in the cases where a distractor was deliberately planted "
          "(behaviour attributed to another person, or a denial that conflicts with it); full list below.", "",
          "| property | precision | recall | F1 | TP | FP | FN |", "|---|---|---|---|---|---|---|"]
    for p, v in ex["by_property"].items():
        L.append(f"| {p} | {v['precision']} | {v['recall']} | {v['f1']} | {v['tp']} | {v['fp']} | {v['fn']} |")
    L += ["", "**False positives** (case, frame, property, concept, polarity):", ""] + [f"- `{k}`" for k in ex["false_positives"]]
    fb = ex.get("fn_breakdown", {})
    L += ["", f"**False negatives**: {len(ex['false_negatives'])}. Measured breakdown: {fb.get('no_lexicon_pattern_matches_in_that_frame')} have no lexicon pattern matching in that interview's text for that frame "
          f"(out-of-lexicon phrasing); {fb.get('pattern_matches_but_not_extracted')} have a pattern match that was not extracted for them "
          f"(e.g. wrong tag licence, negation, or a different frame). Examples of the latter: {fb.get('examples_of_latter')}. Full list in `evaluation_results.json`.", ""]
    L += ["## 3. Provenance and traceability", "",
          f"- Facts in graph: {prov['facts_in_graph']} ({prov['directly_stated_facts']} directly stated, {prov['inferred_facts']} inferred, {prov['negated_facts']} explicit denials).",
          f"- Facts lacking both evidence and premise: **{prov['facts_missing_evidence_or_premise']}**; lacking evidence type: **{prov['facts_missing_evidence_type']}**.",
          f"- Evidence spans found verbatim in the cited response segment: **{prov['evidence_spans_found_in_cited_segment']}** found / **{prov['evidence_spans_not_found']}** not found.",
          f"- Segments identical to the source file line: {seg['identical_to_source_line']}/{seg['segments']}.",
          f"- Duplicate fact keys: **{prov['duplicate_fact_keys']}**. Affirmed-vs-negated conflicts withheld from direct triples (left unresolved, flagged `factStatus=conflicting`): **{prov['conflicting_facts_withheld_from_direct_triples']}**.", ""]
    L += ["## 4. Coverage and knowledge-graph completeness", "",
          f"- Vocabulary concepts observed at least once (affirmed): {cov['concepts_observed_affirmed']}/{cov['concepts_total']}; never observed: {cov['concepts_never_observed'] or 'none'}.",
          f"- Mean dimensions reported per offender: {cov['mean_dimensions_reported_per_offender']} of {len(FEATURE_DIMS)} (minimum {cov['min_dimensions_reported']}). Unreported dimensions are *unknown*, never negative.", "",
          "| concept area | share of offenders with >=1 fact |", "|---|---|"] + [f"| {k} | {v} |" for k, v in cov["section_coverage"].items()]
    L += ["", "| demographic property | completeness |", "|---|---|"] + [f"| {k} | {v} |" for k, v in cov["demographic_completeness"].items()]
    L += ["", "## 5. Quality and interpretability of discovered patterns", "",
          f"- Primary (noisy) fixture: grouping accepted = **{pat['grouping_accepted']}**; best silhouette = {pat['best_silhouette']} (gate 0.25); scan = {pat['silhouette_scan']}.",
          f"- Stability of the best candidate (dimension-resampling ARI / average-vs-complete ARI): {pat['stability']}.",
          f"- ARI of the best candidate vs the HIDDEN generating bundles: {pat.get('ari_vs_hidden_bundles', 'n/a')}.",
          "- Interpretation: with 20 noisy synthetic cases the method **declines to assert groups**; this is the intended behaviour of the validity gate. Pairwise explainable similarity is still reported.", "",
          "**Code-path test on the low-noise fixture** (generated only to exercise grouping, stability and KG pattern output; it is not a result about burglars):", "",
          f"- Grouping accepted = **{low['grouping_accepted']}**, k = {low.get('chosen_k')}, silhouette = {low['best_silhouette']}, stability = {low['stability']}, ARI vs hidden bundles = **{low.get('ari_vs_hidden_bundles')}**.",
          f"- Extraction on that fixture: {f(low_ex['overall'])}.", ""]
    L += ["## 6. Example queries", "", sparql_note, "", "## 7. Limitations", ""] + [f"{i}. {t}" for i, t in enumerate(LIMITATIONS, 1)]
    with open(path, "w") as fh:
        fh.write("\n".join(L) + "\n")
