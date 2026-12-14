"""Convert extracted facts into an RDF knowledge graph with full provenance.

Rules enforced here:
  * affirmed + non-conflicting  -> direct triple  (Account|Offender  prop  concept)  AND a reified ExtractedFact
  * negated (explicit denial)   -> `statesAbsenceOf` triple AND a reified fact; never "missing = false"
  * conflicting (affirmed and negated in one frame) -> reified facts only, NO direct triple (left unresolved)
  * inferred facts carry derivedFromFact links to their premises
"""
import hashlib
from decimal import Decimal

from rdflib import Graph, Namespace, URIRef, Literal, RDF, RDFS, XSD

from vocabulary import BASE, KG, C, FRAMES, TARGET_QUALITIES
from behaviour_extraction import fact_key

TB = Namespace(BASE)
KGNS = Namespace(KG)
LITERAL_TYPES = {
    "ageAtInterview": XSD.integer, "ageAtFirstBurglary": XSD.integer, "burglaryArrestCount": XSD.integer,
    "timeInsideMinutes": XSD.integer, "fencePercentOfValue": XSD.integer, "hasDependentChildren": XSD.boolean,
    "reportedAsTypical": XSD.boolean, "sex": XSD.string, "maritalStatus": XSD.string, "employmentStatus": XSD.string,
}


def _h(*parts):
    return hashlib.md5("|".join(map(str, parts)).encode()).hexdigest()[:10]


def build_kg(cases, facts):
    g = Graph()
    g.bind("tb", TB); g.bind("kg", KGNS); g.bind("rdf", RDF); g.bind("rdfs", RDFS); g.bind("xsd", XSD)
    seg_index = {}
    for c in cases:
        cid = c["case_id"]
        off, inter = KGNS[f"offender_{cid}"], KGNS[f"interview_{cid}"]
        g.add((off, RDF.type, TB.Offender)); g.add((off, TB.anonymisedId, Literal(cid)))
        g.add((off, RDFS.label, Literal(f"Offender {cid}")))
        g.add((off, TB.hasInterview, inter))
        g.add((inter, RDF.type, TB.InterviewSource)); g.add((inter, TB.isSyntheticRecord, Literal(c["synthetic"], datatype=XSD.boolean)))
        for s in c["segments"]:
            si = KGNS[f"seg_{s['seg_id']}"]
            seg_index[s["seg_id"]] = si
            g.add((si, RDF.type, TB.SourceSegment)); g.add((si, TB.caseId, Literal(cid)))
            g.add((si, TB.lineNumber, Literal(s["line_no"], datatype=XSD.integer)))
            g.add((si, TB.segmentText, Literal(s["text"]))); g.add((si, TB.precedingQuestion, Literal(s["question"])))
            g.add((si, TB.fromInterview, inter))
            if s["tag_raw"]:
                g.add((si, TB.contextTag, Literal(s["tag_raw"])))

    accounts, fact_iri = {}, {}

    def subject(f):
        cid = f["case"]
        if f["frame"] == "Offender":
            return KGNS[f"offender_{cid}"]
        k = (cid, f["frame"])
        if k not in accounts:
            a = KGNS[f"account_{cid}_{f['frame']}"]
            accounts[k] = a
            g.add((a, RDF.type, TB[FRAMES[f["frame"]]])); g.add((a, RDFS.label, Literal(f"{cid} / {f['frame']}")))
            g.add((a, TB.belongsToOffender, KGNS[f"offender_{cid}"])); g.add((KGNS[f"offender_{cid}"], TB.hasAccount, a))
        return accounts[k]

    for f in facts:
        f["_iri"] = KGNS[f"fact_{_h(*fact_key(f))}"]
        fact_iri[fact_key(f)] = f["_iri"]

    for f in facts:
        s = subject(f)
        if f["kind"] == "concept":
            obj = TB[f["obj"]]
        else:
            obj = Literal(f["obj"], datatype=LITERAL_TYPES[f["prop"]])
        pred = TB[f["prop"]]
        if f["status"] == "ok":
            g.add((s, pred, obj))
        fi = f["_iri"]
        g.add((fi, RDF.type, TB.ExtractedFact)); g.add((fi, RDF.type, RDF.Statement))
        g.add((fi, RDF.subject, s)); g.add((fi, RDF.predicate, pred)); g.add((fi, RDF.object, obj))
        g.add((fi, TB.evidenceType, Literal(f["evidence_type"]))); g.add((fi, TB.polarity, Literal(f["polarity"])))
        g.add((fi, TB.extractionMethod, Literal(f["method"])))
        g.add((fi, TB.extractionConfidence, Literal(Decimal(str(round(f["confidence"], 2))), datatype=XSD.decimal)))
        g.add((fi, TB.frameBasis, Literal(f["frame_basis"])))
        if f["status"] != "ok":
            g.add((fi, TB.factStatus, Literal(f["status"])))
        for ev in f["evidence"]:
            e = KGNS[f"ev_{_h(*fact_key(f), ev['seg_id'], ev['matched'])}"]
            g.add((e, RDF.type, TB.Evidence)); g.add((e, TB.derivedFromSegment, seg_index[ev["seg_id"]]))
            g.add((e, TB.matchedText, Literal(ev["matched"]))); g.add((fi, TB.hasEvidence, e))
        for prem in f["derived_from"]:
            g.add((fi, TB.derivedFromFact, fact_iri[prem]))
    return g


def add_pattern_results(g, res):
    """Add inferred pattern groups and explainable similarity assessments (all clearly typed as inferred / derived)."""
    from vocabulary import C as CC
    for cl in res.get("clusters", []):
        p = KGNS[f"pattern_{cl['id']}"]
        g.add((p, RDF.type, TB.BehaviouralPattern)); g.add((p, TB.patternLabel, Literal(cl["label"])))
        g.add((p, RDFS.label, Literal(cl["label"]))); g.add((p, TB.memberCount, Literal(len(cl["members"]), datatype=XSD.integer)))
        for m in cl["members"]:
            g.add((KGNS[f"offender_{m}"], TB.exhibitsBehaviourPattern, p))
        for d in cl["distinguishing"]:
            g.add((p, TB.hasDistinguishingConcept, TB[d["cid"]]))
    for pr in res.get("top_pairs", []):
        a, b = pr["a"], pr["b"]
        s = KGNS[f"sim_{a}_{b}"]
        g.add((s, RDF.type, TB.SimilarityAssessment))
        g.add((s, TB.comparedOffender, KGNS[f"offender_{a}"])); g.add((s, TB.comparedOffender, KGNS[f"offender_{b}"]))
        g.add((s, TB.similarityScore, Literal(Decimal(str(round(pr["score"], 3))), datatype=XSD.decimal)))
        g.add((s, TB.commonDimensionCount, Literal(len(pr["dims"]), datatype=XSD.integer)))
        g.add((s, TB.basisNote, Literal("Behavioural similarity between interviewees (Jaccard over commonly reported dimensions). "
                                        "Not evidence of co-offending, serial linkage, or identity.")))
        for dim, cid in pr["shared"]:
            g.add((s, TB.sharedConcept, TB[cid]))
    return g
