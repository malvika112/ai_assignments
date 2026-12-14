# Evaluation report

> **All results below were produced on a FABRICATED synthetic fixture, not on ICPSR 6148 interview data.**

## 1. Ontology consistency and validation

- Turtle and RDF/XML serialisations parse and agree on triple count: **True** (885 triples).
- 42 classes, 65 properties, 64 controlled-vocabulary individuals.
- Classes without label: none; properties lacking domain/range: none; individuals with undeclared class: none.
- Asserted-triple domain/range violations in the knowledge graph (checked before reasoning): **0**.
- OWL-RL closure: 13163 -> 23205 triples; disjointness violations after closure: **0**.
- SHACL validation of the knowledge graph against `ontology/shapes.ttl`: **conforms = True**.

## 2. Correctness of extracted facts (vs synthetic ground truth)

- Overall: precision=0.992, recall=0.917, f1=0.953, tp=386, fp=3, fn=35
- Tagged cases only: precision=0.992, recall=0.915, f1=0.952, cases=19
- Fully untagged case (fallback to all dimensions, lower confidence): precision=1.0, recall=0.947, f1=0.973, cases=1
- Demographic answers: 140/140 correct (140 extracted).
- 3 of 3 false positives occur in the cases where a distractor was deliberately planted (behaviour attributed to another person, or a denial that conflicts with it); full list below.

| property | precision | recall | F1 | TP | FP | FN |
|---|---|---|---|---|---|---|
| avoidsCue | 1.0 | 0.929 | 0.963 | 26 | 0 | 2 |
| disposesVia | 0.96 | 1.0 | 0.98 | 24 | 1 | 0 |
| exhibitsSearchBehaviour | 1.0 | 0.958 | 0.979 | 23 | 0 | 1 |
| expectsSentence | 1.0 | 0.688 | 0.815 | 11 | 0 | 5 |
| expressesWorry | 1.0 | 1.0 | 1.0 | 18 | 0 | 0 |
| fencePercentOfValue | 1.0 | 1.0 | 1.0 | 2 | 0 | 0 |
| followsApproach | 1.0 | 1.0 | 1.0 | 17 | 0 | 0 |
| hasMotivation | 1.0 | 0.829 | 0.906 | 29 | 0 | 6 |
| isDeterredBy | 1.0 | 1.0 | 1.0 | 5 | 0 | 0 |
| knowsRiskThrough | 1.0 | 1.0 | 1.0 | 23 | 0 | 0 |
| perceivesRisk | 1.0 | 0.765 | 0.867 | 13 | 0 | 4 |
| performsSurveillance | 1.0 | 0.933 | 0.966 | 14 | 0 | 1 |
| reportedAsTypical | 1.0 | 1.0 | 1.0 | 17 | 0 | 0 |
| seeksCue | 1.0 | 0.738 | 0.849 | 31 | 0 | 11 |
| seeksItem | 1.0 | 1.0 | 1.0 | 20 | 0 | 0 |
| selectsItemBecause | 1.0 | 1.0 | 1.0 | 19 | 0 | 0 |
| statesAbsenceOf | 1.0 | 1.0 | 1.0 | 15 | 0 | 0 |
| stealsItem | 1.0 | 1.0 | 1.0 | 8 | 0 | 0 |
| timeInsideMinutes | 1.0 | 1.0 | 1.0 | 1 | 0 | 0 |
| usesEntryMethod | 0.933 | 0.737 | 0.824 | 14 | 1 | 5 |
| usesEntryPoint | 1.0 | 1.0 | 1.0 | 12 | 0 | 0 |
| usesSubstance | 0.947 | 1.0 | 0.973 | 18 | 1 | 0 |
| worksWith | 1.0 | 1.0 | 1.0 | 26 | 0 | 0 |

**False positives** (case, frame, property, concept, polarity):

- `('S003', 'Offender', 'usesSubstance', 'SU_Drugs', 'affirmed')`
- `('S008', 'MostRecent', 'usesEntryMethod', 'E_BrokenWindow', 'affirmed')`
- `('S013', 'Typical', 'disposesVia', 'D_Fence', 'affirmed')`

**False negatives**: 35. Measured breakdown: 35 have no lexicon pattern matching in that interview's text for that frame (out-of-lexicon phrasing); 0 have a pattern match that was not extracted for them (e.g. wrong tag licence, negation, or a different frame). Examples of the latter: []. Full list in `evaluation_results.json`.

## 3. Provenance and traceability

- Facts in graph: 573 (529 directly stated, 44 inferred, 15 explicit denials).
- Facts lacking both evidence and premise: **0**; lacking evidence type: **0**.
- Evidence spans found verbatim in the cited response segment: **531** found / **0** not found.
- Segments identical to the source file line: 457/457.
- Duplicate fact keys: **0**. Affirmed-vs-negated conflicts withheld from direct triples (left unresolved, flagged `factStatus=conflicting`): **2**.

## 4. Coverage and knowledge-graph completeness

- Vocabulary concepts observed at least once (affirmed): 59/61; never observed: ['C_PolicePresence', 'M_PeerInfluence'].
- Mean dimensions reported per offender: 13.6 of 18 (minimum 11). Unreported dimensions are *unknown*, never negative.

| concept area | share of offenders with >=1 fact |
|---|---|
| B Motivation | 0.7 |
| C Target selection | 0.95 |
| D Preparation & surveillance | 0.95 |
| E Entry method | 0.9 |
| F Search behaviour | 1.0 |
| G Stolen property | 0.9 |
| H Disposal | 1.0 |
| I Risk & deterrence | 1.0 |
| Substance involvement (A) | 0.9 |
| Co-offending (A) | 0.65 |

| demographic property | completeness |
|---|---|
| ageAtFirstBurglary | 1.0 |
| ageAtInterview | 1.0 |
| burglaryArrestCount | 1.0 |
| employmentStatus | 1.0 |
| hasDependentChildren | 1.0 |
| maritalStatus | 1.0 |
| sex | 1.0 |

## 5. Quality and interpretability of discovered patterns

- Primary (noisy) fixture: grouping accepted = **False**; best silhouette = 0.194 (gate 0.25); scan = [{'k': 2, 'silhouette': 0.194, 'sizes': [13, 7]}, {'k': 3, 'silhouette': 0.186, 'sizes': [7, 7, 6]}, {'k': 4, 'silhouette': 0.175, 'sizes': [7, 7, 4, 2]}, {'k': 5, 'silhouette': 0.156, 'sizes': [7, 5, 4, 2, 2]}].
- Stability of the best candidate (dimension-resampling ARI / average-vs-complete ARI): {'mean_ari_dimension_resampling': 0.821, 'ari_average_vs_complete': 0.211}.
- ARI of the best candidate vs the HIDDEN generating bundles: 0.586.
- Interpretation: with 20 noisy synthetic cases the method **declines to assert groups**; this is the intended behaviour of the validity gate. Pairwise explainable similarity is still reported.

**Code-path test on the low-noise fixture** (generated only to exercise grouping, stability and KG pattern output; it is not a result about burglars):

- Grouping accepted = **True**, k = 3, silhouette = 0.355, stability = {'mean_ari_dimension_resampling': 0.957, 'ari_average_vs_complete': 1.0}, ARI vs hidden bundles = **1.0**.
- Extraction on that fixture: precision=0.988, recall=0.908, f1=0.946, tp=396, fp=5, fn=40.

## 6. Example queries

Thirteen SPARQL competency questions (motivations, target cues, entry methods, items, search behaviours, similar profiles, frequent combinations, group-distinguishing concepts, deterrent hierarchy reasoning, explicit denials, provenance, missingness) are in `evaluation/sparql_results.md` with full query text and output.

## 7. Limitations

1. **No real data were analysed.** The ICPSR 6148 interview transcripts were not supplied (only the codebook and user guide). All numbers in this report describe a FABRICATED fixture.
2. **Circular accuracy test.** The extraction lexicon, the synthetic phrasings and the ground truth share one author; reported precision/recall are optimistic and only verify code behaviour.
3. **Assumed input format.** The transcript layout (Q:/INT:, tag line before the answer, tag syntax such as `<Motive 2>`) follows the codebook's description, but the real file's record layout was not seen. `load_icpsr_card_image` is a stub.
4. **Keyword extraction limits.** No coreference or speaker attribution (a behaviour ascribed to a friend is still matched), a 5-word negation window, English-only regexes, no handling of slang or sarcasm. Real transcripts will be harder than the fixture.
5. **Frame resolution rests on documented assumptions** (e.g. un-numbered `<Break>`/`<Probe>` = most recent burglary; untagged = typical). Each fact records its `frameBasis`.
6. **Target quality is inferred** from cue->quality groupings in the guide (Q80-83); it is flagged `inferred`, confidence 0.5, and excluded from similarity.
7. **Small sample.** The real study has 105 offenders from one city (St. Louis), 1989-90, recruited by snowball sampling, interviewed about self-reported undetected offences. Findings cannot be generalised to other places, periods or to offenders who were caught; statistical grouping on ~100 cases is fragile.
8. **Similarity != serial linkage.** Interviewees are not linked incidents. A high score means similar *reported* behaviour, not shared offending, common identity or causation.
9. **Not covered:** the activity diary (Part 7), spending of proceeds (`<Spend>`), emotional state (`<Feel>`), juvenile vs adult comparison and race (property defined, not populated).
10. **Placeholder namespace** (`example.org`) and an unreviewed ontology: no domain-expert (criminologist) validation has taken place.
