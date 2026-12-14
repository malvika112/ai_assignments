"""Load interview transcripts.

The ICPSR 6148 documentation says the real data are verbatim open-ended text in 79-character card-image
records, with Q:/INT: markers and some GOFER tags. The exact record layout of the real data file was NOT
available when this was written, so only the *documented* logical format is implemented here
(`load_transcripts`). `load_icpsr_card_image` is a deliberate stub - see README.
"""
import re
from data_preprocessing import clean_text, parse_tag

CASE_RE = re.compile(r"^===\s*CASE\s+(\S+)\s*===\s*$")
TAG_RE = re.compile(r"^<[^<>]+>\s*$")


def load_transcripts(path):
    """Parse the documented logical format. Returns a list of cases:
    {case_id, synthetic, segments:[{seg_id, case_id, line_no, text, question, tag_raw, tag_name, tag_num}]}"""
    cases, cur, question, tag_raw = [], None, "", None
    with open(path, encoding="utf-8", errors="replace") as fh:
        raw_lines = fh.read().splitlines()
    synthetic = any("SYNTHETIC" in l.upper() for l in raw_lines[:10] if l.startswith("#"))
    for no, line in enumerate(raw_lines, 1):
        line = line.rstrip()
        if not line or line.startswith("#"):
            continue
        m = CASE_RE.match(line)
        if m:
            cur = dict(case_id=m.group(1), synthetic=synthetic, segments=[])
            cases.append(cur); question, tag_raw = "", None
            continue
        if cur is None:
            continue
        if line.startswith("Q:"):
            question, tag_raw = clean_text(line[2:]), None        # a new question resets the tag scope
        elif TAG_RE.match(line):
            tag_raw = line.strip()
        elif line.startswith("INT:"):
            name, num = parse_tag(tag_raw)
            cur["segments"].append(dict(seg_id=f"{cur['case_id']}_L{no:04d}", case_id=cur["case_id"], line_no=no,
                                        text=clean_text(line[4:]), question=question, tag_raw=tag_raw,
                                        tag_name=name, tag_num=num))
    return cases


def load_icpsr_card_image(path):
    raise NotImplementedError(
        "Real ICPSR 6148 data file not available when this project was written. Inspect the record layout "
        "(79-char card images; case boundaries; Q:/INT: markers; tag syntax) and implement a parser that returns "
        "the same structure as load_transcripts().")
