"""Generate a FABRICATED interview fixture for testing the pipeline.

*** EVERYTHING PRODUCED HERE IS SYNTHETIC. It is NOT ICPSR 6148 data and says nothing about real burglars. ***

Design (so the fixture is a meaningful test rather than a rubber stamp):
  * Transcripts mimic the *documented* structure: Q:/INT: lines, GOFER-style tag lines, some untagged answers,
    one fully untagged case, one case with consecutive INT lines (two speakers).
  * Each case is drawn from one of three HIDDEN tendency bundles (never named or exposed to the extractor),
    so clusters can exist; 25% of draws deviate from the bundle, and ~12% of dimensions are left unmentioned
    (missing information).
  * Some phrasings deliberately fall OUTSIDE the extraction lexicon (lower recall), and some are hard
    distractors (negations, behaviour attributed to another person) that a keyword extractor will get wrong.
  * A machine-readable ground truth is written separately and used only by evaluation/evaluation.py.
CAVEAT: the extractor lexicon and these templates were written by the same author, so scores measured on this
fixture are optimistic and test code correctness, not real-world validity.
"""
import json
import os
import random
import sys

sys.path.insert(0, os.path.dirname(__file__))
from vocabulary import C, DIMENSIONS, canonical_prop

N_CASES = 20
SEED = 6148
UNTAGGED_CASE = "S014"       # no GOFER tags at all
SPLIT_CASE = "S005"          # answers split across consecutive INT lines (two speakers)
DISTRACTOR_CASES = {"S003", "S008", "S013", "S017"}

HEADER = [
    "# ==========================================================================",
    "# SYNTHETIC TEST FIXTURE - FABRICATED DATA - NOT ICPSR 6148 - NOT REAL PEOPLE",
    "# Format assumed by src/data_loader.py: '=== CASE id ===', 'Q:' / 'INT:' lines,",
    "# and a GOFER-style tag line (e.g. <Motive 2>) placed immediately before the INT answer.",
    "# The real ICPSR file may differ; see README 'Adapting to the real data'.",
    "# ==========================================================================",
]


def t(text, *truths):
    return (text, list(truths))


# ---------------------------------------------------------------- template pools (text, truth tokens)
# token grammar: CID | !CID (explicit denial) | CID:steals | TIME | PCT   ({n}/{p} filled by generator)
P = {
 # motivation
 "M_Instrumental": [t("I needed money for the rent.", "M_Instrumental"), t("Bills were due and I was broke.", "M_Instrumental"),
                    t("I needed cash, plain and simple.", "M_Instrumental"), t("I couldn't cover what I owed and that was that.", "M_Instrumental")],
 "M_Expressive": [t("I was bored and wanted some excitement.", "M_Expressive"), t("It was a rush, I wanted to make something happen.", "M_Expressive"),
                  t("Just for fun, really.", "M_Expressive"), t("Nothing else was going on that week.", "M_Expressive")],
 "M_PeerInfluence": [t("My cousin talked me into it.", "M_PeerInfluence"), t("My friends wanted to do it so I went along with them.", "M_PeerInfluence"),
                     t("A friend asked me to come along.", "M_PeerInfluence"), t("Everybody around me was doing it.", "M_PeerInfluence")],
 "M_PresentedOpportunity": [t("The window was left open and I saw the chance.", "M_PresentedOpportunity"), t("I saw a chance and took it.", "M_PresentedOpportunity"),
                            t("It just came up.", "M_PresentedOpportunity"), t("It was just sitting there waiting for me.", "M_PresentedOpportunity")],
 "M_SubstanceInfluence": [t("I needed a fix.", "M_SubstanceInfluence"), t("I was high and wanted more dope.", "M_SubstanceInfluence"),
                          t("It was for my habit.", "M_SubstanceInfluence"), t("The money was going to the dealer anyway.", "M_SubstanceInfluence")],
 # approach
 "A_Opportunistic": [t("I did it there and then.", "A_Opportunistic"), t("It was on the spot, I didn't plan it.", "A_Opportunistic"),
                     t("I never planned it, I just did it right then.", "A_Opportunistic", "!A_Planned"), t("I just walked up to it.", "A_Opportunistic")],
 "A_Search": [t("I drove around looking for a place.", "A_Search"), t("We rode around until something looked right.", "A_Search"),
              t("I walked around the neighborhood looking for a house.", "A_Search")],
 "A_Planned": [t("I planned it a few days ahead.", "A_Planned"), t("I had it all figured out beforehand.", "A_Planned"),
               t("I set it up the week before.", "A_Planned"), t("I thought it through for a week.", "A_Planned")],
 # surveillance
 "S_ObservedProperty": [t("I watched the house for a couple of days.", "S_ObservedProperty"), t("I sat across the street in my car for an hour.", "S_ObservedProperty"),
                        t("I kept an eye on the place.", "S_ObservedProperty")],
 "S_CheckedOccupancy": [t("I knocked on the door to see if anybody was home.", "S_CheckedOccupancy"), t("I rang the bell first.", "S_CheckedOccupancy")],
 "S_InsiderInformation": [t("A guy told me about the house.", "S_InsiderInformation"), t("I got a tip from someone I know.", "S_InsiderInformation"),
                          t("An old friend of mine mentioned the place.", "S_InsiderInformation")],
 # cues sought
 "C_OccupantsAway": [t("Nobody was home, I could tell.", "C_OccupantsAway"), t("The family was out at work.", "C_OccupantsAway"),
                     t("They were on vacation.", "C_OccupantsAway"), t("I knew the place would be empty that afternoon.", "C_OccupantsAway")],
 "C_Cover": [t("Tall hedges hid the porch from the street.", "C_Cover"), t("A privacy fence blocked it from the street.", "C_Cover"),
             t("You couldn't see the porch from the road.", "C_Cover")],
 "C_AffluentArea": [t("It was a nice neighborhood with expensive cars.", "C_AffluentArea"), t("Well-off people, so good stuff inside.", "C_AffluentArea"),
                    t("The kind of area where people have a lot.", "C_AffluentArea")],
 "C_CloseToHome": [t("It was close to where I live.", "C_CloseToHome"), t("Right around the corner from my place.", "C_CloseToHome"),
                   t("Walking distance.", "C_CloseToHome")],
 # cues avoided
 "C_SignsOfOccupancy": [t("If the lights are on or somebody's home, I skip it.", "C_SignsOfOccupancy"), t("A car in the driveway means someone's there.", "C_SignsOfOccupancy")],
 "C_Dog": [t("I stay away from houses with a dog.", "C_Dog"), t("A barking dog is a no-go.", "C_Dog")],
 "!C_Dog": [t("There was no dog there.", "!C_Dog")],
 "C_Alarm": [t("I skip places that have an alarm.", "C_Alarm"), t("Security system signs, I skip those.", "C_Alarm")],
 "C_Locks": [t("Deadbolts and storm windows, forget it.", "C_Locks"), t("Heavy locks mean I move on.", "C_Locks")],
 "C_Neighbours": [t("Neighbors watching is a problem.", "C_Neighbours"), t("I avoid places where the neighbors can see.", "C_Neighbours")],
 "C_Passersby": [t("Too many people walking by.", "C_Passersby"), t("Passers-by will see you.", "C_Passersby")],
 "C_PolicePresence": [t("Police patrol the area a lot.", "C_PolicePresence"), t("Neighborhood watch signs, I stay away.", "C_PolicePresence"),
                      t("Too many cops on that street.", "C_PolicePresence")],
 "C_Deterioration": [t("Run-down places aren't worth it.", "C_Deterioration"), t("Boarded up houses have nothing in them.", "C_Deterioration")],
 # entry
 "E_ForcedDoor": [t("I kicked in the back door.", "E_ForcedDoor", "EP_RearOrSide"), t("I pried the door open with a screwdriver.", "E_ForcedDoor"),
                  t("I forced the door.", "E_ForcedDoor")],
 "E_BrokenWindow": [t("I broke a back window.", "E_BrokenWindow", "EP_RearOrSide"), t("I smashed the window by the porch.", "E_BrokenWindow"),
                    t("I put a rock through the glass.", "E_BrokenWindow")],
 "E_Unlocked": [t("The back door was unlocked.", "E_Unlocked", "EP_RearOrSide"), t("I just walked right in, it wasn't locked.", "E_Unlocked"),
                t("A window was left open.", "E_Unlocked"), t("Went in through the front door like I lived there.", "E_Unlocked", "EP_Front")],
 # search
 "SB_BedroomFirst": [t("I went straight to the master bedroom.", "SB_BedroomFirst"), t("Bedroom first.", "SB_BedroomFirst"), t("I headed for the bedroom.", "SB_BedroomFirst")],
 "SB_LivingAreaFirst": [t("I started in the living room.", "SB_LivingAreaFirst"), t("Living room first.", "SB_LivingAreaFirst")],
 "SB_QuickInOut": [t("I was in and out in about {n} minutes.", "SB_QuickInOut", "TIME"), t("I didn't stay long.", "SB_QuickInOut"),
                   t("I do it quickly.", "SB_QuickInOut"), t("Nobody has time to lose in there.", "SB_QuickInOut")],
 "SB_ExtendedStay": [t("I stayed way too long, about {n} minutes.", "SB_ExtendedStay", "TIME"), t("I hung around and watched TV for a while.", "SB_ExtendedStay"),
                     t("I took my time and made myself a sandwich.", "SB_ExtendedStay")],
 # items
 "I_Cash:seeks": [t("I look for cash first.", "I_Cash"), t("Money, that's what I go for.", "I_Cash")],
 "I_Cash:steals": [t("I came out with about two hundred in cash.", "I_Cash:steals")],
 "I_Jewelry:seeks": [t("I'm after jewelry and watches.", "I_Jewelry")],
 "I_Jewelry:steals": [t("I grabbed some rings and a gold chain.", "I_Jewelry:steals")],
 "I_Electronics:seeks": [t("Electronics, that's what I go for.", "I_Electronics")],
 "I_Electronics:steals": [t("I took a TV and a stereo.", "I_Electronics:steals"), t("I came out with a VCR.", "I_Electronics:steals")],
 "I_Firearms:seeks": [t("I'm looking for guns when I can find them.", "I_Firearms")],
 "I_Firearms:steals": [t("I took a pistol.", "I_Firearms:steals")],
 "I_Medication:seeks": [t("I looked for pills in the bathroom.", "I_Medication")],
 "I_Medication:steals": [t("I walked out with some pills.", "I_Medication:steals")],
 "IR_Portable": [t("Small stuff is easy to carry.", "IR_Portable"), t("It all fit in a pillowcase.", "IR_Portable"), t("Not much weight but it adds up.", "IR_Portable")],
 "IR_Resale": [t("It sells fast.", "IR_Resale"), t("Easy to sell, everybody wants it.", "IR_Resale")],
 "IR_HighValue": [t("It's worth the most.", "IR_HighValue"), t("Worth a lot for how small it is.", "IR_HighValue")],
 # disposal
 "D_Fence": [t("I sell to a fence.", "D_Fence"), t("A fence takes most of it and pays me about {p} percent.", "D_Fence", "PCT")],
 "D_Pawn": [t("Sometimes I pawn it.", "D_Pawn"), t("I take it to the pawnshop.", "D_Pawn")],
 "D_DirectSale": [t("I sold it on the street.", "D_DirectSale"), t("I sell to people in the bars.", "D_DirectSale")],
 "D_TradeForDrugs": [t("I traded it for dope.", "D_TradeForDrugs")],
 "D_Keeps": [t("I kept the stereo for myself.", "D_Keeps"), t("I gave some to my girlfriend.", "D_Keeps")],
 # risk
 "R_CertainCapture": [t("I was certain I would get caught.", "R_CertainCapture"), t("Sooner or later I was bound to get caught.", "R_CertainCapture"),
                      t("I knew they would catch me.", "R_CertainCapture")],
 "R_SomeChance": [t("There's always some chance of getting caught.", "R_SomeChance"), t("I figured I could get caught.", "R_SomeChance"), t("Maybe, who knows.", "R_SomeChance")],
 "R_NoChance": [t("No chance of getting caught, the way I do it.", "R_NoChance"), t("I wasn't going to get caught.", "R_NoChance")],
 "R_DidNotThink": [t("I didn't really think about it.", "R_DidNotThink"), t("Never thought about getting caught.", "R_DidNotThink")],
 "W_Worried": [t("I was worried the whole time.", "W_Worried"), t("I get nervous about getting caught.", "W_Worried")],
 "W_NotWorried": [t("I wasn't worried.", "W_NotWorried"), t("Not worried at all.", "W_NotWorried")],
 "DET_ArrestFear": [t("I'm afraid of going to prison.", "DET_ArrestFear"), t("I don't want to go back to jail.", "DET_ArrestFear")],
 "!DET_ArrestFear": [t("I'm not afraid of going to prison.", "!DET_ArrestFear")],
 "SE_Incarceration": [t("I figured prison.", "SE_Incarceration"), t("Probably jail time.", "SE_Incarceration"), t("They'd lock me up for a while.", "SE_Incarceration")],
 "SE_Probation": [t("Probably probation, since I'm young.", "SE_Probation"), t("A slap on the wrist.", "SE_Probation")],
 "K_OwnExperience": [t("I know from when I got arrested before.", "K_OwnExperience")],
 "K_OthersExperience": [t("My friends got caught, so I know.", "K_OthersExperience"), t("I heard about people getting picked up.", "K_OthersExperience")],
 "K_Media": [t("I read about it in the newspaper.", "K_Media"), t("You see it on the news.", "K_Media")],
 # substance
 "SU_Drugs": [t("I smoke crack most days.", "SU_Drugs"), t("I use weed now and then.", "SU_Drugs"), t("I use dope.", "SU_Drugs")],
 "!SU_Drugs": [t("I don't use drugs.", "!SU_Drugs"), t("I don't use drugs, but I drink a few beers.", "!SU_Drugs", "SU_Alcohol")],
 "SU_Alcohol": [t("I drink a few beers a day.", "SU_Alcohol")],
 "!SU_Alcohol": [t("I don't drink.", "!SU_Alcohol")],
 # co-offending
 "CO_Alone": [t("I mostly work alone.", "CO_Alone"), t("I was by myself.", "CO_Alone")],
 "CO_WithOthers": [t("I was with my cousin.", "CO_WithOthers"), t("Me and a friend did it.", "CO_WithOthers"), t("I go with my brother sometimes.", "CO_WithOthers")],
 "!CO_WithOthers": [t("I never work with others.", "!CO_WithOthers")],
}

# hidden tendency bundles (cid lists per profile slot). Never exposed outside this module.
BUNDLES = [
 dict(motivation=["M_Instrumental"], approach=["A_Planned"], surveillance=["S_ObservedProperty", "S_InsiderInformation"],
      cue_seek=["C_OccupantsAway", "C_Cover"], cue_avoid=["C_Dog", "C_Alarm", "C_Neighbours", "C_Locks"],
      entry=["E_ForcedDoor", "E_BrokenWindow"], search=["SB_BedroomFirst", "SB_QuickInOut"],
      item=["I_Cash", "I_Jewelry", "I_Electronics"], item_reason=["IR_Portable", "IR_HighValue"], disposal=["D_Fence", "D_Pawn"],
      risk=["R_SomeChance", "R_CertainCapture"], worry=["W_Worried"], sentence=["SE_Incarceration"],
      knowledge=["K_OwnExperience", "K_OthersExperience"], substance=["!SU_Drugs", "SU_Alcohol"], co=["CO_Alone"]),
 dict(motivation=["M_SubstanceInfluence", "M_Instrumental"], approach=["A_Opportunistic", "A_Search"], surveillance=["S_CheckedOccupancy"],
      cue_seek=["C_OccupantsAway", "C_CloseToHome"], cue_avoid=["C_SignsOfOccupancy", "C_Dog", "C_PolicePresence"],
      entry=["E_Unlocked", "E_BrokenWindow"], search=["SB_QuickInOut", "SB_LivingAreaFirst"],
      item=["I_Cash", "I_Electronics", "I_Medication"], item_reason=["IR_Resale"], disposal=["D_DirectSale", "D_TradeForDrugs"],
      risk=["R_DidNotThink", "R_NoChance"], worry=["W_NotWorried"], sentence=["SE_Probation"],
      knowledge=["K_OthersExperience"], substance=["SU_Drugs"], co=["CO_WithOthers", "CO_Alone"]),
 dict(motivation=["M_Expressive", "M_PeerInfluence", "M_PresentedOpportunity"], approach=["A_Search", "A_Opportunistic"], surveillance=["S_CheckedOccupancy"],
      cue_seek=["C_AffluentArea", "C_CloseToHome"], cue_avoid=["C_Passersby", "C_Neighbours", "C_Deterioration"],
      entry=["E_Unlocked", "E_ForcedDoor"], search=["SB_ExtendedStay", "SB_BedroomFirst"],
      item=["I_Electronics", "I_Firearms", "I_Cash"], item_reason=["IR_Resale", "IR_HighValue"], disposal=["D_DirectSale", "D_Keeps"],
      risk=["R_SomeChance", "R_NoChance"], worry=["W_NotWorried", "W_Worried"], sentence=["SE_Probation", "SE_Incarceration"],
      knowledge=["K_Media", "K_OthersExperience"], substance=["SU_Alcohol", "SU_Drugs"], co=["CO_WithOthers"]),
]
POOL_ALL = {
    "motivation": ["M_Instrumental", "M_Expressive", "M_PeerInfluence", "M_PresentedOpportunity", "M_SubstanceInfluence"],
    "approach": ["A_Opportunistic", "A_Search", "A_Planned"],
    "surveillance": ["S_ObservedProperty", "S_CheckedOccupancy", "S_InsiderInformation"],
    "cue_seek": ["C_OccupantsAway", "C_Cover", "C_AffluentArea", "C_CloseToHome"],
    "cue_avoid": ["C_SignsOfOccupancy", "C_Dog", "C_Alarm", "C_Locks", "C_Neighbours", "C_Passersby", "C_PolicePresence", "C_Deterioration"],
    "entry": ["E_ForcedDoor", "E_BrokenWindow", "E_Unlocked"],
    "search": ["SB_BedroomFirst", "SB_LivingAreaFirst", "SB_QuickInOut"],
    "item": ["I_Cash", "I_Jewelry", "I_Electronics", "I_Firearms", "I_Medication"],
    "item_reason": ["IR_Portable", "IR_Resale", "IR_HighValue"],
    "disposal": ["D_Fence", "D_Pawn", "D_DirectSale", "D_TradeForDrugs", "D_Keeps"],
    "risk": ["R_CertainCapture", "R_SomeChance", "R_NoChance", "R_DidNotThink"],
    "worry": ["W_Worried", "W_NotWorried"], "sentence": ["SE_Incarceration", "SE_Probation"],
    "knowledge": ["K_OwnExperience", "K_OthersExperience", "K_Media"],
    "substance": ["SU_Drugs", "!SU_Drugs", "SU_Alcohol", "!SU_Alcohol"], "co": ["CO_Alone", "CO_WithOthers"],
}
P_BUNDLE = 0.75     # probability that a draw follows the hidden bundle (lowered noise variant uses 0.97)
MULTI = dict(motivation=2, approach=1, surveillance=2, cue_seek=2, cue_avoid=3, entry=1, search=2, item=2, item_reason=1,
             disposal=2, risk=1, worry=1, sentence=1, knowledge=2, substance=2, co=1)


def pick(rng, bundle, slot, p_missing=0.12):
    if rng.random() < p_missing:
        return []
    k = rng.randint(1, MULTI[slot])
    out = []
    for _ in range(k):
        src = bundle[slot] if rng.random() < P_BUNDLE else POOL_ALL[slot]
        c = rng.choice(src)
        opposite = c[1:] if c.startswith("!") else "!" + c
        if c not in out and opposite not in out:
            out.append(c)
    return out


def render(rng, tokens, truths_out, frame, extra_neg=None):
    """Render sentences for a list of choice tokens; append truth keys; return text."""
    sents = []
    for tok in tokens:
        key = tok
        if tok.startswith("I_"):     # items: choose seeks / steals variant
            key = tok + (":steals" if rng.random() < 0.45 else ":seeks")
        text, truths = rng.choice(P[key])
        n = rng.randint(4, 40)
        p = rng.choice([20, 25, 30, 33, 40, 50])
        sents.append(text.format(n=n, p=p))
        for tr in truths:
            if tr == "TIME":
                truths_out.append((frame, "timeInsideMinutes", str(n), "affirmed"))
            elif tr == "PCT":
                truths_out.append((frame, "fencePercentOfValue", str(p), "affirmed"))
            else:
                neg = tr.startswith("!")
                steals = tr.endswith(":steals")
                cid = tr.lstrip("!").split(":")[0]
                prop = canonical_prop(cid, neg, steals)
                fr = "Offender" if DIMENSIONS[C[cid]["dim"]]["level"] == "offender" else frame
                truths_out.append((fr, prop, cid, "negated" if neg else "affirmed"))
    return sents


def generate(out_dir, p_bundle=0.75, stem="synthetic_interviews", truth_name="ground_truth.json", seed=SEED):
    global P_BUNDLE
    P_BUNDLE = p_bundle
    rng = random.Random(seed)
    lines = list(HEADER)
    truth = {}
    for i in range(1, N_CASES + 1):
        cid_case = f"S{i:03d}"
        b_idx = rng.randrange(3)
        bundle = BUNDLES[b_idx]
        T_ = []                 # truths
        L = [f"=== CASE {cid_case} ==="]
        untagged = cid_case == UNTAGGED_CASE
        split = cid_case == SPLIT_CASE
        tag_frame = lambda f: ("Typical" if untagged else f)       # frame rule for untagged cases (documented default)

        def block(question, tag, sentences):
            L.append(f"Q: {question}")
            if tag and not untagged:
                L.append(f"<{tag}>")
            if split and len(sentences) > 1:
                for s in sentences:
                    L.append(f"INT: {s}")
            else:
                L.append("INT: " + " ".join(sentences))

        # --- demographics (structured ground truth)
        age = rng.randint(15, 44); first = rng.randint(11, min(21, age - 1)); arrests = rng.choice([0, 0, 1, 2, 3, 5])
        sex = rng.choices(["Male", "Female"], [0.8, 0.2])[0]; marital = rng.choice(["single", "married", "divorced", "separated"])
        kids = rng.choice([0, 0, 1, 2, 3]); emp = rng.choice(["employed", "unemployed"])
        demo = dict(ageAtInterview=age, ageAtFirstBurglary=first, burglaryArrestCount=arrests, sex=sex,
                    maritalStatus=marital, hasDependentChildren=kids > 0, employmentStatus=emp)
        block("How old are you?", None, [rng.choice([f"I'm {age}.", f"{age} years old."])])
        block("What is your sex?", None, [sex + "."])
        block("What is your marital status?", None, [marital.capitalize() + "."])
        block("Do you have any dependent children?", None, ["No kids." if kids == 0 else f"{kids} kids."])
        block("Are you currently employed?", None, [rng.choice(["No, not at the moment.", "I got laid off.", "Not working right now."]) if emp == "unemployed"
                                                    else rng.choice(["Yeah, I do odd jobs.", "Part-time at a warehouse.", "Yes, full-time."])])
        block("Have you ever been arrested for residential burglary? If so, how many times?", None,
              ["Never." if arrests == 0 else f"{arrests} times."])
        block("About how old were you when you committed your first residential burglary?", None, [f"About {first}."])

        # --- substance (offender level)
        sub = pick(rng, bundle, "substance")
        drug_tok = [s for s in sub if s.lstrip("!") == "SU_Drugs"]
        alc_tok = [s for s in sub if s.lstrip("!") == "SU_Alcohol"]
        if drug_tok:
            s = render(rng, drug_tok, T_, "Offender")
            if cid_case in DISTRACTOR_CASES and cid_case == "S003":
                s.append("My friend uses crack, but I stay away from that.")          # distractor: attributed to someone else
            block("Have you ever used illegal drugs? Are you using now?", "Drugs", s)
        if alc_tok and not any(x[2] == "SU_Alcohol" for x in T_):
            block("Do you ever commit burglaries before or after drinking?", "Drink", render(rng, alc_tok, T_, "Offender"))

        # --- first burglary
        m1 = pick(rng, bundle, "motivation")
        if m1:
            block("Tell me about your first burglary. Why did you decide to do it?", "Motive 1", render(rng, m1, T_, tag_frame("First")))
        c1 = pick(rng, bundle, "co", p_missing=0.3)
        if c1:
            block("Were you alone on that first one?", "Group 1", render(rng, c1, T_, tag_frame("First")))
        # --- most recent burglary
        m2 = pick(rng, bundle, "motivation")
        if m2:
            block("Now the last burglary you were not caught for. How did the decision come about?", "Motive 2", render(rng, m2, T_, tag_frame("MostRecent")))
        ap = pick(rng, bundle, "approach", p_missing=0.05)
        if ap:
            ap = ap[:1]
            block("What happened after the decision had been reached?", "M.O.1", render(rng, ap, T_, tag_frame("MostRecent")))
        sv = pick(rng, bundle, "surveillance", p_missing=0.3)
        cs = pick(rng, bundle, "cue_seek", p_missing=0.15)
        if sv or cs:
            block("Why did you choose that particular house?", "Target 2", render(rng, sv + cs, T_, tag_frame("MostRecent")))
        en = pick(rng, bundle, "entry", p_missing=0.08)
        if en:
            s = render(rng, en[:1], T_, tag_frame("MostRecent"))
            if cid_case == "S008":
                s.append("My cousin broke a window once, but I never do that.")       # distractor
            block("How did you actually go about breaking in?", "Break", s)
        se = pick(rng, bundle, "search", p_missing=0.08)
        it = pick(rng, bundle, "item", p_missing=0.1)
        ir = pick(rng, bundle, "item_reason", p_missing=0.4)
        if se or it or ir:
            block("What happened after you got inside?", "Probe", render(rng, se + it + ir, T_, tag_frame("MostRecent")))
        if "SB_ExtendedStay" in se or rng.random() < 0.15:
            ext = ["SB_ExtendedStay"]
            block("Can you describe the last time you took an unnecessary risk?", "Stupid", render(rng, ext, T_, tag_frame("MostRecent")))
        rk = pick(rng, bundle, "risk", p_missing=0.1)
        if rk:
            block("Did you think about the chances of getting caught?", "Caught 2", render(rng, rk, T_, tag_frame("MostRecent")))
        wr = pick(rng, bundle, "worry", p_missing=0.1)
        if wr:
            s = render(rng, wr, T_, tag_frame("MostRecent"))
            roll = rng.random()
            if roll < 0.25:
                s += render(rng, ["DET_ArrestFear"], T_, tag_frame("MostRecent"))
            elif roll < 0.35:
                s += render(rng, ["!DET_ArrestFear"], T_, tag_frame("MostRecent"))
            block("How worried were you about getting caught and sentenced?", "Worried 2", s)
        sn = pick(rng, bundle, "sentence", p_missing=0.15)
        if sn:
            block("What kind of sentence did you expect if you were caught?", "Sentence 2", render(rng, sn, T_, tag_frame("MostRecent")))
        # typicality (Part 4)
        typical = rng.random() < 0.7
        if ap:
            block("Was that typical of how you usually go about it?", None,
                  [rng.choice(["Yes, pretty typical.", "That's how I usually do it."]) if typical else "Not really, normally I plan it more."])
            T_.append(("MostRecent", "reportedAsTypical", str(typical), "affirmed"))
        # --- general / typical
        ct = pick(rng, bundle, "cue_seek", p_missing=0.2)
        if ct:
            block("What kind of target do you look for?", "Target 3", render(rng, ct, T_, tag_frame("Typical")))
        ca = pick(rng, bundle, "cue_avoid", p_missing=0.1)
        if ca:
            ca_tok = list(ca)
            if rng.random() < 0.2:
                ca_tok.append("!C_Dog") if "C_Dog" not in ca_tok else None
            block("What kind of target do you avoid?", "Target 3", render(rng, ca_tok, T_, tag_frame("Typical")))
        kn = pick(rng, bundle, "knowledge", p_missing=0.2)
        if kn:
            block("How do you know your chances of being caught?", "Aware", render(rng, kn, T_, tag_frame("Typical")))
        ds = pick(rng, bundle, "disposal", p_missing=0.08)
        if ds:
            s = render(rng, ds, T_, tag_frame("Typical"))
            if cid_case == "S013":
                s.append("My cousin sells to a fence.")                               # distractor
            block("How do you usually dispose of the goods?", "Dispose", s)
        sp = pick(rng, bundle, "item", p_missing=0.5)
        if sp:                                                                      # untagged Q41 answer
            item = sp[0]; words = {"I_Cash": "cash", "I_Jewelry": "jewelry", "I_Electronics": "electronics", "I_Firearms": "guns", "I_Medication": "pills"}
            rs = rng.choice([("IR_Portable", "it's easy to carry"), ("IR_Resale", "it sells fast"), ("IR_HighValue", "it's worth the most")])
            L.append("Q: Do you specialize in stealing particular kinds of goods? Why?")
            L.append(f"INT: Mostly I go for {words[item]}, {rs[1]}.")
            T_.append(("Typical", canonical_prop(item), item, "affirmed")); T_.append(("Typical", "selectsItemBecause", rs[0], "affirmed"))
        co = pick(rng, bundle, "co", p_missing=0.15)
        if co:
            co_tok = ["!CO_WithOthers"] if (co == ["CO_Alone"] and rng.random() < 0.25) else co
            block("Do you ever commit burglaries with other people?", "Others", render(rng, co_tok, T_, tag_frame("Typical")))
        lines += L + [""]
        truth[cid_case] = dict(demographics=demo, facts=sorted(set(T_)), hidden_bundle=b_idx)
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, stem + ".txt"), "w") as f:
        f.write("\n".join(lines))
    with open(os.path.join(out_dir, truth_name), "w") as f:
        json.dump(truth, f, indent=1)
    return truth


if __name__ == "__main__":
    out = os.path.join(os.path.dirname(__file__), "..", "data", "synthetic")
    tr = generate(out)
    generate(out, p_bundle=0.97, stem="synthetic_lownoise", truth_name="ground_truth_lownoise.json", seed=SEED + 1)
    print(f"wrote {len(tr)} synthetic cases to {os.path.abspath(out)}")
