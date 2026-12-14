"""Text normalisation, GOFER tag parsing, sentence splitting and frame resolution."""
import re

TAG_PARSE = re.compile(r"^<\s*([A-Za-z.?]+?)\s*(\d)?\s*>$")


def clean_text(s):
    s = re.sub(r"\s+", " ", s).strip()
    return s            # '[expletive removed]' placeholders (ICPSR) are kept verbatim; nothing is deleted


def parse_tag(raw):
    """'<Motive 2>' -> ('Motive', 2); '<M.O.1>' -> ('M.O.', 1); '<Why?>' -> ('Why?', None); None -> (None, None)."""
    if not raw:
        return None, None
    m = TAG_PARSE.match(raw.strip())
    if not m:
        return None, None
    return m.group(1), (int(m.group(2)) if m.group(2) else None)


def split_sentences(text):
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]


_RECENT_UNNUMBERED = {"Break", "Probe", "Feel", "Owner", "Stupid"}


def resolve_frame(tag_name, tag_num):
    """Map a GOFER tag to an account frame. Returns (frame, basis).

    Numbered tags follow Appendix 2 of the codebook (1 = first burglary, 2 = most recent, 3/4 = general), except
    <M.O.> where the legend defines 1 = most recent, 2 = generally/typically. Un-numbered tags that the guide ties to
    the most-recent-burglary questions (Q63-64, Q89) are assigned MostRecent; other un-numbered tags and untagged
    text are assigned Typical (general). The basis is recorded so the assumption stays visible."""
    if tag_name is None:
        return "Typical", "defaultGeneral(untagged)"
    if tag_name == "M.O.":
        return ("MostRecent" if tag_num == 1 else "Typical"), "tagLegend(M.O.)"
    if tag_num is not None:
        return {1: "First", 2: "MostRecent"}.get(tag_num, "Typical"), "tagNumber"
    if tag_name in _RECENT_UNNUMBERED:
        return "MostRecent", "inferredFromGuide(Q63-64,Q89)"
    return "Typical", "inferredFromGuide(general)"
