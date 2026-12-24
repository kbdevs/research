#!/usr/bin/env python3
"""
Full empirical analysis for Paper #3:
"Can patient reviews predict new uses for existing drugs?"

Reads tracked dataset under data/drug/reviews-*.csv.gz (501,411 rows) and writes
locked, reproducible aggregate results to papers/drug-repurposing/data/drug_repurposing_results.json.

Strict leakage rules:
- Every historical FDA supplemental-approval benchmark pair is evaluated strictly
  on reviews dated BEFORE the FDA approval date (and also split before/after the
  pivotal Phase 3 readout date to separate organic patient discovery from trial
  awareness spillover).
- Zero manual tuning on post-approval data; all comparator baselines use matched
  same-indication drug classes inside the identical pre-approval calendar window.
"""

from __future__ import annotations

import collections
import csv
import datetime as dt
import glob
import gzip
import json
import math
import pathlib
import re
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from scipy import stats
from sklearn.metrics import average_precision_score, roc_auc_score


REPO_ROOT = pathlib.Path(__file__).resolve().parents[3]
PAPER_ROOT = pathlib.Path(__file__).resolve().parents[1]
DATA_GLOB = str(REPO_ROOT / "data/drug/reviews-*.csv.gz")
OUT_JSON = PAPER_ROOT / "data/drug_repurposing_results.json"

# Scraper boilerplate detector discovered during raw data audit.
BOILERPLATE_RE = re.compile(
    r"(?:User Reviews\s*&\s*Ratings\s*\(Page\s*\d+\)|Taken for (?:less than|more than|\d+))",
    re.I,
)

# Brand -> canonical generic normalization for key benchmark / frontier drugs
# (only applied when exact drug string matches known brand or salt variants).
DRUG_ALIASES = {
    "ozempic": "semaglutide",
    "wegovy": "semaglutide",
    "rybelsus": "semaglutide",
    "victoza": "liraglutide",
    "saxenda": "liraglutide",
    "mounjaro": "tirzepatide",
    "zepbound": "tirzepatide",
    "trulicity": "dulaglutide",
    "byetta": "exenatide",
    "bydureon": "exenatide",
    "wellbutrin": "bupropion",
    "wellbutrin xl": "bupropion",
    "wellbutrin sr": "bupropion",
    "zyban": "bupropion",
    "topamax": "topiramate",
    "trokendi xr": "topiramate",
    "cymbalta": "duloxetine",
    "vyvanse": "lisdexamfetamine",
    "cialis": "tadalafil",
    "viagra": "sildenafil",
    "inderal": "propranolol",
    "inderal la": "propranolol",
    "rogaine": "minoxidil",
    "propecia": "finasteride",
    "proscar": "finasteride",
    "seroquel": "quetiapine",
    "seroquel xr": "quetiapine",
    "jardiance": "empagliflozin",
    "farxiga": "dapagliflozin",
    "invokana": "canagliflozin",
    "neurontin": "gabapentin",
    "lyrica": "pregabalin",
    "aldactone": "spironolactone",
    "glucophage": "metformin",
    "catapres": "clonidine",
    "kapvay": "clonidine",
    "revia": "naltrexone",
    "vivitrol": "naltrexone",
    "provigil": "modafinil",
    "gocovri": "amantadine",
    "symmetrel": "amantadine",
    "remeron": "mirtazapine",
    "zyprexa": "olanzapine",
    "actos": "pioglitazone",
    "januvia": "sitagliptin",
    "glipizide xl": "glipizide",
    "amaryl": "glimepiride",
    "lantus": "insulin glargine",
    "zoloft": "sertraline",
    "lexapro": "escitalopram",
    "celexa": "citalopram",
    "prozac": "fluoxetine",
    "effexor": "venlafaxine",
    "effexor xr": "venlafaxine",
    "imitrex": "sumatriptan",
    "elavil": "amitriptyline",
    "buspar": "buspirone",
    "desyrel": "trazodone",
    "abilify": "aripiprazole",
    "risperdal": "risperidone",
    "strattera": "atomoxetine",
    "concerta": "methylphenidate",
    "ritalin": "methylphenidate",
    "adderall": "amphetamine / dextroamphetamine",
    "levitra": "vardenafil",
    "lisinopril": "lisinopril",
    "losartan": "losartan",
    "amlodipine": "amlodipine",
    "metoprolol": "metoprolol",
    "atenolol": "atenolol",
}

# Known launch years for modern drugs to audit impossible pre-launch scrape dates.
LAUNCH_YEARS = {
    "semaglutide": 2018,
    "tirzepatide": 2022,
    "empagliflozin": 2014,
    "dapagliflozin": 2014,
    "canagliflozin": 2013,
    "liraglutide": 2010,
    "dulaglutide": 2014,
    "lisdexamfetamine": 2007,
}

# Polarity-aware therapeutic endpoint lexicons:
# Each endpoint has:
#   naive_re: broad topic match (vulnerable to side-effect polarity confusion)
#   benefit_re: explicit positive therapeutic benefit expression
#   adverse_re: explicit negative / worsening expression (excluded from positive benefit)
#   cond_re: condition-tag regex for Channel B (off-label tag emergence)
ENDPOINTS: Dict[str, Dict[str, Any]] = {
    "weight_loss": {
        "label": "Weight loss / appetite suppression",
        "perceptible": True,
        "naive_re": re.compile(
            r"\b(?:weight|pounds|lbs|kilos|kg|appetite|craving|hunger|hungry|overweight|obesity|obese|scale)\b",
            re.I,
        ),
        "benefit_re": re.compile(
            r"(?:"
            r"\b(?:lost|lose|losing|dropped|shed|down)\s+(?:about\s+|around\s+|over\s+|nearly\s+|almost\s+)?(?:\d+(?:\.\d+)?\s*(?:lbs?|pounds?|kg|kilos?)|weight|some weight|a lot of weight)\b"
            r"|\bweight\s+(?:loss|dropped|fell|came off|is down|went down)\b"
            r"|\b(?:no|less|reduced|decreased|curbed|suppressed|zero|killed|lower)\s+(?:appetite|cravings?|hunger|food noise)\b"
            r"|\bappetite\s+(?:is\s+)?(?:gone|down|decreased|reduced|suppressed|curbed|less|smaller)\b"
            r"|\b(?:eat|eating)\s+(?:much\s+)?less\b"
            r"|\bhelped\s+(?:me\s+)?lose\s+weight\b"
            r")",
            re.I,
        ),
        "adverse_re": re.compile(
            r"(?:"
            r"\b(?:gained|gain|gaining|put on|packed on)\s+(?:about\s+|around\s+|over\s+)?(?:\d+(?:\.\d+)?\s*(?:lbs?|pounds?|kg)|weight|a lot of weight|so much weight)\b"
            r"|\bweight\s+gain\b"
            r"|\b(?:increased|ravenous|insatiable|huge)\s+appetite\b"
            r"|\bno\s+weight\s+loss\b|\bhaven'?t\s+lost\s+(?:any\s+)?weight\b|\bdid\s*n'?t\s+lose\s+(?:any\s+)?weight\b"
            r")",
            re.I,
        ),
        "cond_re": re.compile(r"weight\s*loss|obes|overweight|dietary", re.I),
    },
    "binge_eating": {
        "label": "Binge eating / compulsive eating control",
        "perceptible": True,
        "naive_re": re.compile(
            r"\b(?:binge|binging|bingeing|overeating|craving|cravings|appetite|food\s+obsession|compulsive\s+eating|snacking)\b",
            re.I,
        ),
        "benefit_re": re.compile(
            r"(?:"
            r"\b(?:stopped?|no\s+more|less|reduced|curbed|helped(?:\s+my)?|eliminated|ended)\s+(?:the\s+)?(?:binge|binging|bingeing|overeating|compulsive\s+eating|emotional\s+eating|snacking|cravings?)\b"
            r"|\b(?:no|less|reduced|suppressed|curbed|zero)\s+(?:appetite|cravings?|urge\s+to\s+eat|food\s+thoughts)\b"
            r"|\bdo(?:n'?t|\s+not)\s+(?:binge|overeat|think\s+about\s+food)\b"
            r"|\bappetite\s+(?:suppressant|suppression|is\s+gone|decreased|reduced)\b"
            r")",
            re.I,
        ),
        "adverse_re": re.compile(
            r"\b(?:binge\s+at\s+night|rebound\s+binge|worse\s+binging|starving\s+when\s+it\s+wears\s+off|crash\s+and\s+binge)\b",
            re.I,
        ),
        "cond_re": re.compile(r"binge\s*eating", re.I),
    },
    "chronic_pain": {
        "label": "Chronic musculoskeletal / neuropathic pain relief",
        "perceptible": True,
        "naive_re": re.compile(
            r"\b(?:pain|fibromyalgia|arthritis|back\s+pain|joint\s+pain|aches?|neuropathy|sciatica|soreness)\b",
            re.I,
        ),
        "benefit_re": re.compile(
            r"(?:"
            r"\b(?:pain|aches?|fibromyalgia|back\s+pain|joint\s+pain|nerve\s+pain)\s+(?:is\s+|was\s+)?(?:gone|disappeared|vanished|better|much\s+better|reduced|less|relieved|subsided|decreased|minimal|manageable)\b"
            r"|\b(?:relieved|helped|reduced|eliminated|took\s+away|eased|stopped|lessened|alleviated)\s+(?:my\s+|the\s+)?(?:chronic\s+|back\s+|joint\s+|body\s+|nerve\s+|muscle\s+)?(?:pain|aches?|fibromyalgia)\b"
            r"|\bpain[\s-]*free\b|\bno\s+(?:more\s+)?(?:body\s+|back\s+|joint\s+)?pain\b"
            r")",
            re.I,
        ),
        "adverse_re": re.compile(
            r"(?:"
            r"\b(?:caused|causing|gave\s+me|worse|worsened|severe|horrible|terrible|new)\s+(?:joint\s+|muscle\s+|back\s+|stomach\s+|chest\s+|abdominal\s+)?pain\b"
            r"|\bno\s+(?:pain\s+)?relief\b|\bdid\s*n'?t\s+help\s+(?:my\s+)?pain\b"
            r")",
            re.I,
        ),
        "cond_re": re.compile(r"pain|fibromy|osteoarthr|neuropath|musculoskel", re.I),
    },
    "bph_urinary": {
        "label": "BPH / urinary flow improvement",
        "perceptible": True,
        "naive_re": re.compile(
            r"\b(?:prostate|bph|urinary|urination|urinate|urine|bladder|stream|peeing|pee|nocturia|bathroom\s+at\s+night)\b",
            re.I,
        ),
        "benefit_re": re.compile(
            r"(?:"
            r"\b(?:helped|improved|better|stronger|easier|normal)\s+(?:my\s+)?(?:urinary|urination|urine\s+flow|stream|bph|prostate|bladder)\b"
            r"|\b(?:bph|prostate|urinary\s+symptoms?)\s+(?:improved|better|gone|relieved)\b"
            r"|\b(?:pee|urinate)\s+(?:much\s+)?(?:better|easier)\b|\b(?:fewer|less)\s+(?:trips?\s+to\s+the\s+bathroom|getting\s+up\s+at\s+night)\b"
            r")",
            re.I,
        ),
        "adverse_re": re.compile(
            r"\b(?:painful\s+urination|urinary\s+retention|burning\s+when|uti|frequent\s+urination\s+side\s+effect)\b",
            re.I,
        ),
        "cond_re": re.compile(r"prostat|bph|benign\s+prostatic", re.I),
    },
    "adhd_focus": {
        "label": "ADHD / attention & impulse control",
        "perceptible": True,
        "naive_re": re.compile(
            r"\b(?:adhd|add|focus|concentration|concentrate|attention|hyperactiv|impulsiv|distract)\b",
            re.I,
        ),
        "benefit_re": re.compile(
            r"(?:"
            r"\b(?:helped|improved|better|increased|clearer|laser|great)\s+(?:my\s+)?(?:adhd|focus|concentration|attention)\b"
            r"|\b(?:can|able\s+to)\s+(?:focus|concentrate)\s+(?:much\s+)?(?:better|again|more)\b"
            r"|\b(?:less|reduced)\s+(?:hyperactiv|impulsiv|distract|fidget)\w*\b"
            r"|\b(?:calmed|calms)\s+(?:my\s+)?(?:adhd|hyper|racing\s+thoughts|mind)\b"
            r")",
            re.I,
        ),
        "adverse_re": re.compile(
            r"\b(?:can'?t|cannot|unable\s+to|hard\s+to|trouble|difficulty)\s+(?:focus|concentrate)\b|\bbrain\s+fog\b|\bzombie\b",
            re.I,
        ),
        "cond_re": re.compile(r"\badhd\b|attention\s+deficit", re.I),
    },
    "depression_mood": {
        "label": "Depression / mood improvement",
        "perceptible": True,
        "naive_re": re.compile(
            r"\b(?:depress|depression|depressed|mood|suicidal|sadness|hopeless|crying)\b",
            re.I,
        ),
        "benefit_re": re.compile(
            r"(?:"
            r"\b(?:helped|lifted|improved|relieved|cured|stopped|reduced|stabilized)\s+(?:my\s+)?(?:depression|depressive|mood|sadness)\b"
            r"|\bdepression\s+(?:is\s+|was\s+)?(?:gone|better|lifted|improved|much\s+better)\b"
            r"|\b(?:no\s+longer|not|less)\s+depressed\b|\bmood\s+(?:is\s+|has\s+been\s+)?(?:much\s+)?(?:better|improved|lifted|stable|great)\b"
            r")",
            re.I,
        ),
        "adverse_re": re.compile(
            r"\b(?:made\s+me|feel|feeling|more|worse|severe|deep)\s+depressed\b|\bworsened\s+(?:my\s+)?depression\b|\bsuicidal\s+thoughts\b",
            re.I,
        ),
        "cond_re": re.compile(r"depress|\bmdd\b", re.I),
    },
    "anxiety_calm": {
        "label": "Anxiety / panic / stage-fright relief",
        "perceptible": True,
        "naive_re": re.compile(
            r"\b(?:anxiety|anxious|panic|nervous|nerves|stage\s+fright|performance|calm|calmer|racing\s+heart|shaking)\b",
            re.I,
        ),
        "benefit_re": re.compile(
            r"(?:"
            r"\b(?:helped|reduced|stopped|eliminated|relieved|calmed|eased|cured|took\s+away)\s+(?:my\s+|the\s+)?(?:anxiety|panic|nerves|nervousness|stage\s+fright|shaking|tremors?|racing\s+heart)\b"
            r"|\b(?:anxiety|panic)\s+(?:is\s+|was\s+)?(?:gone|much\s+better|reduced|lower|disappeared|controlled|under\s+control)\b"
            r"|\b(?:feel|felt|much|more)\s+(?:calm|calmer|relaxed|less\s+anxious|less\s+nervous)\b|\bno\s+(?:more\s+)?(?:anxiety|panic\s+attacks?)\b"
            r")",
            re.I,
        ),
        "adverse_re": re.compile(
            r"\b(?:caused|causing|gave\s+me|worse|worsened|increased|terrible|severe|bad|more)\s+(?:anxiety|panic|nervousness)\b|\bmore\s+anxious\b",
            re.I,
        ),
        "cond_re": re.compile(r"anxiet|panic|mance\s+anxiet|anxious|phobia|social\s+anx", re.I),
    },
    "hair_growth": {
        "label": "Hair regrowth / alopecia benefit",
        "perceptible": True,
        "naive_re": re.compile(
            r"\b(?:hair|alopecia|bald|balding|scalp|follicle|eyebrow|eyelash|beard|thinning|regrowth|regrow)\b",
            re.I,
        ),
        "benefit_re": re.compile(
            r"(?:"
            r"\bhair\s+(?:is\s+|started\s+|has\s+been\s+)?(?:growing|grew|regrowing|regrew|thicker|fuller|coming\s+back|stopped\s+falling|stopped\s+shedding)\b"
            r"|\b(?:new|more|excessive|extra|thick|thicker|facial|body)\s+hair\s*(?:growth|growing)?\b"
            r"|\b(?:regrowth|regrow|regrew|hair\s+growth|hirsutism)\b"
            r")",
            re.I,
        ),
        "adverse_re": re.compile(
            r"\bhair\s+(?:loss|falling\s+out|thinning|shedding|fell\s+out)\b|\blosing\s+(?:my\s+)?hair\b",
            re.I,
        ),
        "cond_re": re.compile(r"alopec|hair|bald|rogaine", re.I),
    },
    "acne_skin": {
        "label": "Acne / skin clearing",
        "perceptible": True,
        "naive_re": re.compile(r"\b(?:acne|pimples?|breakouts?|blemish|cystic|complexion|clear\s+skin)\b", re.I),
        "benefit_re": re.compile(
            r"(?:"
            r"\b(?:cleared|clearing|helped|cured|stopped|reduced|eliminated)\s+(?:up\s+)?(?:my\s+)?(?:acne|skin|pimples?|breakouts?|blemishes?)\b"
            r"|\b(?:acne|breakouts?|pimples?)\s+(?:is\s+|are\s+|was\s+)?(?:gone|cleared|clear|better|disappeared)\b"
            r"|\b(?:clear|clearer|flawless|glowing)\s+skin\b|\bno\s+(?:more\s+)?(?:acne|breakouts?|pimples?)\b"
            r")",
            re.I,
        ),
        "adverse_re": re.compile(
            r"\b(?:caused|causing|gave\s+me|worse|terrible|horrible|bad|severe)\s+(?:acne|breakouts?|pimples?)\b|\bbroke\s+(?:me\s+)?out\b",
            re.I,
        ),
        "cond_re": re.compile(r"\bacne\b|hirsut", re.I),
    },
    "pcos_fertility": {
        "label": "PCOS / menstrual regularity & fertility",
        "perceptible": True,
        "naive_re": re.compile(r"\b(?:pcos|ovary|ovaries|ovulat|period|periods|menstrual|cycle|pregnant|pregnancy|fertil)\w*\b", re.I),
        "benefit_re": re.compile(
            r"(?:"
            r"\b(?:regular|normal|regulated|brought\s+back|started)\s+(?:my\s+)?(?:period|periods|cycle|cycles|ovulation)\b"
            r"|\b(?:got|became|am)\s+pregnant\b|\bhelped\s+(?:my\s+)?pcos\b|\bovulating\s+(?:again|regularly)\b"
            r")",
            re.I,
        ),
        "adverse_re": re.compile(r"\b(?:missed\s+period|heavy\s+bleeding|irregular\s+period|cramps\s+worse)\b", re.I),
        "cond_re": re.compile(r"pcos|polycystic|ovar.*cyst|infertil", re.I),
    },
    "hot_flashes": {
        "label": "Vasomotor / hot flash relief",
        "perceptible": True,
        "naive_re": re.compile(r"\b(?:hot\s+flash|hot\s+flashes|night\s+sweats?|menopaus|flushing)\w*\b", re.I),
        "benefit_re": re.compile(
            r"(?:"
            r"\b(?:stopped|eliminated|reduced|helped|relieved|cured|ended|fewer|less|no\s+more)\s+(?:my\s+)?(?:hot\s+flash\w*|night\s+sweats?)\b"
            r"|\b(?:hot\s+flash\w*|night\s+sweats?)\s+(?:are\s+|were\s+)?(?:gone|stopped|better|reduced|disappeared)\b"
            r")",
            re.I,
        ),
        "adverse_re": re.compile(
            r"\b(?:caused|causing|gave\s+me|horrible|terrible|severe|worse|profuse|drenching)\s+(?:hot\s+flash\w*|night\s+sweats?|sweating)\b",
            re.I,
        ),
        "cond_re": re.compile(r"hot\s+flash|menopaus|vasomotor", re.I),
    },
    "smoking_cessation": {
        "label": "Smoking / nicotine craving reduction",
        "perceptible": True,
        "naive_re": re.compile(r"\b(?:smok(?:ing|e|er|ed)|cigarettes?|nicotine|vaping|tobacco)\b", re.I),
        "benefit_re": re.compile(
            r"(?:"
            r"\b(?:quit|stopped|stop|gave\s+up|cut\s+down|no\s+desire\s+to|helped\s+me\s+quit)\s+(?:smoking|cigarettes?|nicotine|vaping)\b"
            r"|\bcigarettes?\s+(?:taste|tasted)\s+(?:bad|awful|horrible|disgusting|gross)\b|\bsmoke[\s-]*free\b"
            r")",
            re.I,
        ),
        "adverse_re": re.compile(r"\bsmok(?:ing|e)\s+more\b", re.I),
        "cond_re": re.compile(r"smok|nicotin|tobacco", re.I),
    },
    "dyskinesia_motor": {
        "label": "Dyskinesia / tremor & motor control",
        "perceptible": True,
        "naive_re": re.compile(r"\b(?:dyskinesia|tremor|tremors|shaking|twitch|involuntary\s+movements?|spasms?)\b", re.I),
        "benefit_re": re.compile(
            r"(?:"
            r"\b(?:reduced|stopped|helped|calmed|controlled|less|eliminated)\s+(?:my\s+)?(?:dyskinesia|tremors?|shaking|spasms?)\b"
            r"|\b(?:dyskinesia|tremors?|shaking)\s+(?:is\s+|are\s+|was\s+)?(?:gone|better|reduced|less|stopped)\b"
            r")",
            re.I,
        ),
        "adverse_re": re.compile(r"\b(?:caused|causing|worse|severe)\s+(?:tremors?|shaking|twitching)\b", re.I),
        "cond_re": re.compile(r"dyskines|tremor|parkinson", re.I),
    },
    "heart_failure_cv": {
        "label": "Heart failure / cardiovascular risk reduction (clinically silent)",
        "perceptible": False,
        "naive_re": re.compile(
            r"\b(?:heart\s+failure|ejection\s+fraction|cardiovascular|heart\s+attack|stroke|chf|congestive\s+heart|cardiac\s+protection)\b",
            re.I,
        ),
        "benefit_re": re.compile(
            r"(?:"
            r"\b(?:ejection\s+fraction|heart\s+failure|chf|cardiac\s+function)\s+(?:improved|increased|better|up)\b"
            r"|\b(?:protects?|protecting|good\s+for|helped)\s+(?:my\s+)?(?:heart|cardiovascular)\b"
            r"|\b(?:lowered|reduced)\s+(?:my\s+)?(?:heart\s+attack|stroke|cardiovascular)\s+risk\b"
            r")",
            re.I,
        ),
        "adverse_re": re.compile(
            r"\b(?:caused|had\s+a|risk\s+of|worsened)\s+(?:heart\s+attack|stroke|heart\s+failure|palpitations)\b",
            re.I,
        ),
        "cond_re": re.compile(r"heart\s+failure|cardiovascular|cardiac", re.I),
    },
    "ckd_renal": {
        "label": "Chronic kidney disease / eGFR preservation (clinically silent)",
        "perceptible": False,
        "naive_re": re.compile(r"\b(?:kidney|kidneys|renal|egfr|gfr|creatinine|ckd|nephropathy|proteinuria)\b", re.I),
        "benefit_re": re.compile(
            r"(?:"
            r"\b(?:kidney|renal|egfr|gfr)\s+(?:function\s+)?(?:improved|better|protected|stabilized|went\s+up|increased)\b"
            r"|\b(?:protects?|protecting|helped|good\s+for)\s+(?:my\s+)?kidneys?\b"
            r"|\bcreatinine\s+(?:dropped|lower|improved|better)\b"
            r")",
            re.I,
        ),
        "adverse_re": re.compile(
            r"\b(?:kidney\s+(?:pain|infection|stone|stones|damage|failure|issues?|problems?)|uti|urinary\s+tract\s+infection|yeast\s+infection)\b",
            re.I,
        ),
        "cond_re": re.compile(r"kidney|renal|\bckd\b", re.I),
    },
}

# Historical ground-truth FDA supplemental approval benchmark pairs (strictly pre-approval windows!).
# Each entry:
#   id, drug, label, orig_cond_re, orig_class_drugs (matched same-indication comparators),
#   endpoint, phase3_date (pivotal Phase 3 readout/press release), fda_date (FDA supplemental approval),
#   category ("perceptible" | "silent")
BENCHMARK_PAIRS: List[Dict[str, Any]] = [
    # --- Patient-perceptible historical FDA supplemental approvals (11 pairs) ---
    {
        "id": "semaglutide_weight",
        "drug": "semaglutide",
        "label": "Semaglutide (Ozempic → Wegovy)",
        "orig_label": "Type 2 diabetes",
        "orig_re": r"diabet",
        "comparators": ["sitagliptin", "glipizide", "glimepiride", "pioglitazone", "insulin glargine", "metformin"],
        "endpoint": "weight_loss",
        "start_date": "2018-01-01",
        "phase3_date": "2020-05-14",  # STEP 1/2/3/4 top-line press releases May 2020
        "fda_date": "2021-06-04",
        "category": "perceptible",
    },
    {
        "id": "liraglutide_weight",
        "drug": "liraglutide",
        "label": "Liraglutide (Victoza → Saxenda)",
        "orig_label": "Type 2 diabetes",
        "orig_re": r"diabet",
        "comparators": ["sitagliptin", "glipizide", "glimepiride", "pioglitazone", "insulin glargine", "metformin"],
        "endpoint": "weight_loss",
        "start_date": "2010-01-01",
        "phase3_date": "2013-05-21",  # SCALE Phase 3 readout May 2013
        "fda_date": "2014-12-23",
        "category": "perceptible",
    },
    {
        "id": "tirzepatide_weight",
        "drug": "tirzepatide",
        "label": "Tirzepatide (Mounjaro → Zepbound)",
        "orig_label": "Type 2 diabetes",
        "orig_re": r"diabet",
        "comparators": ["sitagliptin", "glipizide", "glimepiride", "pioglitazone", "insulin glargine", "metformin"],
        "endpoint": "weight_loss",
        "start_date": "2022-05-01",
        "phase3_date": "2022-04-28",  # SURMOUNT-1 announced right before Mounjaro launch
        "fda_date": "2023-11-08",
        "category": "perceptible",
    },
    {
        "id": "topiramate_weight",
        "drug": "topiramate",
        "label": "Topiramate (Migraine/Seizure → Qsymia)",
        "orig_label": "Migraine / seizure",
        "orig_re": r"migrain|seizur|epilep",
        "comparators": ["sumatriptan", "amitriptyline", "propranolol", "lamotrigine", "levetiracetam", "gabapentin"],
        "endpoint": "weight_loss",
        "start_date": "2004-01-01",
        "phase3_date": "2009-09-09",  # EQUIP / CONQUER readout Sept 2009
        "fda_date": "2012-07-17",
        "category": "perceptible",
    },
    {
        "id": "bupropion_weight",
        "drug": "bupropion",
        "label": "Bupropion (Depression → Contrave)",
        "orig_label": "Depression",
        "orig_re": r"depress|\bmdd\b",
        "comparators": ["sertraline", "escitalopram", "citalopram", "fluoxetine", "venlafaxine", "mirtazapine"],
        "endpoint": "weight_loss",
        "start_date": "2007-01-01",
        "phase3_date": "2009-07-20",  # COR-I / COR-II Phase 3 readouts 2009
        "fda_date": "2014-09-10",
        "category": "perceptible",
    },
    {
        "id": "naltrexone_weight",
        "drug": "naltrexone",
        "label": "Naltrexone (Dependence → Contrave)",
        "orig_label": "Alcohol / opioid dependence",
        "orig_re": r"alcohol|opioid|addict|depend",
        "comparators": ["acamprosate", "disulfiram", "buprenorphine", "methadone", "gabapentin"],
        "endpoint": "weight_loss",
        "start_date": "2005-01-01",
        "phase3_date": "2009-07-20",
        "fda_date": "2014-09-10",
        "category": "perceptible",
    },
    {
        "id": "lisdexamfetamine_bed",
        "drug": "lisdexamfetamine",
        "label": "Lisdexamfetamine (ADHD → Binge eating)",
        "orig_label": "ADHD",
        "orig_re": r"\badhd\b|attention",
        "comparators": ["atomoxetine", "guanfacine", "clonidine", "methylphenidate"],
        "endpoint": "binge_eating",
        "start_date": "2007-01-01",
        "phase3_date": "2013-11-18",  # Phase 3 BED top-line Nov 2013
        "fda_date": "2015-01-30",
        "category": "perceptible",
    },
    {
        "id": "duloxetine_pain",
        "drug": "duloxetine",
        "label": "Duloxetine (Depression → Chronic pain)",
        "orig_label": "Depression / anxiety",
        "orig_re": r"depress|anxiet|\bmdd\b",
        "comparators": ["sertraline", "escitalopram", "citalopram", "fluoxetine", "bupropion", "buspirone"],
        "endpoint": "chronic_pain",
        "start_date": "2007-01-01",
        "phase3_date": "2009-06-01",
        "fda_date": "2010-11-04",
        "category": "perceptible",
    },
    {
        "id": "tadalafil_bph",
        "drug": "tadalafil",
        "label": "Tadalafil (ED → BPH / urinary symptoms)",
        "orig_label": "Erectile dysfunction",
        "orig_re": r"erectil",
        "comparators": ["sildenafil", "vardenafil"],
        "endpoint": "bph_urinary",
        "start_date": "2008-01-01",
        "phase3_date": "2010-05-01",
        "fda_date": "2011-10-06",
        "category": "perceptible",
    },
    {
        "id": "clonidine_adhd",
        "drug": "clonidine",
        "label": "Clonidine (Hypertension → ADHD)",
        "orig_label": "Hypertension",
        "orig_re": r"blood\s+pressure|hypertens",
        "comparators": ["lisinopril", "losartan", "amlodipine", "metoprolol", "atenolol", "hydrochlorothiazide"],
        "endpoint": "adhd_focus",
        "start_date": "2005-01-01",
        "phase3_date": "2009-10-01",
        "fda_date": "2010-09-28",
        "category": "perceptible",
    },
    {
        "id": "quetiapine_mdd",
        "drug": "quetiapine",
        "label": "Quetiapine (Schizophrenia/Bipolar → MDD)",
        "orig_label": "Schizophrenia / bipolar",
        "orig_re": r"schizo|bipolar",
        "comparators": ["risperidone", "olanzapine", "ziprasidone", "haloperidol", "lithium"],
        "endpoint": "depression_mood",
        "start_date": "2003-01-01",
        "phase3_date": "2008-05-01",
        "fda_date": "2009-12-02",
        "category": "perceptible",
    },
    # --- Clinically silent / organ-endpoint historical FDA approvals (4 pairs) ---
    {
        "id": "empagliflozin_hf",
        "drug": "empagliflozin",
        "label": "Empagliflozin (T2D → Heart failure)",
        "orig_label": "Type 2 diabetes",
        "orig_re": r"diabet",
        "comparators": ["sitagliptin", "glipizide", "glimepiride", "pioglitazone", "insulin glargine", "metformin"],
        "endpoint": "heart_failure_cv",
        "start_date": "2014-08-01",
        "phase3_date": "2020-08-29",  # EMPEROR-Reduced Aug 2020
        "fda_date": "2021-08-18",
        "category": "silent",
    },
    {
        "id": "dapagliflozin_hf",
        "drug": "dapagliflozin",
        "label": "Dapagliflozin (T2D → Heart failure)",
        "orig_label": "Type 2 diabetes",
        "orig_re": r"diabet",
        "comparators": ["sitagliptin", "glipizide", "glimepiride", "pioglitazone", "insulin glargine", "metformin"],
        "endpoint": "heart_failure_cv",
        "start_date": "2014-01-01",
        "phase3_date": "2019-09-01",  # DAPA-HF Sept 2019
        "fda_date": "2020-05-05",
        "category": "silent",
    },
    {
        "id": "dapagliflozin_ckd",
        "drug": "dapagliflozin",
        "label": "Dapagliflozin (T2D → Chronic kidney disease)",
        "orig_label": "Type 2 diabetes",
        "orig_re": r"diabet",
        "comparators": ["sitagliptin", "glipizide", "glimepiride", "pioglitazone", "insulin glargine", "metformin"],
        "endpoint": "ckd_renal",
        "start_date": "2014-01-01",
        "phase3_date": "2020-08-30",  # DAPA-CKD Aug 2020
        "fda_date": "2021-04-30",
        "category": "silent",
    },
    {
        "id": "semaglutide_cv",
        "drug": "semaglutide",
        "label": "Semaglutide (T2D → Cardiovascular risk)",
        "orig_label": "Type 2 diabetes",
        "orig_re": r"diabet",
        "comparators": ["sitagliptin", "glipizide", "glimepiride", "pioglitazone", "insulin glargine", "metformin"],
        "endpoint": "heart_failure_cv",
        "start_date": "2018-01-01",
        "phase3_date": "2016-09-16",  # SUSTAIN-6 pre-launch
        "fda_date": "2020-01-16",
        "category": "silent",
    },
]

# Classic / emerging off-label case studies (including IDEAS.md focal drugs).
OFFLABEL_CASES: List[Dict[str, Any]] = [
    {
        "id": "propranolol_anxiety",
        "drug": "propranolol",
        "label": "Propranolol (HTN/Migraine → Anxiety / stage fright)",
        "orig_re": r"blood\s+pressure|hypertens|migrain|tremor|arrhythm|heart",
        "comparators": ["lisinopril", "losartan", "amlodipine", "metoprolol", "atenolol", "sumatriptan"],
        "endpoint": "anxiety_calm",
    },
    {
        "id": "minoxidil_hair",
        "drug": "minoxidil",
        "label": "Minoxidil (Hypertension → Hair regrowth / alopecia)",
        "orig_re": r"blood\s+pressure|hypertens",
        "comparators": ["lisinopril", "losartan", "amlodipine", "metoprolol", "atenolol", "hydrochlorothiazide"],
        "endpoint": "hair_growth",
    },
    {
        "id": "spironolactone_acne",
        "drug": "spironolactone",
        "label": "Spironolactone (HTN/Edema → Acne)",
        "orig_re": r"blood\s+pressure|hypertens|edema|heart",
        "comparators": ["lisinopril", "losartan", "amlodipine", "metoprolol", "furosemide", "hydrochlorothiazide"],
        "endpoint": "acne_skin",
    },
    {
        "id": "spironolactone_hair",
        "drug": "spironolactone",
        "label": "Spironolactone (HTN/Acne → Hair regrowth)",
        "orig_re": r"blood\s+pressure|hypertens|edema|acne",
        "comparators": ["lisinopril", "losartan", "amlodipine", "doxycycline", "minocycline"],
        "endpoint": "hair_growth",
    },
    {
        "id": "metformin_pcos",
        "drug": "metformin",
        "label": "Metformin (T2D → PCOS / fertility)",
        "orig_re": r"diabet",
        "comparators": ["sitagliptin", "glipizide", "glimepiride", "insulin glargine"],
        "endpoint": "pcos_fertility",
    },
    {
        "id": "gabapentin_anxiety",
        "drug": "gabapentin",
        "label": "Gabapentin (Seizure/Pain → Anxiety)",
        "orig_re": r"seizur|epilep|neuropath|pain|shingl",
        "comparators": ["levetiracetam", "lamotrigine", "carbamazepine", "meloxicam", "celecoxib"],
        "endpoint": "anxiety_calm",
    },
    {
        "id": "gabapentin_hotflash",
        "drug": "gabapentin",
        "label": "Gabapentin (Seizure/Pain → Hot flashes)",
        "orig_re": r"seizur|epilep|neuropath|pain|shingl",
        "comparators": ["levetiracetam", "lamotrigine", "carbamazepine", "meloxicam", "celecoxib"],
        "endpoint": "hot_flashes",
    },
    {
        "id": "venlafaxine_hotflash",
        "drug": "venlafaxine",
        "label": "Venlafaxine (Depression → Hot flashes)",
        "orig_re": r"depress|anxiet|\bmdd\b",
        "comparators": ["bupropion", "mirtazapine", "trazodone", "buspirone"],
        "endpoint": "hot_flashes",
    },
    {
        "id": "dulaglutide_weight",
        "drug": "dulaglutide",
        "label": "Dulaglutide (T2D → Unapproved weight loss)",
        "orig_re": r"diabet",
        "comparators": ["sitagliptin", "glipizide", "glimepiride", "pioglitazone", "insulin glargine", "metformin"],
        "endpoint": "weight_loss",
    },
    {
        "id": "exenatide_weight",
        "drug": "exenatide",
        "label": "Exenatide (T2D → Unapproved weight loss)",
        "orig_re": r"diabet",
        "comparators": ["sitagliptin", "glipizide", "glimepiride", "pioglitazone", "insulin glargine", "metformin"],
        "endpoint": "weight_loss",
    },
    {
        "id": "bupropion_smoking",
        "drug": "bupropion",
        "label": "Bupropion (Depression → Smoking cessation)",
        "orig_re": r"depress|\bmdd\b",
        "comparators": ["sertraline", "escitalopram", "citalopram", "fluoxetine", "venlafaxine"],
        "endpoint": "smoking_cessation",
    },
]


def wilson_ci(k: int, n: int, z: float = 1.959963984540054) -> Tuple[float, float]:
    if n <= 0:
        return (0.0, 0.0)
    p = k / n
    denom = 1.0 + z * z / n
    center = (p + z * z / (2.0 * n)) / denom
    half = (z * math.sqrt((p * (1.0 - p) + z * z / (4.0 * n)) / n)) / denom
    return (max(0.0, center - half), min(1.0, center + half))


def log_odds_ratio_eb(k1: int, n1: int, k0: int, n0: int, prior: float = 0.5) -> Dict[str, Any]:
    """Haldane-Anscombe smoothed log odds ratio, PRR, z-score, and Fisher p-value."""
    a, b = k1 + prior, (n1 - k1) + prior
    c, d = k0 + prior, (n0 - k0) + prior
    lor = math.log((a * d) / (b * c))
    se = math.sqrt(1.0 / a + 1.0 / b + 1.0 / c + 1.0 / d)
    z = lor / se if se > 0 else 0.0
    p1 = (k1 + prior) / (n1 + 2 * prior)
    p0 = (k0 + prior) / (n0 + 2 * prior)
    prr = p1 / p0 if p0 > 0 else 1.0
    # Two-sided Fisher exact test on raw counts
    _, fisher_p = stats.fisher_exact([[k1, max(0, n1 - k1)], [k0, max(0, n0 - k0)]])
    return {
        "k1": int(k1),
        "n1": int(n1),
        "rate1": round(k1 / n1, 5) if n1 else 0.0,
        "ci1": [round(x, 5) for x in wilson_ci(k1, n1)],
        "k0": int(k0),
        "n0": int(n0),
        "rate0": round(k0 / n0, 5) if n0 else 0.0,
        "ci0": [round(x, 5) for x in wilson_ci(k0, n0)],
        "diff_pp": round(100.0 * ((k1 / n1 if n1 else 0.0) - (k0 / n0 if n0 else 0.0)), 2),
        "prr": round(prr, 3),
        "log_or": round(lor, 4),
        "se_log_or": round(se, 4),
        "z": round(z, 3),
        "or": round(math.exp(lor), 3),
        "or_ci95": [round(math.exp(lor - 1.96 * se), 3), round(math.exp(lor + 1.96 * se), 3)],
        "fisher_p": float(fisher_p),
    }


def canonical_drug(raw: str) -> str:
    d = raw.strip().lower()
    if d in DRUG_ALIASES:
        return DRUG_ALIASES[d]
    # Strip trailing dosage/formulation words only if exact alias matches prefix
    return d


def load_corpus() -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    files = sorted(glob.glob(DATA_GLOB))
    if not files:
        raise FileNotFoundError(f"No drug review files matched {DATA_GLOB}")

    raw_total = 0
    dup_count = 0
    boilerplate_count = 0
    prelaunch_anom = 0
    trunc_cond_count = 0
    missing_rating = 0
    missing_cond = 0
    src_counts = collections.Counter()
    src_years: Dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
    raw_drugs = set()
    raw_conds = set()

    seen_sigs = set()
    rows: List[Dict[str, Any]] = []

    for fn in files:
        with gzip.open(fn, "rt", encoding="utf-8") as handle:
            for r in csv.DictReader(handle):
                raw_total += 1
                drug_raw = r["drug"].strip()
                drug = canonical_drug(drug_raw)
                cond = r["condition"].strip()
                date_str = r["date"].strip()
                src = r["source"].strip()
                rat_str = r["rating_out_of_10"].strip()
                txt = r["text"].strip()
                raw_drugs.add(drug_raw.lower())
                raw_conds.add(cond.lower())
                src_counts[src] += 1
                yr = int(date_str[:4])
                src_years[src][yr] += 1

                if not rat_str:
                    missing_rating += 1
                if not cond or cond.lower() in ("not mentioned", "other", "none", "not listed / othe"):
                    missing_cond += 1
                if re.search(r"^mance anxiety$|not listed / othe|\([a-z]+\)$", cond, re.I):
                    trunc_cond_count += 1

                # Detect scraper boilerplate contamination
                has_bp = bool(BOILERPLATE_RE.search(txt))
                if has_bp:
                    boilerplate_count += 1

                # Detect pre-launch misdated rows
                launch = LAUNCH_YEARS.get(drug)
                if launch and yr < launch:
                    prelaunch_anom += 1
                    continue

                # Deduplicate exact/near-duplicate reviews (same canonical drug, condition, date, opening 140 chars)
                sig = (drug, cond.lower(), date_str, txt[:140])
                if sig in seen_sigs:
                    dup_count += 1
                    continue
                seen_sigs.add(sig)

                # Clean truncated condition artifact for propranolol
                if cond.lower() == "mance anxiety":
                    cond = "Performance Anxiety"

                rating = float(rat_str) if rat_str else None
                try:
                    mx = float(r["map_x"])
                    my = float(r["map_y"])
                except ValueError:
                    mx, my = float("nan"), float("nan")

                rows.append(
                    {
                        "drug": drug,
                        "cond": cond,
                        "date": date_str,
                        "year": yr,
                        "rating": rating,
                        "source": src,
                        "text": txt,
                        "boilerplate": has_bp,
                        "mx": mx,
                        "my": my,
                    }
                )

    ledger = {
        "raw_total": raw_total,
        "exact_near_duplicates_removed": dup_count,
        "prelaunch_date_anomalies_removed": prelaunch_anom,
        "deduplicated_analytic_total": len(rows),
        "boilerplate_contaminated_reviews": boilerplate_count,
        "boilerplate_clean_analytic_total": sum(1 for x in rows if not x["boilerplate"]),
        "missing_rating_raw": missing_rating,
        "missing_or_generic_condition_raw": missing_cond,
        "truncated_or_product_condition_raw": trunc_cond_count,
        "unique_raw_drugs": len(raw_drugs),
        "unique_canonical_drugs": len({x["drug"] for x in rows}),
        "unique_raw_conditions": len(raw_conds),
        "sources_raw": dict(src_counts),
        "source_year_spans": {
            s: {
                "min_year": min(yc),
                "max_year": max(yc),
                "n_2022": yc[2022],
                "n_2023": yc[2023],
                "n_2024": yc[2024],
                "n_2025_2026": yc[2025] + yc[2026],
            }
            for s, yc in src_years.items()
        },
        "yearly_counts_analytic": dict(sorted(collections.Counter(x["year"] for x in rows).items())),
    }
    return rows, ledger


def score_subset(subset: List[Dict[str, Any]], ep_key: str) -> Dict[str, Any]:
    ep = ENDPOINTS[ep_key]
    n = len(subset)
    naive_k = 0
    benefit_k = 0
    adverse_k = 0
    ratings_ben: List[float] = []
    ratings_noben: List[float] = []
    ratings_adv: List[float] = []
    for r in subset:
        txt = r["text"]
        has_naive = bool(ep["naive_re"].search(txt))
        has_ben_raw = bool(ep["benefit_re"].search(txt))
        has_adv = bool(ep["adverse_re"].search(txt))
        # Strict positive benefit: matches positive benefit pattern AND not negated by adverse phrase
        has_ben = has_ben_raw and not has_adv
        if has_naive:
            naive_k += 1
        if has_ben:
            benefit_k += 1
            if r["rating"] is not None:
                ratings_ben.append(r["rating"])
        else:
            if r["rating"] is not None:
                ratings_noben.append(r["rating"])
        if has_adv:
            adverse_k += 1
            if r["rating"] is not None:
                ratings_adv.append(r["rating"])

    rating_diff = None
    rating_p = None
    if len(ratings_ben) >= 5 and len(ratings_noben) >= 5:
        rating_diff = round(float(np.mean(ratings_ben) - np.mean(ratings_noben)), 3)
        _, pval = stats.mannwhitneyu(ratings_ben, ratings_noben, alternative="two-sided")
        rating_p = float(pval)

    return {
        "n": n,
        "naive_k": naive_k,
        "benefit_k": benefit_k,
        "adverse_k": adverse_k,
        "mean_rating_benefit": round(float(np.mean(ratings_ben)), 3) if ratings_ben else None,
        "mean_rating_no_benefit": round(float(np.mean(ratings_noben)), 3) if ratings_noben else None,
        "mean_rating_adverse": round(float(np.mean(ratings_adv)), 3) if ratings_adv else None,
        "rating_lift_benefit": rating_diff,
        "rating_lift_p": rating_p,
        "n_rated_benefit": len(ratings_ben),
    }


def quarter_key(date_str: str) -> str:
    yr = int(date_str[:4])
    mo = int(date_str[5:7])
    q = (mo - 1) // 3 + 1
    return f"{yr}-Q{q}"


def months_between(d1: str, d2: str) -> float:
    t1 = dt.date.fromisoformat(d1)
    t2 = dt.date.fromisoformat(d2)
    return round((t2 - t1).days / 30.4375, 1)


def compute_lead_time(
    drug_orig_rows: List[Dict[str, Any]],
    comp_orig_rows: List[Dict[str, Any]],
    ep_key: str,
    fda_date: str,
    phase3_date: str,
) -> Dict[str, Any]:
    """Simulate strict sequential quarterly monitoring before FDA approval."""
    ep = ENDPOINTS[ep_key]
    by_q_drug: Dict[str, List[Dict[str, Any]]] = collections.defaultdict(list)
    by_q_comp: Dict[str, List[Dict[str, Any]]] = collections.defaultdict(list)
    for r in drug_orig_rows:
        by_q_drug[quarter_key(r["date"])].append(r)
    for r in comp_orig_rows:
        by_q_comp[quarter_key(r["date"])].append(r)

    quarters = sorted(set(by_q_drug.keys()) | set(by_q_comp.keys()))
    cum_d_n = cum_d_k = cum_c_n = cum_c_k = 0
    trajectory: List[Dict[str, Any]] = []
    first_detect_date: Optional[str] = None
    first_detect_q: Optional[str] = None
    pre_phase3_detected = False

    for q in quarters:
        for r in by_q_drug[q]:
            cum_d_n += 1
            if ep["benefit_re"].search(r["text"]) and not ep["adverse_re"].search(r["text"]):
                cum_d_k += 1
        for r in by_q_comp[q]:
            cum_c_n += 1
            if ep["benefit_re"].search(r["text"]) and not ep["adverse_re"].search(r["text"]):
                cum_c_k += 1
        if cum_d_n < 10:
            continue
        res = log_odds_ratio_eb(cum_d_k, cum_d_n, cum_c_k, cum_c_n)
        # Quarter end date
        yr, qn = int(q[:4]), int(q[-1])
        q_end = f"{yr}-{qn * 3:02d}-28"
        if q_end > fda_date:
            q_end = fda_date
        trajectory.append(
            {
                "quarter": q,
                "date_end": q_end,
                "cum_n": cum_d_n,
                "cum_k": cum_d_k,
                "rate": res["rate1"],
                "comp_rate": res["rate0"],
                "prr": res["prr"],
                "log_or": res["log_or"],
                "z": res["z"],
            }
        )
        # Detection rule: >= 15 cumulative reviews, >= 5 benefit mentions, z >= 2.58 (p < 0.01), PRR >= 2.0
        if first_detect_date is None and cum_d_n >= 15 and cum_d_k >= 5 and res["z"] >= 2.58 and res["prr"] >= 2.0:
            first_detect_date = q_end
            first_detect_q = q
            if q_end < phase3_date:
                pre_phase3_detected = True

    lead_months_fda = months_between(first_detect_date, fda_date) if first_detect_date else None
    lead_months_phase3 = months_between(first_detect_date, phase3_date) if first_detect_date else None
    return {
        "detected_pre_fda": first_detect_date is not None,
        "detected_pre_phase3": pre_phase3_detected,
        "first_detect_quarter": first_detect_q,
        "first_detect_date": first_detect_date,
        "lead_months_before_fda": lead_months_fda,
        "lead_months_before_phase3": lead_months_phase3,
        "trajectory": trajectory,
    }


def evaluate_benchmark(rows: List[Dict[str, Any]]) -> Dict[str, Any]:
    # Clean reviews excluding scraper boilerplate for primary analysis (also run boilerplate sensitivity)
    clean_rows = [r for r in rows if not r["boilerplate"]]
    by_drug: Dict[str, List[Dict[str, Any]]] = collections.defaultdict(list)
    for r in clean_rows:
        by_drug[r["drug"]].append(r)

    pair_results: List[Dict[str, Any]] = []
    # For discrimination ROC-AUC / PR-AUC: compare positive pairs against EVERY individual comparator
    # in the identical pre-approval window!
    disc_rows: List[Dict[str, Any]] = []

    for bp in BENCHMARK_PAIRS:
        drug = bp["drug"]
        orig_re = re.compile(bp["orig_re"], re.I)
        ep_key = bp["endpoint"]
        ep = ENDPOINTS[ep_key]
        start_dt = bp["start_date"]
        fda_dt = bp["fda_date"]
        p3_dt = bp["phase3_date"]

        drug_pre_all = [r for r in by_drug[drug] if start_dt <= r["date"] < fda_dt]
        drug_pre_orig = [r for r in drug_pre_all if orig_re.search(r["cond"])]
        drug_pre_p3_orig = [r for r in drug_pre_orig if r["date"] < p3_dt]
        drug_pre_tcond = [r for r in drug_pre_all if ep["cond_re"].search(r["cond"])]
        drug_post_tcond = [r for r in by_drug[drug] if r["date"] >= fda_dt and ep["cond_re"].search(r["cond"])]

        comp_pre_all: List[Dict[str, Any]] = []
        comp_pre_orig: List[Dict[str, Any]] = []
        comp_pre_tcond = 0
        for cd in bp["comparators"]:
            c_all = [r for r in by_drug[cd] if start_dt <= r["date"] < fda_dt]
            c_orig = [r for r in c_all if orig_re.search(r["cond"])]
            comp_pre_all.extend(c_all)
            comp_pre_orig.extend(c_orig)
            comp_pre_tcond += sum(1 for r in c_all if ep["cond_re"].search(r["cond"]))

        s_drug = score_subset(drug_pre_orig, ep_key)
        s_comp = score_subset(comp_pre_orig, ep_key)
        s_drug_p3 = score_subset(drug_pre_p3_orig, ep_key)

        naive_stats = log_odds_ratio_eb(s_drug["naive_k"], s_drug["n"], s_comp["naive_k"], s_comp["n"])
        benefit_stats = log_odds_ratio_eb(s_drug["benefit_k"], s_drug["n"], s_comp["benefit_k"], s_comp["n"])
        adverse_stats = log_odds_ratio_eb(s_drug["adverse_k"], s_drug["n"], s_comp["adverse_k"], s_comp["n"])
        cond_stats = log_odds_ratio_eb(len(drug_pre_tcond), len(drug_pre_all), comp_pre_tcond, len(comp_pre_all))

        # Pre-Phase-3 strict check
        comp_pre_p3_orig = [r for r in comp_pre_orig if r["date"] < p3_dt]
        s_comp_p3 = score_subset(comp_pre_p3_orig, ep_key)
        benefit_p3_stats = log_odds_ratio_eb(s_drug_p3["benefit_k"], s_drug_p3["n"], s_comp_p3["benefit_k"], s_comp_p3["n"])

        # Lead-time sequential tracking
        lead = compute_lead_time(drug_pre_orig, comp_pre_orig, ep_key, fda_dt, p3_dt)

        # Platform replication (Drugs.com vs WebMD)
        by_platform = {}
        for plat in ("Drugs.com", "WebMD"):
            dp = [r for r in drug_pre_orig if r["source"] == plat]
            cp = [r for r in comp_pre_orig if r["source"] == plat]
            sd_p = score_subset(dp, ep_key)
            sc_p = score_subset(cp, ep_key)
            by_platform[plat] = log_odds_ratio_eb(sd_p["benefit_k"], sd_p["n"], sc_p["benefit_k"], sc_p["n"])

        # Semantic map proximity in pre-approval (map_x, map_y):
        # distance from drug's pre-approval on-label centroid to target-condition centroid (from OTHER drugs only!)
        targ_pts = [
            (r["mx"], r["my"])
            for r in clean_rows
            if r["drug"] != drug
            and r["date"] < fda_dt
            and ep["cond_re"].search(r["cond"])
            and not math.isnan(r["mx"])
        ]
        sem_info: Dict[str, Any] = {"available": False}
        if len(targ_pts) >= 20 and len(drug_pre_orig) >= 10 and len(comp_pre_orig) >= 20:
            tc = np.median(np.array(targ_pts), axis=0)
            d_pts = np.array([(r["mx"], r["my"]) for r in drug_pre_orig if not math.isnan(r["mx"])])
            c_pts = np.array([(r["mx"], r["my"]) for r in comp_pre_orig if not math.isnan(r["mx"])])
            if len(d_pts) >= 10 and len(c_pts) >= 20:
                d_dist = np.linalg.norm(d_pts - tc, axis=1)
                c_dist = np.linalg.norm(c_pts - tc, axis=1)
                _, p_sem = stats.mannwhitneyu(d_dist, c_dist, alternative="two-sided")
                sem_info = {
                    "available": True,
                    "drug_median_dist": round(float(np.median(d_dist)), 4),
                    "comp_median_dist": round(float(np.median(c_dist)), 4),
                    "closer_delta": round(float(np.median(c_dist) - np.median(d_dist)), 4),
                    "p_value": float(p_sem),
                }

        pair_results.append(
            {
                "id": bp["id"],
                "drug": drug,
                "label": bp["label"],
                "orig_label": bp["orig_label"],
                "endpoint": ep_key,
                "endpoint_label": ep["label"],
                "category": bp["category"],
                "start_date": start_dt,
                "phase3_date": p3_dt,
                "fda_date": fda_dt,
                "n_pre_all": len(drug_pre_all),
                "n_pre_orig": len(drug_pre_orig),
                "n_comp_orig": len(comp_pre_orig),
                "n_pre_target_cond": len(drug_pre_tcond),
                "n_post_target_cond": len(drug_post_tcond),
                "naive_channel": naive_stats,
                "benefit_channel": benefit_stats,
                "adverse_channel": adverse_stats,
                "cond_tag_channel": cond_stats,
                "pre_phase3_benefit": benefit_p3_stats,
                "rating_signal": {
                    "mean_with_benefit": s_drug["mean_rating_benefit"],
                    "mean_without_benefit": s_drug["mean_rating_no_benefit"],
                    "mean_with_adverse": s_drug["mean_rating_adverse"],
                    "lift_benefit": s_drug["rating_lift_benefit"],
                    "lift_p": s_drug["rating_lift_p"],
                    "n_rated_benefit": s_drug["n_rated_benefit"],
                },
                "lead_time": lead,
                "by_platform": by_platform,
                "semantic_proximity": sem_info,
            }
        )

        # Discrimination benchmark entry (positive case) + individual comparator controls (negative cases)
        # Skip comparators that also have a known positive approval for this exact endpoint (e.g. metformin/weight? no, metformin is unapproved for weight; exclude any comparator in BENCHMARK_PAIRS for same endpoint)
        pos_drugs_for_ep = {x["drug"] for x in BENCHMARK_PAIRS if x["endpoint"] == ep_key}
        if len(drug_pre_orig) >= 15:
            disc_rows.append(
                {
                    "pair_id": bp["id"],
                    "drug": drug,
                    "endpoint": ep_key,
                    "category": bp["category"],
                    "y": 1,
                    "n_orig": len(drug_pre_orig),
                    "naive_log_or": naive_stats["log_or"],
                    "benefit_log_or": benefit_stats["log_or"],
                    "benefit_z": benefit_stats["z"],
                    "cond_tag_rate": len(drug_pre_tcond) / max(1, len(drug_pre_all)),
                    "rating_lift": s_drug["rating_lift_benefit"] if s_drug["rating_lift_benefit"] is not None else 0.0,
                }
            )
            for cd in bp["comparators"]:
                if cd in pos_drugs_for_ep:
                    continue
                c_all = [r for r in by_drug[cd] if start_dt <= r["date"] < fda_dt]
                c_orig = [r for r in c_all if orig_re.search(r["cond"])]
                if len(c_orig) < 15:
                    continue
                # Leave-one-out comparator baseline (remaining comparators)
                other_orig = [r for r in comp_pre_orig if r["drug"] != cd]
                if len(other_orig) < 20:
                    continue
                sc_i = score_subset(c_orig, ep_key)
                sc_rest = score_subset(other_orig, ep_key)
                n_st = log_odds_ratio_eb(sc_i["naive_k"], sc_i["n"], sc_rest["naive_k"], sc_rest["n"])
                b_st = log_odds_ratio_eb(sc_i["benefit_k"], sc_i["n"], sc_rest["benefit_k"], sc_rest["n"])
                c_tc = sum(1 for r in c_all if ep["cond_re"].search(r["cond"]))
                disc_rows.append(
                    {
                        "pair_id": f"{bp['id']}__ctrl_{cd}",
                        "drug": cd,
                        "endpoint": ep_key,
                        "category": bp["category"],
                        "y": 0,
                        "n_orig": len(c_orig),
                        "naive_log_or": n_st["log_or"],
                        "benefit_log_or": b_st["log_or"],
                        "benefit_z": b_st["z"],
                        "cond_tag_rate": c_tc / max(1, len(c_all)),
                        "rating_lift": sc_i["rating_lift_benefit"] if sc_i["rating_lift_benefit"] is not None else 0.0,
                    }
                )

    # Compute bootstrap ROC-AUC & PR-AUC across (a) all benchmark pairs and (b) perceptible pairs vs silent pairs
    def eval_disc(sub_rows: List[Dict[str, Any]]) -> Dict[str, Any]:
        y = np.array([r["y"] for r in sub_rows])
        out: Dict[str, Any] = {"n_total": len(sub_rows), "n_pos": int(y.sum()), "n_neg": int((1 - y).sum())}
        if y.sum() < 2 or (1 - y).sum() < 2:
            return out
        rng = np.random.default_rng(20261203)
        for name, field in [
            ("naive_keyword_lor", "naive_log_or"),
            ("polarity_benefit_lor", "benefit_log_or"),
            ("polarity_benefit_z", "benefit_z"),
            ("offlabel_cond_tag_rate", "cond_tag_rate"),
            ("benefit_plus_rating", None),
        ]:
            if field is not None:
                scores = np.array([r[field] for r in sub_rows], dtype=float)
            else:
                # Simple pre-specified composite: standardized polarity benefit log-OR + 0.5 * rating lift
                b = np.array([r["benefit_log_or"] for r in sub_rows], dtype=float)
                rl = np.array([r["rating_lift"] for r in sub_rows], dtype=float)
                scores = b + 0.5 * np.clip(rl, -2.0, 2.0)
            auc = float(roc_auc_score(y, scores))
            ap = float(average_precision_score(y, scores))
            # Stratified bootstrap 95% CI (2,000 draws)
            pos_idx = np.where(y == 1)[0]
            neg_idx = np.where(y == 0)[0]
            aucs = []
            for _ in range(2000):
                idx = np.concatenate([rng.choice(pos_idx, len(pos_idx), replace=True), rng.choice(neg_idx, len(neg_idx), replace=True)])
                aucs.append(roc_auc_score(y[idx], scores[idx]))
            lo, hi = np.percentile(aucs, [2.5, 97.5])
            out[name] = {
                "roc_auc": round(auc, 4),
                "auc_ci95": [round(float(lo), 4), round(float(hi), 4)],
                "pr_auc": round(ap, 4),
            }
        # Paired bootstrap difference: polarity_benefit_lor vs naive_keyword_lor
        s_ben = np.array([r["benefit_log_or"] for r in sub_rows], dtype=float)
        s_nai = np.array([r["naive_log_or"] for r in sub_rows], dtype=float)
        s_tag = np.array([r["cond_tag_rate"] for r in sub_rows], dtype=float)
        pos_idx = np.where(y == 1)[0]
        neg_idx = np.where(y == 0)[0]
        diff_bn = []
        diff_bt = []
        for _ in range(2000):
            idx = np.concatenate([rng.choice(pos_idx, len(pos_idx), replace=True), rng.choice(neg_idx, len(neg_idx), replace=True)])
            diff_bn.append(roc_auc_score(y[idx], s_ben[idx]) - roc_auc_score(y[idx], s_nai[idx]))
            diff_bt.append(roc_auc_score(y[idx], s_ben[idx]) - roc_auc_score(y[idx], s_tag[idx]))
        out["delta_benefit_vs_naive"] = {
            "diff": round(float(roc_auc_score(y, s_ben) - roc_auc_score(y, s_nai)), 4),
            "ci95": [round(float(x), 4) for x in np.percentile(diff_bn, [2.5, 97.5])],
        }
        out["delta_benefit_vs_cond_tag"] = {
            "diff": round(float(roc_auc_score(y, s_ben) - roc_auc_score(y, s_tag)), 4),
            "ci95": [round(float(x), 4) for x in np.percentile(diff_bt, [2.5, 97.5])],
        }
        return out

    discrimination = {
        "all_benchmark": eval_disc(disc_rows),
        "perceptible_only": eval_disc([r for r in disc_rows if r["category"] == "perceptible"]),
        "silent_only": eval_disc([r for r in disc_rows if r["category"] == "silent"]),
    }

    # Polarity-trap showcase: weight-GAIN drugs (mirtazapine, olanzapine, pioglitazone, quetiapine, risperidone)
    # vs weight-LOSS drugs (semaglutide pre-2021, liraglutide pre-2014, topiramate pre-2012, bupropion pre-2014)
    polarity_audit: List[Dict[str, Any]] = []
    for label, drug_name, cond_pat, cut in [
        ("Semaglutide (pre-Wegovy)", "semaglutide", r"diabet", "2021-06-04"),
        ("Liraglutide (pre-Saxenda)", "liraglutide", r"diabet", "2014-12-23"),
        ("Topiramate (pre-Qsymia)", "topiramate", r"migrain|seizur", "2012-07-17"),
        ("Bupropion (pre-Contrave)", "bupropion", r"depress|\bmdd\b", "2014-09-10"),
        ("Mirtazapine (weight-gain control)", "mirtazapine", r"depress|insomn|anxiet", "2025-01-01"),
        ("Olanzapine (weight-gain control)", "olanzapine", r"bipolar|schizo|depress", "2025-01-01"),
        ("Pioglitazone (weight-gain T2D control)", "pioglitazone", r"diabet", "2025-01-01"),
        ("Quetiapine (weight-gain control)", "quetiapine", r"bipolar|schizo|insomn|depress", "2025-01-01"),
    ]:
        cre = re.compile(cond_pat, re.I)
        sub = [r for r in by_drug[drug_name] if r["date"] < cut and cre.search(r["cond"])]
        sc = score_subset(sub, "weight_loss")
        polarity_audit.append(
            {
                "label": label,
                "drug": drug_name,
                "n": sc["n"],
                "naive_rate": round(sc["naive_k"] / sc["n"], 4) if sc["n"] else 0.0,
                "benefit_rate": round(sc["benefit_k"] / sc["n"], 4) if sc["n"] else 0.0,
                "adverse_rate": round(sc["adverse_k"] / sc["n"], 4) if sc["n"] else 0.0,
                "net_benefit_share": round(sc["benefit_k"] / max(1, sc["benefit_k"] + sc["adverse_k"]), 4),
                "mean_rating_benefit": sc["mean_rating_benefit"],
                "mean_rating_adverse": sc["mean_rating_adverse"],
            }
        )

    return {
        "benchmark_pairs": pair_results,
        "discrimination": discrimination,
        "polarity_audit": polarity_audit,
        "disc_rows_summary": {
            "total": len(disc_rows),
            "positives": sum(1 for r in disc_rows if r["y"] == 1),
            "negatives": sum(1 for r in disc_rows if r["y"] == 0),
        },
    }


def evaluate_offlabel_and_frontier(rows: List[Dict[str, Any]]) -> Dict[str, Any]:
    clean_rows = [r for r in rows if not r["boilerplate"]]
    by_drug: Dict[str, List[Dict[str, Any]]] = collections.defaultdict(list)
    for r in clean_rows:
        by_drug[r["drug"]].append(r)

    cases_out: List[Dict[str, Any]] = []
    for oc in OFFLABEL_CASES:
        drug = oc["drug"]
        orig_re = re.compile(oc["orig_re"], re.I)
        ep_key = oc["endpoint"]
        ep = ENDPOINTS[ep_key]
        d_all = by_drug[drug]
        d_orig = [r for r in d_all if orig_re.search(r["cond"])]
        d_tc = [r for r in d_all if ep["cond_re"].search(r["cond"])]
        c_orig = []
        for cd in oc["comparators"]:
            c_orig.extend([r for r in by_drug[cd] if orig_re.search(r["cond"])])
        sd = score_subset(d_orig, ep_key)
        sc = score_subset(c_orig, ep_key)
        st = log_odds_ratio_eb(sd["benefit_k"], sd["n"], sc["benefit_k"], sc["n"])
        # Rating of off-label condition-tagged reviews vs original-indication reviews
        tc_rats = [r["rating"] for r in d_tc if r["rating"] is not None]
        orig_rats = [r["rating"] for r in d_orig if r["rating"] is not None]
        cases_out.append(
            {
                "id": oc["id"],
                "drug": drug,
                "label": oc["label"],
                "endpoint": ep_key,
                "n_total": len(d_all),
                "n_orig": len(d_orig),
                "n_offlabel_cond": len(d_tc),
                "offlabel_cond_share": round(len(d_tc) / max(1, len(d_all)), 4),
                "mean_rating_offlabel_cond": round(float(np.mean(tc_rats)), 3) if tc_rats else None,
                "mean_rating_orig_cond": round(float(np.mean(orig_rats)), 3) if orig_rats else None,
                "benefit_in_orig": st,
                "rating_lift_in_orig": sd["rating_lift_benefit"],
            }
        )

    # Focused deep-dive on propranolol & minoxidil (explicitly named in IDEAS.md)
    propr_rows = by_drug["propranolol"]
    propr_signals = {}
    for sig_name, pat in [
        ("performance_anxiety_text", r"stage\s+fright|public\s+speak|presentation|interview|audition|speech|perform"),
        ("tremor_shaking_text", r"tremor|shaking|shaky\s+hands|voice\s+shak"),
        ("pots_tachycardia_text", r"\bpots\b|postural\s+orthostatic|tachycardia|heart\s+rate|resting\s+heart"),
        ("ptsd_trauma_text", r"\bptsd\b|trauma|flashback|nightmare"),
        ("akathisia_text", r"akathisia|restless"),
        ("migraine_text", r"migraine|headache"),
    ]:
        cre = re.compile(pat, re.I)
        hits = [r for r in propr_rows if cre.search(r["text"])]
        rats = [r["rating"] for r in hits if r["rating"] is not None]
        propr_signals[sig_name] = {
            "n": len(hits),
            "share": round(len(hits) / max(1, len(propr_rows)), 4),
            "mean_rating": round(float(np.mean(rats)), 2) if rats else None,
            "earliest_year": min((r["year"] for r in hits), default=None),
        }

    minox_rows = by_drug["minoxidil"]
    minox_signals = {}
    for sig_name, pat in [
        ("oral_low_dose_text", r"\boral\b|\bpill\b|\btablet\b|2\.5\s*mg|1\.25\s*mg|5\s*mg|loniten"),
        ("topical_foam_liquid_text", r"\bfoam\b|\bliquid\b|\btopical\b|\bdropper\b|\bspray\b|\brogaine\b"),
        ("hair_regrowth_benefit", r"hair\s+(?:grew|growing|regrowth|thicker|fuller|coming\s+back)|new\s+hair|regrow"),
        ("beard_eyebrow_offlabel", r"\bbeard\b|\beyebrow|\beyelash|\bfacial\s+hair\b"),
        ("htn_hair_incidental", r"hair"),
    ]:
        cre = re.compile(pat, re.I)
        base = [r for r in minox_rows if re.search(r"blood\s+pressure|hypertens", r["cond"], re.I)] if sig_name == "htn_hair_incidental" else minox_rows
        hits = [r for r in base if cre.search(r["text"])]
        rats = [r["rating"] for r in hits if r["rating"] is not None]
        minox_signals[sig_name] = {
            "n": len(hits),
            "denom": len(base),
            "share": round(len(hits) / max(1, len(base)), 4),
            "mean_rating": round(float(np.mean(rats)), 2) if rats else None,
            "earliest_year": min((r["year"] for r in hits), default=None),
        }

    # Global unsupervised frontier scan across all drugs with >= 150 clean reviews
    # For each perceptible endpoint, score drugs whose primary condition is NOT that endpoint!
    scan_endpoints = ["weight_loss", "anxiety_calm", "chronic_pain", "hair_growth", "acne_skin", "hot_flashes", "smoking_cessation"]
    bg_rates: Dict[str, Tuple[int, int]] = {}
    for ep_key in scan_endpoints:
        ep = ENDPOINTS[ep_key]
        k_bg = 0
        n_bg = 0
        for r in clean_rows:
            if ep["cond_re"].search(r["cond"]):
                continue
            n_bg += 1
            if ep["benefit_re"].search(r["text"]) and not ep["adverse_re"].search(r["text"]):
                k_bg += 1
        bg_rates[ep_key] = (k_bg, n_bg)

    frontier_hits: List[Dict[str, Any]] = []
    for drug, drows in by_drug.items():
        if len(drows) < 150:
            continue
        top_cond = collections.Counter(r["cond"] for r in drows).most_common(1)[0][0]
        for ep_key in scan_endpoints:
            ep = ENDPOINTS[ep_key]
            # Exclude reviews already tagged with that endpoint
            non_ep = [r for r in drows if not ep["cond_re"].search(r["cond"])]
            if len(non_ep) < 100:
                continue
            # Also skip if >40% of the drug's reviews are ALREADY for this endpoint (it's already a primary use)
            ep_share = 1.0 - (len(non_ep) / len(drows))
            if ep_share > 0.40:
                continue
            sc = score_subset(non_ep, ep_key)
            if sc["benefit_k"] < 15:
                continue
            k_bg, n_bg = bg_rates[ep_key]
            st = log_odds_ratio_eb(sc["benefit_k"], sc["n"], k_bg - sc["benefit_k"], n_bg - sc["n"])
            if st["prr"] >= 3.0 and st["z"] >= 5.0:
                frontier_hits.append(
                    {
                        "drug": drug,
                        "top_condition": top_cond,
                        "endpoint": ep_key,
                        "endpoint_label": ep["label"],
                        "n_non_ep_reviews": sc["n"],
                        "benefit_k": sc["benefit_k"],
                        "benefit_rate": st["rate1"],
                        "bg_rate": st["rate0"],
                        "prr": st["prr"],
                        "log_or": st["log_or"],
                        "z": st["z"],
                        "rating_lift": sc["rating_lift_benefit"],
                        "offlabel_tag_share": round(ep_share, 4),
                    }
                )
    frontier_hits.sort(key=lambda x: (x["log_or"], x["z"]), reverse=True)

    # Embedding landscape summary for Figure 4: 2D density & semantic clusters of key repurposing pairs
    # Compute 2D histogram grid over [0, 1] x [0, 1] for overall density and weight-loss benefit rate
    valid_map = [r for r in clean_rows if not math.isnan(r["mx"]) and not math.isnan(r["my"])]
    xs = np.array([r["mx"] for r in valid_map])
    ys = np.array([r["my"] for r in valid_map])
    x_edges = np.linspace(float(np.percentile(xs, 1)), float(np.percentile(xs, 99)), 41)
    y_edges = np.linspace(float(np.percentile(ys, 1)), float(np.percentile(ys, 99)), 41)
    dens_grid, _, _ = np.histogram2d(xs, ys, bins=[x_edges, y_edges])
    wt_ep = ENDPOINTS["weight_loss"]
    wt_mask = np.array([bool(wt_ep["benefit_re"].search(r["text"]) and not wt_ep["adverse_re"].search(r["text"])) for r in valid_map])
    wt_grid, _, _ = np.histogram2d(xs[wt_mask], ys[wt_mask], bins=[x_edges, y_edges])
    with np.errstate(divide="ignore", invalid="ignore"):
        wt_rate_grid = np.where(dens_grid >= 25, wt_grid / dens_grid, np.nan)

    # Centroids for key focal drugs & conditions
    centroids = {}
    for label, fn_pred in [
        ("Semaglutide (pre-2021 T2D)", lambda r: r["drug"] == "semaglutide" and r["date"] < "2021-06-04" and bool(re.search(r"diabet", r["cond"], re.I))),
        ("Semaglutide (post-2021 Weight)", lambda r: r["drug"] == "semaglutide" and r["date"] >= "2021-06-04" and bool(re.search(r"weight|obes", r["cond"], re.I))),
        ("Weight Loss (all other drugs)", lambda r: r["drug"] != "semaglutide" and bool(re.search(r"weight\s*loss|obes", r["cond"], re.I))),
        ("Type 2 Diabetes (non-GLP1)", lambda r: r["drug"] in ("metformin", "glipizide", "sitagliptin", "pioglitazone") and bool(re.search(r"diabet", r["cond"], re.I))),
        ("Propranolol (HTN/Migraine)", lambda r: r["drug"] == "propranolol" and bool(re.search(r"blood\s+pressure|hypertens|migrain", r["cond"], re.I))),
        ("Propranolol (Anxiety)", lambda r: r["drug"] == "propranolol" and bool(re.search(r"anxiet|panic", r["cond"], re.I))),
        ("Minoxidil (Alopecia)", lambda r: r["drug"] == "minoxidil" and bool(re.search(r"alopec", r["cond"], re.I))),
    ]:
        pts = [(r["mx"], r["my"]) for r in valid_map if fn_pred(r)]
        if pts:
            arr = np.array(pts)
            centroids[label] = {
                "n": len(pts),
                "median_x": round(float(np.median(arr[:, 0])), 4),
                "median_y": round(float(np.median(arr[:, 1])), 4),
            }

    return {
        "offlabel_cases": cases_out,
        "propranolol_deep_dive": propr_signals,
        "minoxidil_deep_dive": minox_signals,
        "frontier_top_candidates": frontier_hits[:30],
        "semantic_map": {
            "n_mapped": len(valid_map),
            "x_edges": [round(float(v), 4) for v in x_edges],
            "y_edges": [round(float(v), 4) for v in y_edges],
            "density_grid": [[int(c) for c in row] for row in dens_grid.T],
            "weight_benefit_rate_grid": [[None if math.isnan(float(c)) else round(float(c), 4) for c in row] for row in wt_rate_grid.T],
            "centroids": centroids,
        },
    }


def main() -> None:
    print("Loading 501,411 reviews from data/drug/reviews-*.csv.gz ...")
    rows, ledger = load_corpus()
    print(f"Loaded {ledger['raw_total']:,} raw -> {ledger['deduplicated_analytic_total']:,} deduplicated -> {ledger['boilerplate_clean_analytic_total']:,} boilerplate-clean.")

    print("Evaluating strictly pre-approval historical benchmark (15 pairs + matched controls) ...")
    bench = evaluate_benchmark(rows)

    print("Evaluating off-label case studies, propranolol/minoxidil deep-dives, and global frontier scan ...")
    offlabel = evaluate_offlabel_and_frontier(rows)

    out = {
        "version": "v1_definitive",
        "generated_at_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "population_ledger": ledger,
        **bench,
        **offlabel,
    }
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {OUT_JSON}")

    # Concise summary stdout
    d_all = bench["discrimination"]["all_benchmark"]
    d_per = bench["discrimination"]["perceptible_only"]
    d_sil = bench["discrimination"]["silent_only"]
    print("\n=== DISCRIMINATION SUMMARY ===")
    for name, block in [("All (15 pos)", d_all), ("Perceptible (11 pos)", d_per), ("Silent (4 pos)", d_sil)]:
        print(f"  {name}: n={block['n_total']} (pos={block['n_pos']}, neg={block['n_neg']})")
        for m in ("naive_keyword_lor", "polarity_benefit_lor", "offlabel_cond_tag_rate", "benefit_plus_rating"):
            if m in block:
                print(f"    {m:<25} AUC={block[m]['roc_auc']:.4f} {block[m]['auc_ci95']} PR-AUC={block[m]['pr_auc']:.4f}")
    print("\n=== BENCHMARK PAIRS (PRE-APPROVAL BENEFIT CHANNEL) ===")
    for p in bench["benchmark_pairs"]:
        b = p["benefit_channel"]
        lt = p["lead_time"]
        print(
            f"  {p['id']:<20} [{p['category']:<11}] n={p['n_pre_orig']:>4} ben={b['rate1']*100:5.1f}% vs {b['rate0']*100:4.1f}% "
            f"PRR={b['prr']:5.2f} z={b['z']:5.2f} | preP3={lt['detected_pre_phase3']} leadFDA={lt['lead_months_before_fda']}m "
            f"| dRating={p['rating_signal']['lift_benefit']}"
        )
    print("\n=== TOP 12 FRONTIER UNAPPROVED/OFF-LABEL SIGNALS ===")
    for f in offlabel["frontier_top_candidates"][:12]:
        print(f"  {f['drug']:<18} ({f['top_condition'][:22]:<22}) -> {f['endpoint']:<18} n={f['n_non_ep_reviews']:>4} k={f['benefit_k']:>4} PRR={f['prr']:5.1f} z={f['z']:5.1f} dRat={f['rating_lift']}")


if __name__ == "__main__":
    main()
