"""Single source of truth for the ontology schema and controlled vocabulary.

Everything here is derived from the ICPSR 6148 *documentation* (interview guide questions,
GOFER annotation tags, User Guide). Each term records the guide question / tag it is anchored to
(``ref``) so that no concept is invented without a documentary basis.

The same table drives (a) the OWL ontology, (b) the lexicon-based extractor and (c) the evaluation.
"""
BASE = "https://example.org/thief-behaviour/ontology#"   # placeholder namespace - replace before publishing
KG = "https://example.org/thief-behaviour/kg#"

# ---------------------------------------------------------------- classes: (name, parents, label, comment)
CLASSES = [
    ("BehaviouralConcept", [], "Behavioural concept", "Controlled-vocabulary concept describing something an interviewee reported."),
    ("Offender", [], "Offender", "An interviewed residential burglar, identified only by an anonymised identifier."),
    ("Account", [], "Account", "A reference frame within one interview (first burglary, most recent burglary, typical approach). Behavioural facts attach to an Account so that the same person can answer differently for different frames."),
    ("FirstBurglaryAccount", ["Account"], "First-burglary account", "Answers about the first residential burglary (guide Q26; GOFER tags numbered 1)."),
    ("MostRecentBurglaryAccount", ["Account"], "Most-recent-burglary account", "Answers about the most recent undetected burglary (guide Part 3)."),
    ("TypicalApproachAccount", ["Account"], "Typical-approach account", "Answers about the general / typical approach in the most recent period of offending (guide Parts 4-5)."),
    ("InterviewSource", [], "Interview source", "One interview transcript."),
    ("SourceSegment", [], "Source segment", "One response line (INT:) of a transcript, kept verbatim for traceability."),
    ("Evidence", [], "Evidence", "Link between an extracted fact and the exact text span in a source segment that supports it."),
    ("ExtractedFact", ["rdf:Statement"], "Extracted fact", "Reified statement carrying provenance, evidence type, polarity and confidence."),
    ("Motivation", ["BehaviouralConcept"], "Motivation", "Reason for committing a burglary (guide Q58, Q90)."),
    ("OffenceApproach", ["BehaviouralConcept"], "Offence approach", "What happened after the decision to offend (guide Q59)."),
    ("SurveillanceBehaviour", ["BehaviouralConcept"], "Surveillance / preparation behaviour", "Behaviour before the offence used to observe or learn about a target."),
    ("TargetQuality", ["BehaviouralConcept"], "Target quality", "Low risk / high reward / ease - the three framings used in the guide (Q60-61, Q80-83)."),
    ("TargetCue", ["BehaviouralConcept"], "Target or area cue", "An observable characteristic of an area or residence that the offender seeks or avoids."),
    ("OccupancyCue", ["TargetCue"], "Occupancy cue", "Cue about whether occupants are present."),
    ("ConcealmentCue", ["TargetCue"], "Concealment cue", "Cue about cover / visibility."),
    ("AreaCue", ["TargetCue"], "Area cue", "Cue about the neighbourhood (affluence, proximity, deterioration)."),
    ("DeterrentFactor", ["BehaviouralConcept"], "Deterrent factor", "Anything the interviewee reports as discouraging or preventing a burglary."),
    ("SecurityMeasureCue", ["TargetCue", "DeterrentFactor"], "Security measure", "Physical security: dog, alarm, locks."),
    ("ObserverCue", ["TargetCue", "DeterrentFactor"], "Observer / police presence", "Neighbours, passers-by, police or neighbourhood-watch presence."),
    ("EntryMethod", ["BehaviouralConcept"], "Entry method", "How the interviewee gained entry (guide Q63)."),
    ("ForcedEntry", ["EntryMethod"], "Forced entry", "Entry by force."),
    ("UnforcedEntry", ["EntryMethod"], "Unforced entry", "Entry through an unlocked or open point."),
    ("EntryPoint", ["BehaviouralConcept"], "Entry point", "Part of the dwelling used to enter."),
    ("SearchBehaviour", ["BehaviouralConcept"], "Search behaviour", "What the interviewee did after entering (guide Q64; GOFER <Probe>, <Stupid>)."),
    ("SearchOrder", ["SearchBehaviour"], "Search order", "Where the search started."),
    ("TimeOnSite", ["SearchBehaviour"], "Time on site", "Qualitative description of time spent inside."),
    ("ItemCategory", ["BehaviouralConcept"], "Item category", "Category of property sought or stolen."),
    ("ItemSelectionReason", ["BehaviouralConcept"], "Item selection reason", "Why particular items are chosen (guide Q42)."),
    ("DisposalMethod", ["BehaviouralConcept"], "Disposal method", "What happens to stolen goods (guide Q43-45)."),
    ("IntermediaryDisposal", ["DisposalMethod"], "Disposal via intermediary", "Fence or pawn."),
    ("DirectDisposal", ["DisposalMethod"], "Direct disposal", "Direct sale or trade."),
    ("RetentionOfGoods", ["DisposalMethod"], "Retention of goods", "Goods kept or given away."),
    ("RiskPerceptionLevel", ["BehaviouralConcept"], "Perceived chance of capture", "Guide Q65, Q84-85."),
    ("WorryState", ["BehaviouralConcept"], "Worry about capture", "Guide Q67."),
    ("ExpectedSentence", ["BehaviouralConcept"], "Expected sentence", "Guide Q66."),
    ("RiskKnowledgeSource", ["BehaviouralConcept"], "Source of risk knowledge", "Guide Q86 (<Aware>)."),
    ("SubstanceUse", ["BehaviouralConcept"], "Substance use", "Drug or alcohol use (guide Q22-24, Q46-54)."),
    ("CoOffendingArrangement", ["BehaviouralConcept"], "Co-offending arrangement", "Working alone or with others (guide Q55-57)."),
    ("BehaviouralPattern", [], "Behavioural pattern", "A data-derived group of behaviourally similar interviewees. Numbered, never given a personality label."),
    ("SimilarityAssessment", [], "Similarity assessment", "An explainable behavioural similarity between two interviewees. NOT evidence of co-offending or identity."),
]

# ---------------------------------------------------------------- properties
# (name, kind, domain, range, label, comment, characteristics, superprop)
U = "UNION(Offender,Account)"
PROPS = [
    ("hasAccount", "object", "Offender", "Account", "has account", "Links an offender to a reference frame.", [], None),
    ("belongsToOffender", "object", "Account", "Offender", "belongs to offender", "Inverse of hasAccount.", ["functional"], None),
    ("hasInterview", "object", "Offender", "InterviewSource", "has interview", "", [], None),
    ("hasMotivation", "object", "Account", "Motivation", "has motivation", "", [], "hasBehaviourConcept"),
    ("followsApproach", "object", "Account", "OffenceApproach", "follows approach", "", [], "hasBehaviourConcept"),
    ("performsSurveillance", "object", "Account", "SurveillanceBehaviour", "performs surveillance", "", [], "hasBehaviourConcept"),
    ("seeksCue", "object", "Account", "TargetCue", "seeks cue", "Cue the interviewee looked for.", [], "hasBehaviourConcept"),
    ("avoidsCue", "object", "Account", "TargetCue", "avoids cue", "Cue the interviewee avoided.", [], "hasBehaviourConcept"),
    ("emphasisesTargetQuality", "object", "Account", "TargetQuality", "emphasises target quality", "INFERRED from cues via cueIndicatesQuality.", [], "hasBehaviourConcept"),
    ("usesEntryMethod", "object", "Account", "EntryMethod", "uses entry method", "", [], "hasBehaviourConcept"),
    ("usesEntryPoint", "object", "Account", "EntryPoint", "uses entry point", "", [], "hasBehaviourConcept"),
    ("exhibitsSearchBehaviour", "object", "Account", "SearchBehaviour", "exhibits search behaviour", "", [], "hasBehaviourConcept"),
    ("seeksItem", "object", "Account", "ItemCategory", "seeks item", "Item reported as looked for / targeted.", [], "hasBehaviourConcept"),
    ("stealsItem", "object", "Account", "ItemCategory", "steals item", "Item reported as actually taken.", [], "hasBehaviourConcept"),
    ("selectsItemBecause", "object", "Account", "ItemSelectionReason", "selects item because", "", [], "hasBehaviourConcept"),
    ("disposesVia", "object", "Account", "DisposalMethod", "disposes via", "", [], "hasBehaviourConcept"),
    ("perceivesRisk", "object", "Account", "RiskPerceptionLevel", "perceives risk", "", [], "hasBehaviourConcept"),
    ("expressesWorry", "object", "Account", "WorryState", "expresses worry", "", [], "hasBehaviourConcept"),
    ("expectsSentence", "object", "Account", "ExpectedSentence", "expects sentence", "", [], "hasBehaviourConcept"),
    ("knowsRiskThrough", "object", "Account", "RiskKnowledgeSource", "knows risk through", "", [], "hasBehaviourConcept"),
    ("isDeterredBy", "object", "Account", "DeterrentFactor", "is deterred by", "Explicitly reported deterrent (e.g. fear of prison).", [], "hasBehaviourConcept"),
    ("worksWith", "object", "Account", "CoOffendingArrangement", "works with", "", [], "hasBehaviourConcept"),
    ("usesSubstance", "object", "Offender", "SubstanceUse", "uses substance", "", [], "hasBehaviourConcept"),
    ("statesAbsenceOf", "object", U, "BehaviouralConcept", "states absence of",
     "The interviewee EXPLICITLY denied this concept. Missing information is never encoded with this property.", [], None),
    ("hasBehaviourConcept", "object", U, "BehaviouralConcept", "has behaviour concept", "Super-property of the behavioural relations.", [], None),
    ("cueIndicatesQuality", "object", "TargetCue", "TargetQuality", "cue indicates quality",
     "Schema-level mapping taken from how guide Q80-83 groups example cues under low risk / high reward / ease.", [], None),
    ("exhibitsBehaviourPattern", "object", "Offender", "BehaviouralPattern", "exhibits behaviour pattern", "INFERRED by clustering.", [], None),
    ("hasDistinguishingConcept", "object", "BehaviouralPattern", "BehaviouralConcept", "has distinguishing concept", "", [], None),
    ("comparedOffender", "object", "SimilarityAssessment", "Offender", "compared offender", "", [], None),
    ("sharedConcept", "object", "SimilarityAssessment", "BehaviouralConcept", "shared concept", "", [], None),
    ("hasProvenance", "object", "ExtractedFact", "owl:Thing", "has provenance", "Super-property of hasEvidence and derivedFromFact.", [], None),
    ("hasEvidence", "object", "ExtractedFact", "Evidence", "has evidence", "", [], "hasProvenance"),
    ("derivedFromSegment", "object", "Evidence", "SourceSegment", "derived from segment", "", ["functional"], None),
    ("derivedFromFact", "object", "ExtractedFact", "ExtractedFact", "derived from fact", "Inference premise.", [], "hasProvenance"),
    ("fromInterview", "object", "SourceSegment", "InterviewSource", "from interview", "", ["functional"], None),
    # datatype
    ("anonymisedId", "datatype", "Offender", "xsd:string", "anonymised id", "", ["functional"], None),
    ("ageAtInterview", "datatype", "Offender", "xsd:integer", "age at interview", "", ["functional"], None),
    ("sex", "datatype", "Offender", "xsd:string", "sex", "", ["functional"], None),
    ("race", "datatype", "Offender", "xsd:string", "race", "Defined because the study recorded it; not populated in the synthetic fixture.", ["functional"], None),
    ("maritalStatus", "datatype", "Offender", "xsd:string", "marital status", "", ["functional"], None),
    ("hasDependentChildren", "datatype", "Offender", "xsd:boolean", "has dependent children", "", ["functional"], None),
    ("employmentStatus", "datatype", "Offender", "xsd:string", "employment status", "", ["functional"], None),
    ("ageAtFirstBurglary", "datatype", "Offender", "xsd:integer", "age at first burglary", "Guide Q25.", ["functional"], None),
    ("burglaryArrestCount", "datatype", "Offender", "xsd:integer", "burglary arrest count", "Guide Q10-11.", ["functional"], None),
    ("timeInsideMinutes", "datatype", "Account", "xsd:integer", "time inside (minutes)", "", [], None),
    ("fencePercentOfValue", "datatype", "Account", "xsd:integer", "fence percent of value", "Guide Q45.", [], None),
    ("reportedAsTypical", "datatype", "Account", "xsd:boolean", "reported as typical", "Guide Part 4.", [], None),
    ("isSyntheticRecord", "datatype", "InterviewSource", "xsd:boolean", "is synthetic record", "TRUE when the record is a fabricated test fixture.", ["functional"], None),
    ("caseId", "datatype", "SourceSegment", "xsd:string", "case id", "", [], None),
    ("lineNumber", "datatype", "SourceSegment", "xsd:integer", "line number", "", [], None),
    ("segmentText", "datatype", "SourceSegment", "xsd:string", "segment text", "Verbatim response text.", [], None),
    ("precedingQuestion", "datatype", "SourceSegment", "xsd:string", "preceding question", "", [], None),
    ("contextTag", "datatype", "SourceSegment", "xsd:string", "context tag", "GOFER tag in force for this segment, if any.", [], None),
    ("matchedText", "datatype", "Evidence", "xsd:string", "matched text", "Exact span that triggered the extraction.", [], None),
    ("evidenceType", "datatype", "ExtractedFact", "xsd:string", "evidence type", "'directlyStated' or 'inferred'.", ["functional"], None),
    ("polarity", "datatype", "ExtractedFact", "xsd:string", "polarity", "'affirmed' or 'negated' (explicit denial).", ["functional"], None),
    ("extractionMethod", "datatype", "ExtractedFact", "xsd:string", "extraction method", "", ["functional"], None),
    ("extractionConfidence", "datatype", "ExtractedFact", "xsd:decimal", "extraction confidence", "Heuristic 0-1 score, not a calibrated probability.", ["functional"], None),
    ("frameBasis", "datatype", "ExtractedFact", "xsd:string", "frame basis", "How the Account frame was determined.", [], None),
    ("factStatus", "datatype", "ExtractedFact", "xsd:string", "fact status", "'conflicting' when affirmed and negated statements co-occur.", [], None),
    ("similarityScore", "datatype", "SimilarityAssessment", "xsd:decimal", "similarity score", "Jaccard similarity over commonly observed dimensions.", ["functional"], None),
    ("commonDimensionCount", "datatype", "SimilarityAssessment", "xsd:integer", "common dimension count", "", ["functional"], None),
    ("basisNote", "datatype", "SimilarityAssessment", "xsd:string", "basis note", "", [], None),
    ("patternLabel", "datatype", "BehaviouralPattern", "xsd:string", "pattern label", "Neutral numbered label.", ["functional"], None),
    ("memberCount", "datatype", "BehaviouralPattern", "xsd:integer", "member count", "", ["functional"], None),
]

# ---------------------------------------------------------------- dimensions
# dim -> tags: GOFER tag names that licence the dimension; prop: property (None => resolved in code); level
DIMENSIONS = {
    "motivation":   dict(tags={"Motive", "Why?"}, prop="hasMotivation", level="account"),
    "approach":     dict(tags={"M.O."}, prop="followsApproach", level="account"),
    "surveillance": dict(tags={"Target", "M.O.", "Area"}, prop="performsSurveillance", level="account"),
    "cue":          dict(tags={"Area", "Target"}, prop=None, level="account"),          # seeksCue / avoidsCue by concept role
    "entry":        dict(tags={"Break"}, prop="usesEntryMethod", level="account"),
    "entry_point":  dict(tags={"Break"}, prop="usesEntryPoint", level="account"),
    "search":       dict(tags={"Probe", "Stupid"}, prop="exhibitsSearchBehaviour", level="account"),
    "item":         dict(tags={"Probe"}, prop=None, level="account"),                    # seeksItem / stealsItem by verb
    "item_reason":  dict(tags={"Probe"}, prop="selectsItemBecause", level="account"),
    "disposal":     dict(tags={"Dispose"}, prop="disposesVia", level="account"),
    "risk_level":   dict(tags={"Caught"}, prop="perceivesRisk", level="account"),
    "worry":        dict(tags={"Worried", "Owner"}, prop="expressesWorry", level="account"),
    "sentence":     dict(tags={"Sentence"}, prop="expectsSentence", level="account"),
    "knowledge":    dict(tags={"Aware"}, prop="knowsRiskThrough", level="account"),
    "deterrent":    dict(tags={"Worried", "Sentence", "Caught", "Stop?"}, prop="isDeterredBy", level="account"),
    "substance":    dict(tags={"Drugs", "Drink"}, prop="usesSubstance", level="offender"),
    "co_offending": dict(tags={"Others", "Group"}, prop="worksWith", level="account"),
}

# ---------------------------------------------------------------- concepts
# id -> dim, cls, label, ref (guide anchor), pats (regexes), optional role/quality (cues), neg (False => pattern encodes own negation)
C = {}
def add(cid, dim, cls, label, ref, pats, **extra):
    C[cid] = dict(dim=dim, cls=cls, label=label, ref=ref, pats=pats, **extra)

# Motivation (Q58 categories)
add("M_Instrumental", "motivation", "Motivation", "Instrumental / financial need", "Q58 option 1; <Motive>",
    [r"need(ed)? (the |some )?(money|cash)", r"\bbills\b", r"\brent\b", r"\bbroke\b", r"\bfor food\b"])
add("M_Expressive", "motivation", "Motivation", "Expressive (excitement)", "Q58 option 2; Q90",
    [r"\bexcitement\b", r"\bbored\b", r"\ba rush\b", r"make something happen", r"\bfor fun\b"])
add("M_PeerInfluence", "motivation", "Motivation", "Influence of others", "Q58 option 3",
    [r"(friends?|cousin|brother|boys) (talked|wanted|asked|said)", r"(talked|pushed|pressured) me into", r"went along with"])
add("M_PresentedOpportunity", "motivation", "Motivation", "Presented opportunity", "Q58 option 4",
    [r"saw (a|the) chance", r"\bopportunity\b", r"just (came|happened) up", r"left (it|the window|the door) open"])
add("M_SubstanceInfluence", "motivation", "Motivation", "Influence of alcohol / drugs", "Q58 option 5",
    [r"needed (a )?(fix|hit)\b", r"was (high|drunk)", r"for my habit", r"wanted (more )?(dope|drugs)", r"\bhabit\b"])
# Approach (Q59)
add("A_Opportunistic", "approach", "OffenceApproach", "Opportunistic offence", "Q59 option 1; <M.O.>",
    [r"there and then", r"on the spot", r"right then", r"spur of the moment"])
add("A_Search", "approach", "OffenceApproach", "Search offence (located a target)", "Q59 option 2",
    [r"drove around", r"walked around", r"rode around", r"looking for (a|some) (place|house|target)"])
add("A_Planned", "approach", "OffenceApproach", "Planned offence", "Q59 option 3",
    [r"planned (it|this|everything)", r"had it (all )?figured", r"set it up"])
# Surveillance / preparation
add("S_ObservedProperty", "surveillance", "SurveillanceBehaviour", "Observed the property", "Q59/Q61; <Target>",
    [r"watched (the|that) (house|place)", r"sat (across|outside)", r"sat in (the|my) car", r"kept an eye on", r"staked out"])
add("S_CheckedOccupancy", "surveillance", "SurveillanceBehaviour", "Checked whether anyone was home", "Q61; <Target>",
    [r"knocked on the door", r"rang the (door ?)?bell", r"called the house"])
add("S_InsiderInformation", "surveillance", "SurveillanceBehaviour", "Used information from another person", "Q38 ('tipster'); <Target>",
    [r"\ba tip\b", r"tipster", r"(somebody|someone|a guy|a friend) told me"])
# Cues (Q80-83)
add("C_OccupantsAway", "cue", "OccupancyCue", "Occupants away", "Q82 'signs that occupants are away'",
    [r"nobody (was )?(home|there)\b", r"no ?one (was )?(home|there)\b", r"(family|they|owners?) (was|were) (away|out)", r"\bat work\b", r"\bon vacation\b", r"gone for the day"],
    role="seek", quality="RiskMinimisation")
add("C_Cover", "cue", "ConcealmentCue", "Cover / concealment", "Q82 'cover'; Q83 'overlooked at back or side'",
    [r"\bhedges?\b", r"\bbushes\b", r"\btrees\b", r"privacy fence", r"blocked (it )?from the street"], role="seek", quality="RiskMinimisation")
add("C_AffluentArea", "cue", "AreaCue", "Affluent area", "Q80 'signs of gentrification'",
    [r"nice (neighborhood|area)", r"rich (area|people|neighborhood)", r"well[- ]off", r"expensive (cars?|houses?|homes?)", r"affluent"],
    role="seek", quality="RewardMaximisation")
add("C_CloseToHome", "cue", "AreaCue", "Close to home", "Q60 'ease (e.g. close-by)'",
    [r"close to (home|where I live)", r"right around the corner", r"walking distance", r"near (my|where I)"], role="seek", quality="EaseOfAccess")
add("C_SignsOfOccupancy", "cue", "OccupancyCue", "Signs of occupancy", "Q83 'signs of occupancy'",
    [r"somebody'?s home", r"lights? (are )?on", r"cars? in the driveway", r"\btv on\b"], role="avoid", quality="RiskMinimisation")
add("C_Dog", "cue", "SecurityMeasureCue", "Dog present", "Q83 'presence of a dog'", [r"\bdogs?\b"], role="avoid", quality="RiskMinimisation")
add("C_Alarm", "cue", "SecurityMeasureCue", "Alarm present", "Q83 'presence of an alarm'",
    [r"\balarms?\b", r"security (system|sign)s?"], role="avoid", quality="RiskMinimisation")
add("C_Locks", "cue", "SecurityMeasureCue", "Locks / storm windows", "Q83 'window/door locks, storm windows'",
    [r"deadbolts?", r"(good|heavy) locks?", r"storm windows?"], role="avoid", quality="EaseOfAccess")
add("C_Neighbours", "cue", "ObserverCue", "Neighbours present", "Q83 'presence of neighbors'",
    [r"\bneighbou?rs?\b"], role="avoid", quality="RiskMinimisation")
add("C_Passersby", "cue", "ObserverCue", "Passers-by", "Q83 'passers-by'",
    [r"people walking", r"passers-?by", r"\btraffic\b"], role="avoid", quality="RiskMinimisation")
add("C_PolicePresence", "cue", "ObserverCue", "Police / neighbourhood-watch presence", "Q81 'neighborhood watch areas, police patrols'",
    [r"neighborhood watch", r"police (patrol|car|cruising)", r"cops (driving|patrolling|around)"], role="avoid", quality="RiskMinimisation")
add("C_Deterioration", "cue", "AreaCue", "Deteriorated / vacant property", "Q81 'signs of deterioration'",
    [r"run[- ]?down", r"\bboarded\b", r"\bvacant\b"], role="avoid", quality="RewardMaximisation")
# Entry (Q63)
add("E_ForcedDoor", "entry", "ForcedEntry", "Forced a door", "Q63; <Break>",
    [r"kicked (in |open )?the (back |front |side )?door", r"pried (open )?the (back |front )?door", r"forced the (back |front )?door"])
add("E_BrokenWindow", "entry", "ForcedEntry", "Broke a window", "Q63; <Break>",
    [r"broke (a|the) (back |side |basement )?window", r"smashed (a|the) window"])
add("E_Unlocked", "entry", "UnforcedEntry", "Entered through unlocked / open point", "Q63; <Break>",
    [r"\bunlocked\b", r"wasn'?t locked", r"walked right in", r"(window|door) was left open"])
add("EP_Front", "entry_point", "EntryPoint", "Front of dwelling", "Q63; <Break>", [r"front (door|window)"])
add("EP_RearOrSide", "entry_point", "EntryPoint", "Rear or side of dwelling", "Q63; <Break>",
    [r"around (to )?the back", r"back (door|window)", r"side (door|window)", r"basement window"])
# Search (Q64, <Probe>, <Stupid>)
add("SB_BedroomFirst", "search", "SearchOrder", "Bedroom searched first", "Q64; <Probe>",
    [r"straight (to|for) the (master )?bedroom", r"bedroom first", r"started (in|with) the (master )?bedroom", r"head(ed)? (straight )?(to|for) the (master )?bedroom"])
add("SB_LivingAreaFirst", "search", "SearchOrder", "Living area searched first", "Q64; <Probe>",
    [r"started (in|with) the (living room|front room|den)", r"(living room|front room|den) first"])
add("SB_QuickInOut", "search", "TimeOnSite", "Quick in-and-out", "Q64; Q89",
    [r"in and out", r"didn'?t (stay|waste) (long|time)", r"\bquickly\b", r"few minutes", r"time limit"])
add("SB_ExtendedStay", "search", "TimeOnSite", "Unnecessarily extended stay", "Q89 'staying inside too long'; <Stupid>",
    [r"stayed (way )?too long", r"hung around", r"took my time", r"made (myself )?a (sandwich|drink)", r"watched tv"])
# Items (Q41-42, study overview)
add("I_Cash", "item", "ItemCategory", "Cash", "Overview 'items sought'; Q41", [r"\b(cash|money)\b"])
add("I_Jewelry", "item", "ItemCategory", "Jewelry", "Overview 'items sought'; Q41", [r"\b(jewelry|gold|rings?|watch(es)?)\b"])
add("I_Electronics", "item", "ItemCategory", "Electronics", "Overview 'items sought'; Q41",
    [r"(?<!watched )(?<!watching )\b(tvs?|televisions?|stereos?|vcrs?|electronics|cameras?|radios?|walkman)\b"])
add("I_Firearms", "item", "ItemCategory", "Firearms", "Overview 'items sought'; Q41", [r"\b(guns?|firearms?|pistols?|handguns?)\b"])
add("I_Medication", "item", "ItemCategory", "Medication", "Overview 'items sought'; Q41", [r"\b(pills|prescriptions?|medications?|medicine)\b"])
add("IR_Portable", "item_reason", "ItemSelectionReason", "Easy to carry", "Q42", [r"easy to carry", r"fit in (a|my) (bag|pillowcase)", r"small (stuff|things|items)"])
add("IR_Resale", "item_reason", "ItemSelectionReason", "Easy to resell", "Q42", [r"easy to sell", r"sells? (fast|quick)", r"everybody wants"])
add("IR_HighValue", "item_reason", "ItemSelectionReason", "High value", "Q42", [r"worth (a lot|the most|more)", r"\bvaluable\b"])
# Disposal (Q43-45)
add("D_Fence", "disposal", "IntermediaryDisposal", "Sells to a fence", "Q43 option 1; <Dispose>",
    [r"(?<!privacy )(?<!wooden )(?<!chain-link )\bfences?\b", r"\bfenced\b"])
add("D_Pawn", "disposal", "IntermediaryDisposal", "Pawns goods", "Q43 option 3 'other'", [r"\bpawn(ed|shop)?\b"])
add("D_DirectSale", "disposal", "DirectDisposal", "Sells directly", "Q43 option 2",
    [r"sold (it |them )?(directly|on the street|in (the )?bars?)", r"sell (it |them )?(on the street|in (the )?bars?)", r"sell to (people|friends|folks|neighbors)"])
add("D_TradeForDrugs", "disposal", "DirectDisposal", "Trades goods for drugs", "Q43 option 3 'other'", [r"traded (it|them|the \w+) for (dope|drugs|crack)"])
add("D_Keeps", "disposal", "RetentionOfGoods", "Keeps or gives away goods", "Q43 option 3 'other'",
    [r"kept (it|the \w+|some|them)", r"gave (it |some )?to my (mother|girlfriend|family)"])
# Risk (Q65-67, Q84-86)  neg=False: pattern encodes its own negation / a negation lookbehind
add("R_CertainCapture", "risk_level", "RiskPerceptionLevel", "Certain to be caught", "Q65 option 1",
    [r"(certain|bound|sure)\b.{0,25}\b(get|be) caught"], neg=False)
add("R_SomeChance", "risk_level", "RiskPerceptionLevel", "Some chance of capture", "Q65 option 2", [r"some chance", r"could get caught", r"might get caught"], neg=False)
add("R_NoChance", "risk_level", "RiskPerceptionLevel", "No chance of capture", "Q65 option 3",
    [r"\bno chance\b", r"wasn'?t going to get caught", r"couldn'?t get caught"], neg=False)
add("R_DidNotThink", "risk_level", "RiskPerceptionLevel", "Did not think about it", "Q65 option 4", [r"didn'?t (really )?think about", r"never thought about"], neg=False)
add("W_Worried", "worry", "WorryState", "Worried", "Q67 option 1",
    [r"(?<!not )(?<!n't )\bworried\b", r"nervous about (getting )?caught"], neg=False)
add("W_NotWorried", "worry", "WorryState", "Not worried", "Q67 option 2", [r"not worried", r"n'?t worried", r"didn'?t worry", r"never worried"], neg=False)
add("SE_Incarceration", "sentence", "ExpectedSentence", "Expected incarceration", "Q66 option 1", [r"\bprison\b", r"\bjail\b", r"lock(ed)? me up"])
add("SE_Probation", "sentence", "ExpectedSentence", "Expected probation", "Q66 option 2", [r"\bprobation\b"])
add("K_OwnExperience", "knowledge", "RiskKnowledgeSource", "Own experience", "Q86 option 1",
    [r"when I got (caught|arrested)", r"been (caught|arrested) before", r"my own (experience|arrest)"])
add("K_OthersExperience", "knowledge", "RiskKnowledgeSource", "Experience of others", "Q86 option 2",
    [r"friends? (got|were) (caught|arrested|locked)", r"saw (people|guys) get (caught|arrested)", r"heard (about|of) (people|guys)"])
add("K_Media", "knowledge", "RiskKnowledgeSource", "Media reports", "Q86 option 3", [r"newspaper", r"\bthe news\b"])
add("DET_ArrestFear", "deterrent", "DeterrentFactor", "Fear of arrest / prison", "Q67; Q94",
    [r"afraid of (going to )?(jail|prison)", r"don'?t want to go (back )?to (jail|prison)", r"scared of (jail|prison)"])
# Substance (Q22-24, Q46-54)
add("SU_Drugs", "substance", "SubstanceUse", "Illegal drug use", "Q22/Q46; <Drugs>",
    [r"use[sd]? (weed|dope|crack|cocaine|heroin|pot|drugs)", r"smoke[sd]? (crack|weed|pot)", r"\bhabit\b"])
add("SU_Alcohol", "substance", "SubstanceUse", "Alcohol use", "Q52; <Drink>", [r"\bdrink(s|ing)?\b", r"\bbeers?\b", r"\bliquor\b"])
# Co-offending (Q55-57)
add("CO_Alone", "co_offending", "CoOffendingArrangement", "Works alone", "Q55-56; <Others>", [r"\balone\b", r"by myself", r"on my own"])
add("CO_WithOthers", "co_offending", "CoOffendingArrangement", "Works with others", "Q55-57; <Others>; <Group>",
    [r"with (my |a )?(cousin|friends?|brother|partner|boys|girlfriend)", r"with (other (people|guys)|others)", r"me and (a|my) \w+"])

TARGET_QUALITIES = {
    "RiskMinimisation": ("Risk minimisation (low risk)", "Q60-61, Q82-83 'low risk'"),
    "RewardMaximisation": ("Reward maximisation (high reward)", "Q60-61, Q82-83 'high reward'"),
    "EaseOfAccess": ("Ease of access (ease)", "Q60-61, Q82-83 'ease'"),
}

def concepts_in(dim):
    return [k for k, v in C.items() if v["dim"] == dim]

# Feature dimensions used for similarity (cue split into seek/avoid)
FEATURE_DIMS = ["motivation", "approach", "surveillance", "cue_seek", "cue_avoid", "entry", "entry_point", "search",
                "item", "item_reason", "disposal", "risk_level", "worry", "sentence", "knowledge", "deterrent",
                "substance", "co_offending"]


# ---------------------------------------------------------------- shared helpers
FRAMES = {"First": "FirstBurglaryAccount", "MostRecent": "MostRecentBurglaryAccount", "Typical": "TypicalApproachAccount"}

def canonical_prop(cid, negated=False, steals=False):
    """Property used to represent a concept (shared by extractor and the synthetic-truth generator)."""
    if negated:
        return "statesAbsenceOf"
    c = C[cid]
    if c["dim"] == "cue":
        return "seeksCue" if c["role"] == "seek" else "avoidsCue"
    if c["dim"] == "item":
        return "stealsItem" if steals else "seeksItem"
    return DIMENSIONS[c["dim"]]["prop"]

def feature_dim(cid, prop):
    """Dimension name used for similarity features."""
    d = C[cid]["dim"]
    if d == "cue":
        return "cue_seek" if prop == "seeksCue" else "cue_avoid"
    return d
