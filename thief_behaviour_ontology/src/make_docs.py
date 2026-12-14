"""Generate docs/field_mapping.md from the vocabulary (so the mapping can never drift from the code)."""
from vocabulary import C, DIMENSIONS, canonical_prop


def write_field_mapping(path):
    L = ["# Field mapping: interview guide / GOFER tags -> ontology", "",
         "Generated from `src/vocabulary.py`. 'Licensing tags' are the GOFER tags that allow a dimension to fire; untagged text falls back to all dimensions at lower confidence.", "",
         "| Dimension | Licensing GOFER tags | Property | Level |", "|---|---|---|---|"]
    for d, v in DIMENSIONS.items():
        L.append(f"| {d} | {', '.join('<' + t + '>' for t in sorted(v['tags']))} | {v['prop'] or 'seeksCue / avoidsCue (by cue role); seeksItem / stealsItem (by verb)'} | {v['level']} |")
    L += ["", "| Concept id | Ontology class | Label | Dimension | Property | Guide anchor | Lexicon patterns (regex) |", "|---|---|---|---|---|---|---|"]
    for cid, c in C.items():
        prop = canonical_prop(cid)
        pats = "<br>".join("`" + p.replace("|", "\\|") + "`" for p in c["pats"][:3]) + (" ..." if len(c["pats"]) > 3 else "")
        L.append(f"| {cid} | {c['cls']} | {c['label']} | {c['dim']} | {prop} | {c['ref']} | {pats} |")
    L += ["", "Structured (non-lexicon) fields: age, sex, marital status, dependent children, employment, burglary arrests, age at first burglary "
          "(parsed from the matching background questions), `reportedAsTypical` (Part 4 'typical?' questions), `timeInsideMinutes`, `fencePercentOfValue`.",
          "", "Fields documented in the study but NOT modelled: activity diary (Part 7), `<Spend>`, `<Feel>`, juvenile/adult comparison, race (property defined, not populated)."]
    open(path, "w").write("\n".join(L) + "\n")
