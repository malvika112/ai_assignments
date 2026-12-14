"""Competency questions answered with SPARQL over ontology + knowledge graph (rdflib)."""
from vocabulary import BASE, KG

PRE = f"""PREFIX tb: <{BASE}>
PREFIX kg: <{KG}>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
"""

QUERIES = [
 ("Q1", "What motivations are reported by the interviewed burglars?",
  """SELECT (STR(?l) AS ?motivation) (COUNT(DISTINCT ?o) AS ?offenders) WHERE {
  ?o tb:hasAccount ?a . ?a tb:hasMotivation ?m . ?m rdfs:label ?l } GROUP BY ?l ORDER BY DESC(?offenders) ?l"""),
 ("Q2", "What target-selection cues are sought or avoided?",
  """SELECT ?role (STR(?l) AS ?cue) (COUNT(DISTINCT ?o) AS ?offenders) WHERE {
  ?o tb:hasAccount ?a .
  { ?a tb:seeksCue ?c . BIND("seeks" AS ?role) } UNION { ?a tb:avoidsCue ?c . BIND("avoids" AS ?role) }
  ?c rdfs:label ?l } GROUP BY ?role ?l ORDER BY ?role DESC(?offenders) ?l"""),
 ("Q3", "What entry methods are reported (with their class in the ontology hierarchy)?",
  """SELECT (STR(?cl) AS ?entry_class) (STR(?l) AS ?entry_method) (COUNT(DISTINCT ?o) AS ?offenders) WHERE {
  ?o tb:hasAccount ?a . ?a tb:usesEntryMethod ?m . ?m rdfs:label ?l . ?m a ?c . ?c rdfs:subClassOf tb:EntryMethod . ?c rdfs:label ?cl }
  GROUP BY ?cl ?l ORDER BY DESC(?offenders) ?l"""),
 ("Q4", "What items do offenders seek, and which do they report stealing?",
  """SELECT (STR(?l) AS ?item) ?role (COUNT(DISTINCT ?o) AS ?offenders) WHERE {
  ?o tb:hasAccount ?a .
  { ?a tb:seeksItem ?i . BIND("sought" AS ?role) } UNION { ?a tb:stealsItem ?i . BIND("stolen" AS ?role) }
  ?i rdfs:label ?l } GROUP BY ?l ?role ORDER BY DESC(?offenders) ?l"""),
 ("Q5", "Which search behaviours recur across at least two interviews?",
  """SELECT (STR(?l) AS ?search_behaviour) (COUNT(DISTINCT ?o) AS ?offenders) WHERE {
  ?o tb:hasAccount ?a . ?a tb:exhibitsSearchBehaviour ?s . ?s rdfs:label ?l }
  GROUP BY ?l HAVING (COUNT(DISTINCT ?o) >= 2) ORDER BY DESC(?offenders)"""),
 ("Q6", "Which offenders have the most similar behavioural profiles (explained by shared concepts)?",
  """SELECT ?a_id ?b_id ?score ?dimensions (GROUP_CONCAT(STR(?lab); separator="; ") AS ?shared_concepts) WHERE {
  ?s a tb:SimilarityAssessment ; tb:similarityScore ?score ; tb:commonDimensionCount ?dimensions ; tb:comparedOffender ?x, ?y ; tb:sharedConcept ?c .
  ?x tb:anonymisedId ?a_id . ?y tb:anonymisedId ?b_id . FILTER(STR(?a_id) < STR(?b_id)) ?c rdfs:label ?lab }
  GROUP BY ?a_id ?b_id ?score ?dimensions ORDER BY DESC(?score) ?a_id LIMIT 5"""),
 ("Q7", "Which approach x entry-method combinations (most recent burglary) occur most often?",
  """SELECT (STR(?al) AS ?approach) (STR(?el) AS ?entry_method) (COUNT(DISTINCT ?o) AS ?offenders) WHERE {
  ?o tb:hasAccount ?a . ?a a tb:MostRecentBurglaryAccount ; tb:followsApproach ?ap ; tb:usesEntryMethod ?em .
  ?ap rdfs:label ?al . ?em rdfs:label ?el } GROUP BY ?al ?el ORDER BY DESC(?offenders) ?al ?el LIMIT 8"""),
 ("Q8", "What distinguishes one discovered group from another? (only groups that passed the validity gate)",
  """SELECT ?group ?members (STR(?l) AS ?distinguishing_concept) WHERE {
  ?p a tb:BehaviouralPattern ; tb:patternLabel ?group ; tb:memberCount ?members ; tb:hasDistinguishingConcept ?c . ?c rdfs:label ?l }
  ORDER BY ?group ?l"""),
 ("Q9", "Which cues that count as deterrents (class hierarchy reasoning) do offenders avoid?",
  """SELECT (STR(?cl) AS ?deterrent_class) (COUNT(DISTINCT ?o) AS ?offenders) WHERE {
  ?o tb:hasAccount ?a . ?a tb:avoidsCue ?c . ?c a ?k . ?k rdfs:subClassOf* tb:DeterrentFactor . FILTER(?k != tb:DeterrentFactor) ?k rdfs:label ?cl }
  GROUP BY ?cl ORDER BY DESC(?offenders)"""),
 ("Q10", "Which behaviours were EXPLICITLY denied by interviewees (never inferred from silence)?",
  """SELECT ?offender (STR(?l) AS ?explicitly_denied) WHERE {
  ?o tb:anonymisedId ?offender . { ?o tb:statesAbsenceOf ?c } UNION { ?o tb:hasAccount ?a . ?a tb:statesAbsenceOf ?c } ?c rdfs:label ?l }
  ORDER BY ?offender ?l LIMIT 10"""),
 ("Q11", "How much of the graph is directly stated vs inferred, and affirmed vs negated?",
  """SELECT ?evidence_type ?polarity (COUNT(?f) AS ?facts) WHERE { ?f a tb:ExtractedFact ; tb:evidenceType ?evidence_type ; tb:polarity ?polarity }
  GROUP BY ?evidence_type ?polarity ORDER BY ?evidence_type ?polarity"""),
 ("Q12", "Provenance: trace sought/stolen items back to the original response text (first 4 by offender and line)",
  """SELECT ?offender (STR(?il) AS ?item) ?line ?tag ?matched_span ?response_text WHERE {
  ?f a tb:ExtractedFact ; rdf:subject ?acct ; rdf:predicate ?p ; rdf:object ?i ; tb:hasEvidence ?e . FILTER(?p IN (tb:seeksItem, tb:stealsItem))
  ?acct tb:belongsToOffender ?o . ?o tb:anonymisedId ?offender . ?i rdfs:label ?il .
  ?e tb:matchedText ?matched_span ; tb:derivedFromSegment ?seg . ?seg tb:segmentText ?response_text ; tb:lineNumber ?line .
  OPTIONAL { ?seg tb:contextTag ?tag } } ORDER BY ?offender ?line LIMIT 4"""),
 ("Q13", "Missing is not negative: how many offenders have NO expected-sentence fact (unknown - not 'expects no sentence')?",
  """SELECT (COUNT(?o) AS ?offenders_with_no_sentence_fact) WHERE {
  ?o a tb:Offender . FILTER NOT EXISTS { ?o tb:hasAccount ?a . ?a tb:expectsSentence ?d } }"""),
]


def run_queries(graph):
    out = []
    for qid, question, body in QUERIES:
        res = graph.query(PRE + body)
        cols = [str(v) for v in res.vars]
        rows = [[("" if v is None else v.toPython()) for v in r] for r in res]
        out.append(dict(id=qid, question=question, sparql=body, columns=cols, rows=rows))
    return out


def to_markdown(results, title, note=""):
    lines = [f"# {title}", "", note, ""] if note else [f"# {title}", ""]
    for r in results:
        lines += [f"## {r['id']}. {r['question']}", "", "```sparql", r["sparql"], "```", ""]
        if not r["rows"]:
            lines += ["_No rows returned._", ""]
            continue
        lines.append("| " + " | ".join(r["columns"]) + " |")
        lines.append("|" + "|".join("---" for _ in r["columns"]) + "|")
        for row in r["rows"]:
            cells = []
            for v in row:
                s = f"{v:.3f}" if isinstance(v, float) else str(v)
                cells.append(s.replace("|", "\\|")[:160])
            lines.append("| " + " | ".join(cells) + " |")
        lines.append("")
    return "\n".join(lines)
