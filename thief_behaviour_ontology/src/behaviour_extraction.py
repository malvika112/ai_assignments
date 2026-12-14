"""Rule-based extraction of behavioural facts from interview segments.

Method: a transparent lexicon (src/vocabulary.py) of regular expressions, licensed by the GOFER tag in force (a
tag restricts which dimensions may fire; untagged text falls back to all dimensions at lower confidence).
Explicit denials ("I don't use drugs") become *negated* facts; absence of mention produces no fact at all.

Every fact carries evidence (segment id, matched span, sentence, tag) and an evidence type:
  directlyStated - a lexicon pattern matched text the interviewee actually said
  inferred       - produced by a rule from other facts, or the item verb ("seeks" vs "steals") was unspecified

Known limitations (documented, also exercised by the synthetic distractors): no coreference or speaker attribution
(a behaviour ascribed to a friend is still matched), only a 5-word negation window, English keyword matching only.
"""
import re
from collections import defaultdict

from vocabulary import C, DIMENSIONS, canonical_prop
from data_preprocessing import resolve_frame, split_sentences

FLAGS = re.I
PATS = {cid: [re.compile(p, FLAGS) for p in c["pats"]] for cid, c in C.items()}
NEG_RE = re.compile(r"\b(no|not|never|none|without)\b|n't", re.I)
CLAUSE_SPLIT = re.compile(r"[,;:]|\bbut\b|\band\b|\bso\b", re.I)
STEAL_RE = re.compile(r"\b(took|stole|grabbed|came out with|got away with|walked out with)\b", re.I)
SEEK_RE = re.compile(r"\b(look(s|ed|ing)? for|wanted|go(ing)? for|after|first thing|hoping to find|only take|stick to)\b", re.I)
TIME_RE = re.compile(r"\b(\d{1,3})\s*minutes?\b", re.I)
PCT_RE = re.compile(r"\b(\d{1,2})\s*(percent|%)", re.I)

# structured demographic questions: (property, question regex, answer parser)
def _int(a):
    m = re.search(r"\b(\d{1,2})\b", a); return int(m.group(1)) if m else None
def _sex(a):
    if re.search(r"\b(female|woman|girl)\b", a, re.I): return "Female"
    if re.search(r"\b(male|man|boy)\b", a, re.I): return "Male"
def _marital(a):
    m = re.search(r"\b(single|married|divorced|separated|widowed)\b", a, re.I); return m.group(1).lower() if m else None
def _kids(a):
    if re.search(r"\b(no kids|none|no children)\b", a, re.I): return False
    return True if re.search(r"\b\d\b", a) else None
def _emp(a):
    if re.search(r"\b(no|not working|unemployed|laid off|out of work)\b", a, re.I): return "unemployed"
    if re.search(r"\b(yeah|yes|part[- ]time|full[- ]time|odd jobs|I work)\b", a, re.I): return "employed"
def _arrests(a):
    if re.search(r"\b(never|none)\b", a, re.I): return 0
    return _int(a)

DEMOG = [
    ("ageAtInterview", re.compile(r"how old are you", re.I), _int),
    ("sex", re.compile(r"\bsex\b", re.I), _sex),
    ("maritalStatus", re.compile(r"marital", re.I), _marital),
    ("hasDependentChildren", re.compile(r"dependent children", re.I), _kids),
    ("employmentStatus", re.compile(r"\bemployed\b", re.I), _emp),
    ("burglaryArrestCount", re.compile(r"arrested for residential burglary", re.I), _arrests),
    ("ageAtFirstBurglary", re.compile(r"first residential burglary", re.I), _int),
]
TYPICAL_Q = re.compile(r"\btypical\b", re.I)


def is_negated(sentence, start):
    before = sentence[:start]
    chunk = CLAUSE_SPLIT.split(before)[-1]
    return any(NEG_RE.search(w) for w in chunk.split()[-5:])


def _fact(case, frame, basis, level, prop, obj, polarity, etype, method, conf, ev, kind="concept"):
    return dict(case=case, frame=("Offender" if level == "offender" else frame), frame_basis=basis, prop=prop, obj=obj,
                kind=kind, polarity=polarity, evidence_type=etype, method=method, confidence=conf, evidence=[ev],
                derived_from=[], status="ok")


def extract_case(case):
    cid_case = case["case_id"]
    out = []
    for seg in case["segments"]:
        q, text = seg["question"], seg["text"]
        ev0 = dict(seg_id=seg["seg_id"], line_no=seg["line_no"], tag=seg["tag_raw"])
        # ---- structured demographic / typicality answers (consume the segment)
        consumed = False
        for prop, qre, parser in DEMOG:
            if qre.search(q):
                val = parser(text)
                if val is not None:
                    out.append(_fact(cid_case, "Offender", "n/a", "offender", prop, val, "affirmed", "directlyStated",
                                     "rule:demographic", 0.95, dict(ev0, matched=text, sentence=text), kind="literal"))
                consumed = True
                break
        if not consumed and TYPICAL_Q.search(q):
            consumed = True
            if re.search(r"\b(not really|not typical|wasn'?t typical|nope|no)\b", text, re.I):
                val = False
            elif re.search(r"typical|usually|\byes\b|\byeah\b", text, re.I):
                val = True
            else:
                val = None
            if val is not None:
                out.append(_fact(cid_case, "MostRecent", "question(Part 4)", "account", "reportedAsTypical", val, "affirmed",
                                 "directlyStated", "rule:typicality", 0.85, dict(ev0, matched=text, sentence=text), kind="literal"))
        if consumed:
            continue

        # ---- concept extraction
        frame, basis = resolve_frame(seg["tag_name"], seg["tag_num"])
        tagged = seg["tag_name"] is not None
        for sent in split_sentences(text):
            for dim, dcfg in DIMENSIONS.items():
                if tagged and seg["tag_name"] not in dcfg["tags"]:
                    continue
                for cid in [k for k, v in C.items() if v["dim"] == dim]:
                    ms = [m for p in PATS[cid] for m in p.finditer(sent)]
                    if not ms:
                        continue
                    ms.sort(key=lambda m: m.start())
                    negatable = C[cid].get("neg", True)
                    flags = [negatable and is_negated(sent, m.start()) for m in ms]
                    negated = all(flags)
                    m = ms[0] if negated else next(m for m, f in zip(ms, flags) if not f)
                    steals, etype, conf = False, "directlyStated", (0.9 if tagged else 0.6)
                    method = "lexicon-regex"
                    if dim == "item":
                        steals = bool(STEAL_RE.search(sent))
                        if not steals and not SEEK_RE.search(sent):
                            etype, conf, method = "inferred", 0.5, "lexicon-regex+default(seeks; verb unspecified)"
                    prop = canonical_prop(cid, negated, steals)
                    ev = dict(ev0, matched=m.group(0), sentence=sent)
                    out.append(_fact(cid_case, frame, basis, dcfg["level"], prop, cid, "negated" if negated else "affirmed",
                                     etype, method, conf, ev))
            # numeric literals (time inside, fence percentage)
            if not tagged or seg["tag_name"] in ("Probe", "Stupid"):
                for m in TIME_RE.finditer(sent):
                    out.append(_fact(cid_case, frame, basis, "account", "timeInsideMinutes", int(m.group(1)), "affirmed",
                                     "directlyStated", "regex:minutes", 0.9 if tagged else 0.6, dict(ev0, matched=m.group(0), sentence=sent), kind="literal"))
            if not tagged or seg["tag_name"] == "Dispose":
                for m in PCT_RE.finditer(sent):
                    out.append(_fact(cid_case, frame, basis, "account", "fencePercentOfValue", int(m.group(1)), "affirmed",
                                     "directlyStated", "regex:percent", 0.9 if tagged else 0.6, dict(ev0, matched=m.group(0), sentence=sent), kind="literal"))
    return dedupe(out)


def fact_key(f):
    return (f["case"], f["frame"], f["prop"], f["obj"], f["polarity"])


def dedupe(facts):
    """One fact per (case, frame, property, object, polarity); evidence from all supporting segments is merged."""
    merged = {}
    for f in facts:
        k = fact_key(f)
        if k in merged:
            m = merged[k]
            m["evidence"].extend(e for e in f["evidence"] if e not in m["evidence"])
            m["confidence"] = max(m["confidence"], f["confidence"])
            if f["evidence_type"] == "directlyStated":
                m["evidence_type"] = "directlyStated"
        else:
            merged[k] = f
    return list(merged.values())


def flag_conflicts(facts):
    """Mark affirmed vs negated statements about the same concept in the same frame as conflicting (never silently resolved)."""
    by = defaultdict(list)
    for f in facts:
        if f["kind"] == "concept":
            by[(f["case"], f["frame"], f["obj"])].append(f)
    n = 0
    for fs in by.values():
        pols = {f["polarity"] for f in fs if f["prop"] != "emphasisesTargetQuality"}
        if {"affirmed", "negated"} <= pols:
            for f in fs:
                f["status"] = "conflicting"; n += 1
    return n


def infer_target_quality(facts):
    """Rule: an affirmed, non-conflicting seeks/avoids cue implies emphasis on the cue's target quality (guide Q80-83 grouping)."""
    new = {}
    for f in facts:
        if f["kind"] == "concept" and f["prop"] in ("seeksCue", "avoidsCue") and f["polarity"] == "affirmed" and f["status"] == "ok":
            q = C[f["obj"]]["quality"]
            k = (f["case"], f["frame"], "emphasisesTargetQuality", q, "affirmed")
            if k not in new:
                new[k] = dict(case=f["case"], frame=f["frame"], frame_basis=f["frame_basis"], prop="emphasisesTargetQuality", obj=q,
                              kind="concept", polarity="affirmed", evidence_type="inferred", method="rule:cueIndicatesQuality",
                              confidence=0.5, evidence=[], derived_from=[], status="ok")
            new[k]["derived_from"].append(fact_key(f))
    return list(new.values())


def extract_all(cases):
    facts = []
    for c in cases:
        fs = extract_case(c)
        flag_conflicts(fs)
        fs += infer_target_quality(fs)
        facts += fs
    return facts
