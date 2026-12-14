# SPARQL competency questions and outputs

Run on the primary fixture; every row is synthetic.

## Q1. What motivations are reported by the interviewed burglars?

```sparql
SELECT (STR(?l) AS ?motivation) (COUNT(DISTINCT ?o) AS ?offenders) WHERE {
  ?o tb:hasAccount ?a . ?a tb:hasMotivation ?m . ?m rdfs:label ?l } GROUP BY ?l ORDER BY DESC(?offenders) ?l
```

| motivation | offenders |
|---|---|
| Instrumental / financial need | 11 |
| Influence of alcohol / drugs | 6 |
| Presented opportunity | 5 |
| Expressive (excitement) | 2 |

## Q2. What target-selection cues are sought or avoided?

```sparql
SELECT ?role (STR(?l) AS ?cue) (COUNT(DISTINCT ?o) AS ?offenders) WHERE {
  ?o tb:hasAccount ?a .
  { ?a tb:seeksCue ?c . BIND("seeks" AS ?role) } UNION { ?a tb:avoidsCue ?c . BIND("avoids" AS ?role) }
  ?c rdfs:label ?l } GROUP BY ?role ?l ORDER BY ?role DESC(?offenders) ?l
```

| role | cue | offenders |
|---|---|---|
| avoids | Dog present | 7 |
| avoids | Locks / storm windows | 4 |
| avoids | Alarm present | 4 |
| avoids | Neighbours present | 4 |
| avoids | Signs of occupancy | 3 |
| avoids | Deteriorated / vacant property | 3 |
| avoids | Passers-by | 1 |
| seeks | Close to home | 9 |
| seeks | Occupants away | 7 |
| seeks | Cover / concealment | 7 |
| seeks | Affluent area | 3 |

## Q3. What entry methods are reported (with their class in the ontology hierarchy)?

```sparql
SELECT (STR(?cl) AS ?entry_class) (STR(?l) AS ?entry_method) (COUNT(DISTINCT ?o) AS ?offenders) WHERE {
  ?o tb:hasAccount ?a . ?a tb:usesEntryMethod ?m . ?m rdfs:label ?l . ?m a ?c . ?c rdfs:subClassOf tb:EntryMethod . ?c rdfs:label ?cl }
  GROUP BY ?cl ?l ORDER BY DESC(?offenders) ?l
```

| entry_class | entry_method | offenders |
|---|---|---|
| Unforced entry | Entered through unlocked / open point | 6 |
| Forced entry | Forced a door | 5 |
| Forced entry | Broke a window | 4 |

## Q4. What items do offenders seek, and which do they report stealing?

```sparql
SELECT (STR(?l) AS ?item) ?role (COUNT(DISTINCT ?o) AS ?offenders) WHERE {
  ?o tb:hasAccount ?a .
  { ?a tb:seeksItem ?i . BIND("sought" AS ?role) } UNION { ?a tb:stealsItem ?i . BIND("stolen" AS ?role) }
  ?i rdfs:label ?l } GROUP BY ?l ?role ORDER BY DESC(?offenders) ?l
```

| item | role | offenders |
|---|---|---|
| Cash | sought | 7 |
| Firearms | sought | 4 |
| Electronics | sought | 4 |
| Cash | stolen | 3 |
| Jewelry | sought | 3 |
| Medication | stolen | 2 |
| Firearms | stolen | 2 |
| Medication | sought | 1 |
| Electronics | stolen | 1 |

## Q5. Which search behaviours recur across at least two interviews?

```sparql
SELECT (STR(?l) AS ?search_behaviour) (COUNT(DISTINCT ?o) AS ?offenders) WHERE {
  ?o tb:hasAccount ?a . ?a tb:exhibitsSearchBehaviour ?s . ?s rdfs:label ?l }
  GROUP BY ?l HAVING (COUNT(DISTINCT ?o) >= 2) ORDER BY DESC(?offenders)
```

| search_behaviour | offenders |
|---|---|
| Bedroom searched first | 10 |
| Living area searched first | 8 |
| Unnecessarily extended stay | 3 |
| Quick in-and-out | 2 |

## Q6. Which offenders have the most similar behavioural profiles (explained by shared concepts)?

```sparql
SELECT ?a_id ?b_id ?score ?dimensions (GROUP_CONCAT(STR(?lab); separator="; ") AS ?shared_concepts) WHERE {
  ?s a tb:SimilarityAssessment ; tb:similarityScore ?score ; tb:commonDimensionCount ?dimensions ; tb:comparedOffender ?x, ?y ; tb:sharedConcept ?c .
  ?x tb:anonymisedId ?a_id . ?y tb:anonymisedId ?b_id . FILTER(STR(?a_id) < STR(?b_id)) ?c rdfs:label ?lab }
  GROUP BY ?a_id ?b_id ?score ?dimensions ORDER BY DESC(?score) ?a_id LIMIT 5
```

| a_id | b_id | score | dimensions | shared_concepts |
|---|---|---|---|---|
| S002 | S012 | 0.733 | 12 | Occupants away; Experience of others; Checked whether anyone was home; Entered through unlocked / open point; Illegal drug use; Search offence (located a target |
| S011 | S013 | 0.667 | 9 | Sells directly; Close to home; Fear of arrest / prison; Works with others; Worried; Experience of others; Forced a door; Bedroom searched first |
| S002 | S014 | 0.647 | 12 | Easy to resell; Experience of others; Expected probation; Trades goods for drugs; Influence of alcohol / drugs; Rear or side of dwelling; Occupants away; Search |
| S003 | S016 | 0.6 | 11 | Own experience; Pawns goods; Forced a door; Easy to resell; Worried; Planned offence; Expected incarceration; Alcohol use; Observed the property |
| S002 | S009 | 0.562 | 12 | Easy to resell; Occupants away; Experience of others; Checked whether anyone was home; Entered through unlocked / open point; Illegal drug use; Influence of alc |

## Q7. Which approach x entry-method combinations (most recent burglary) occur most often?

```sparql
SELECT (STR(?al) AS ?approach) (STR(?el) AS ?entry_method) (COUNT(DISTINCT ?o) AS ?offenders) WHERE {
  ?o tb:hasAccount ?a . ?a a tb:MostRecentBurglaryAccount ; tb:followsApproach ?ap ; tb:usesEntryMethod ?em .
  ?ap rdfs:label ?al . ?em rdfs:label ?el } GROUP BY ?al ?el ORDER BY DESC(?offenders) ?al ?el LIMIT 8
```

| approach | entry_method | offenders |
|---|---|---|
| Search offence (located a target) | Entered through unlocked / open point | 4 |
| Planned offence | Forced a door | 3 |
| Planned offence | Broke a window | 1 |
| Search offence (located a target) | Forced a door | 1 |
| Planned offence | Entered through unlocked / open point | 1 |
| Opportunistic offence | Broke a window | 1 |
| Search offence (located a target) | Broke a window | 1 |

## Q8. What distinguishes one discovered group from another? (only groups that passed the validity gate)

```sparql
SELECT ?group ?members (STR(?l) AS ?distinguishing_concept) WHERE {
  ?p a tb:BehaviouralPattern ; tb:patternLabel ?group ; tb:memberCount ?members ; tb:hasDistinguishingConcept ?c . ?c rdfs:label ?l }
  ORDER BY ?group ?l
```

_No rows returned._

## Q9. Which cues that count as deterrents (class hierarchy reasoning) do offenders avoid?

```sparql
SELECT (STR(?cl) AS ?deterrent_class) (COUNT(DISTINCT ?o) AS ?offenders) WHERE {
  ?o tb:hasAccount ?a . ?a tb:avoidsCue ?c . ?c a ?k . ?k rdfs:subClassOf* tb:DeterrentFactor . FILTER(?k != tb:DeterrentFactor) ?k rdfs:label ?cl }
  GROUP BY ?cl ORDER BY DESC(?offenders)
```

| deterrent_class | offenders |
|---|---|
| Security measure | 10 |
| Observer / police presence | 5 |

## Q10. Which behaviours were EXPLICITLY denied by interviewees (never inferred from silence)?

```sparql
SELECT ?offender (STR(?l) AS ?explicitly_denied) WHERE {
  ?o tb:anonymisedId ?offender . { ?o tb:statesAbsenceOf ?c } UNION { ?o tb:hasAccount ?a . ?a tb:statesAbsenceOf ?c } ?c rdfs:label ?l }
  ORDER BY ?offender ?l LIMIT 10
```

| offender | explicitly_denied |
|---|---|
| S003 | Dog present |
| S003 | Works with others |
| S004 | Dog present |
| S007 | Illegal drug use |
| S010 | Illegal drug use |
| S010 | Works with others |
| S014 | Illegal drug use |
| S015 | Fear of arrest / prison |
| S016 | Illegal drug use |
| S017 | Dog present |

## Q11. How much of the graph is directly stated vs inferred, and affirmed vs negated?

```sparql
SELECT ?evidence_type ?polarity (COUNT(?f) AS ?facts) WHERE { ?f a tb:ExtractedFact ; tb:evidenceType ?evidence_type ; tb:polarity ?polarity }
  GROUP BY ?evidence_type ?polarity ORDER BY ?evidence_type ?polarity
```

| evidence_type | polarity | facts |
|---|---|---|
| directlyStated | affirmed | 514 |
| directlyStated | negated | 15 |
| inferred | affirmed | 44 |

## Q12. Provenance: trace sought/stolen items back to the original response text (first 4 by offender and line)

```sparql
SELECT ?offender (STR(?il) AS ?item) ?line ?tag ?matched_span ?response_text WHERE {
  ?f a tb:ExtractedFact ; rdf:subject ?acct ; rdf:predicate ?p ; rdf:object ?i ; tb:hasEvidence ?e . FILTER(?p IN (tb:seeksItem, tb:stealsItem))
  ?acct tb:belongsToOffender ?o . ?o tb:anonymisedId ?offender . ?i rdfs:label ?il .
  ?e tb:matchedText ?matched_span ; tb:derivedFromSegment ?seg . ?seg tb:segmentText ?response_text ; tb:lineNumber ?line .
  OPTIONAL { ?seg tb:contextTag ?tag } } ORDER BY ?offender ?line LIMIT 4
```

| offender | item | line | tag | matched_span | response_text |
|---|---|---|---|---|---|
| S001 | Electronics | 42 | <Probe> | Electronics | Living room first. Electronics, that's what I go for. Easy to sell, everybody wants it. |
| S001 | Cash | 67 |  | cash | Mostly I go for cash, it's easy to carry. |
| S003 | Cash | 170 | <Probe> | cash | Bedroom first. Nobody has time to lose in there. I came out with about two hundred in cash. |
| S003 | Cash | 195 |  | cash | Mostly I go for cash, it sells fast. |

## Q13. Missing is not negative: how many offenders have NO expected-sentence fact (unknown - not 'expects no sentence')?

```sparql
SELECT (COUNT(?o) AS ?offenders_with_no_sentence_fact) WHERE {
  ?o a tb:Offender . FILTER NOT EXISTS { ?o tb:hasAccount ?a . ?a tb:expectsSentence ?d } }
```

| offenders_with_no_sentence_fact |
|---|
| 9 |


# Q8 re-run on the LOW-NOISE test fixture (code-path demonstration only)

The primary fixture produced no accepted groups, so Q8 returned nothing above. The same query on the low-noise fixture shows the mechanism working. These groups describe fabricated, bundle-generated data.

## Q8. What distinguishes one discovered group from another? (only groups that passed the validity gate)

```sparql
SELECT ?group ?members (STR(?l) AS ?distinguishing_concept) WHERE {
  ?p a tb:BehaviouralPattern ; tb:patternLabel ?group ; tb:memberCount ?members ; tb:hasDistinguishingConcept ?c . ?c rdfs:label ?l }
  ORDER BY ?group ?l
```

| group | members | distinguishing_concept |
|---|---|---|
| Group 1 | 6 | Certain to be caught |
| Group 1 | 6 | Cover / concealment |
| Group 1 | 6 | Easy to carry |
| Group 1 | 6 | Expected incarceration |
| Group 1 | 6 | Jewelry |
| Group 1 | 6 | Own experience |
| Group 1 | 6 | Sells to a fence |
| Group 1 | 6 | Worried |
| Group 2 | 9 | Did not think about it |
| Group 2 | 9 | Dog present |
| Group 2 | 9 | Illegal drug use |
| Group 2 | 9 | Influence of alcohol / drugs |
| Group 2 | 9 | Not worried |
| Group 2 | 9 | Sells directly |
| Group 2 | 9 | Signs of occupancy |
| Group 2 | 9 | Trades goods for drugs |
| Group 3 | 5 | Affluent area |
| Group 3 | 5 | Deteriorated / vacant property |
| Group 3 | 5 | Firearms |
| Group 3 | 5 | Keeps or gives away goods |
| Group 3 | 5 | Passers-by |
| Group 3 | 5 | Some chance of capture |
| Group 3 | 5 | Unnecessarily extended stay |
| Group 3 | 5 | Works with others |
