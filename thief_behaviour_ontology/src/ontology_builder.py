"""Build the OWL ontology (RDF/XML .owl + Turtle .ttl) and SHACL shapes from src/vocabulary.py."""
import os
from rdflib import Graph, Namespace, URIRef, Literal, BNode, RDF, RDFS, OWL, XSD
from rdflib.collection import Collection

from vocabulary import BASE, CLASSES, PROPS, C, TARGET_QUALITIES

TB = Namespace(BASE)
SKOS = Namespace("http://www.w3.org/2004/02/skos/core#")
DCT = Namespace("http://purl.org/dc/terms/")
ONT_IRI = URIRef(BASE.rstrip("#"))

XSD_MAP = {"xsd:string": XSD.string, "xsd:integer": XSD.integer, "xsd:boolean": XSD.boolean, "xsd:decimal": XSD.decimal}


def _cls(name):
    if name == "rdf:Statement":
        return RDF.Statement
    if name == "owl:Thing":
        return OWL.Thing
    return TB[name]


def _domain_range(g, p, spec):
    if spec.startswith("UNION("):
        members = [TB[x] for x in spec[6:-1].split(",")]
        b = BNode(); lst = BNode()
        g.add((b, RDF.type, OWL.Class)); g.add((b, OWL.unionOf, lst)); Collection(g, lst, members)
        return b
    return _cls(spec)


def _restriction(g, cls, prop, kind, n):
    r = BNode()
    g.add((r, RDF.type, OWL.Restriction)); g.add((r, OWL.onProperty, TB[prop]))
    g.add((r, kind, Literal(n, datatype=XSD.nonNegativeInteger)))
    g.add((cls, RDFS.subClassOf, r))


def build_ontology():
    g = Graph()
    g.bind("tb", TB); g.bind("owl", OWL); g.bind("rdfs", RDFS); g.bind("skos", SKOS); g.bind("dct", DCT); g.bind("xsd", XSD)
    g.add((ONT_IRI, RDF.type, OWL.Ontology))
    g.add((ONT_IRI, DCT.title, Literal("Residential Burglar Behaviour Ontology", lang="en")))
    g.add((ONT_IRI, OWL.versionInfo, Literal("0.1.0")))
    g.add((ONT_IRI, RDFS.comment, Literal(
        "Domain ontology for representing residential burglars' reported behaviour (motivation, target selection, preparation, entry, "
        "search, stolen property, disposal, risk and deterrence) and for explainable comparison of interviewees. Concepts are anchored "
        "to the interview guide and GOFER tags of ICPSR 6148 (Wright & Decker, St. Louis 1989-90). Similarity between interviewees is "
        "NOT crime linkage. Namespace is a placeholder.", lang="en")))
    for ap in ("guideReference", "defaultRole"):
        g.add((TB[ap], RDF.type, OWL.AnnotationProperty))
    g.add((TB.guideReference, RDFS.comment, Literal("Interview-guide question or GOFER tag that supports this term.")))

    # classes
    for name, parents, label, comment in CLASSES:
        c = _cls(name)
        g.add((c, RDF.type, OWL.Class)); g.add((c, RDFS.label, Literal(label, lang="en")))
        if comment:
            g.add((c, RDFS.comment, Literal(comment, lang="en")))
        for p in parents:
            g.add((c, RDFS.subClassOf, _cls(p)))

    # disjointness (only between genuinely exclusive families)
    def all_disjoint(names):
        b = BNode(); lst = BNode()
        g.add((b, RDF.type, OWL.AllDisjointClasses)); g.add((b, OWL.members, lst)); Collection(g, lst, [TB[n] for n in names])
    all_disjoint(["Offender", "Account", "InterviewSource", "SourceSegment", "Evidence", "ExtractedFact", "BehaviouralConcept",
                  "BehaviouralPattern", "SimilarityAssessment"])
    all_disjoint(["FirstBurglaryAccount", "MostRecentBurglaryAccount", "TypicalApproachAccount"])
    all_disjoint(["Motivation", "OffenceApproach", "SurveillanceBehaviour", "TargetQuality", "TargetCue", "EntryMethod", "EntryPoint",
                  "SearchBehaviour", "ItemCategory", "ItemSelectionReason", "DisposalMethod", "RiskPerceptionLevel", "WorryState",
                  "ExpectedSentence", "RiskKnowledgeSource", "SubstanceUse", "CoOffendingArrangement"])
    all_disjoint(["ForcedEntry", "UnforcedEntry"])

    # properties
    for name, kind, dom, rng_, label, comment, chars, sup in PROPS:
        p = TB[name]
        g.add((p, RDF.type, OWL.ObjectProperty if kind == "object" else OWL.DatatypeProperty))
        g.add((p, RDFS.label, Literal(label, lang="en")))
        if comment:
            g.add((p, RDFS.comment, Literal(comment, lang="en")))
        g.add((p, RDFS.domain, _domain_range(g, p, dom)))
        g.add((p, RDFS.range, XSD_MAP[rng_] if kind == "datatype" else _domain_range(g, p, rng_)))
        if "functional" in chars:
            g.add((p, RDF.type, OWL.FunctionalProperty))
        if sup:
            g.add((p, RDFS.subPropertyOf, TB[sup]))
    g.add((TB.hasAccount, OWL.inverseOf, TB.belongsToOffender))

    # constraints justified by the design
    _restriction(g, TB.Account, "belongsToOffender", OWL.cardinality, 1)
    _restriction(g, TB.Evidence, "derivedFromSegment", OWL.cardinality, 1)
    _restriction(g, TB.SourceSegment, "fromInterview", OWL.cardinality, 1)
    _restriction(g, TB.ExtractedFact, "evidenceType", OWL.cardinality, 1)
    _restriction(g, TB.Offender, "anonymisedId", OWL.cardinality, 1)

    # controlled vocabulary individuals
    for cid, c in C.items():
        i = TB[cid]
        g.add((i, RDF.type, OWL.NamedIndividual)); g.add((i, RDF.type, TB[c["cls"]]))
        g.add((i, RDFS.label, Literal(c["label"], lang="en"))); g.add((i, TB.guideReference, Literal(c["ref"])))
        if "role" in c:
            g.add((i, TB.defaultRole, Literal(c["role"])))
            g.add((i, TB.cueIndicatesQuality, TB[c["quality"]]))
    for q, (label, ref) in TARGET_QUALITIES.items():
        i = TB[q]
        g.add((i, RDF.type, OWL.NamedIndividual)); g.add((i, RDF.type, TB.TargetQuality))
        g.add((i, RDFS.label, Literal(label, lang="en"))); g.add((i, TB.guideReference, Literal(ref)))
    return g


SHAPES_TTL = f"""@prefix sh: <http://www.w3.org/ns/shacl#> .
@prefix tb: <{BASE}> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .
@prefix rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .

tb:OffenderShape a sh:NodeShape ; sh:targetClass tb:Offender ;
  sh:property [ sh:path tb:anonymisedId ; sh:minCount 1 ; sh:maxCount 1 ; sh:datatype xsd:string ] ;
  sh:property [ sh:path tb:hasInterview ; sh:minCount 1 ] ;
  sh:property [ sh:path tb:ageAtInterview ; sh:maxCount 1 ; sh:minInclusive 5 ; sh:maxInclusive 100 ] .

tb:AccountShape a sh:NodeShape ; sh:targetClass tb:Account ;
  sh:property [ sh:path tb:belongsToOffender ; sh:minCount 1 ; sh:maxCount 1 ; sh:class tb:Offender ] .

tb:FactShape a sh:NodeShape ; sh:targetClass tb:ExtractedFact ;
  sh:property [ sh:path tb:evidenceType ; sh:minCount 1 ; sh:maxCount 1 ; sh:in ( "directlyStated" "inferred" ) ] ;
  sh:property [ sh:path tb:polarity ; sh:minCount 1 ; sh:maxCount 1 ; sh:in ( "affirmed" "negated" ) ] ;
  sh:property [ sh:path tb:extractionConfidence ; sh:minCount 1 ; sh:minInclusive 0 ; sh:maxInclusive 1 ] ;
  sh:property [ sh:path rdf:subject ; sh:minCount 1 ; sh:maxCount 1 ] ;
  sh:property [ sh:path rdf:predicate ; sh:minCount 1 ; sh:maxCount 1 ] ;
  sh:property [ sh:path rdf:object ; sh:minCount 1 ; sh:maxCount 1 ] ;
  sh:or ( [ sh:property [ sh:path tb:hasEvidence ; sh:minCount 1 ] ]
          [ sh:property [ sh:path tb:derivedFromFact ; sh:minCount 1 ] ] ) .

tb:DirectFactShape a sh:NodeShape ; sh:targetClass tb:ExtractedFact ;
  sh:rule [] .
tb:EvidenceShape a sh:NodeShape ; sh:targetClass tb:Evidence ;
  sh:property [ sh:path tb:derivedFromSegment ; sh:minCount 1 ; sh:maxCount 1 ; sh:class tb:SourceSegment ] ;
  sh:property [ sh:path tb:matchedText ; sh:minCount 1 ] .

tb:SegmentShape a sh:NodeShape ; sh:targetClass tb:SourceSegment ;
  sh:property [ sh:path tb:segmentText ; sh:minCount 1 ] ;
  sh:property [ sh:path tb:caseId ; sh:minCount 1 ] ;
  sh:property [ sh:path tb:fromInterview ; sh:minCount 1 ; sh:maxCount 1 ] .

tb:SimilarityShape a sh:NodeShape ; sh:targetClass tb:SimilarityAssessment ;
  sh:property [ sh:path tb:comparedOffender ; sh:minCount 2 ; sh:maxCount 2 ] ;
  sh:property [ sh:path tb:similarityScore ; sh:minCount 1 ; sh:minInclusive 0 ; sh:maxInclusive 1 ] ;
  sh:property [ sh:path tb:basisNote ; sh:minCount 1 ] .
"""
# remove the placeholder rule shape (kept out of the file; SHACL-AF rules are not used)
SHAPES_TTL = SHAPES_TTL.replace("tb:DirectFactShape a sh:NodeShape ; sh:targetClass tb:ExtractedFact ;\n  sh:rule [] .\n", "")


def save_ontology(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    g = build_ontology()
    g.serialize(os.path.join(out_dir, "thief_behaviour.owl"), format="xml")
    g.serialize(os.path.join(out_dir, "thief_behaviour.ttl"), format="turtle")
    with open(os.path.join(out_dir, "shapes.ttl"), "w") as f:
        f.write(SHAPES_TTL)
    return g


if __name__ == "__main__":
    g = save_ontology(os.path.join(os.path.dirname(__file__), "..", "ontology"))
    print(len(g), "triples")
