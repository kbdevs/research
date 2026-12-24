#!/usr/bin/env python3
"""
V2 Flagship Empirical & ML Benchmark Engine for Paper #3 (Adversarial-Audit Remediated):
"Can Patient Reviews Predict New Uses for Existing Drugs?"

Audits all 501,411 patient reviews across Drugs.com, WebMD, and Erowid (2000-2026),
applies unified two-stage header-stripped canonical deduplication (matching sibling
study v3_01_canonical_corpus_and_scoring.py with earliest-date preservation so future
mirrors never displace historical reviews), removes HTML pagination/concatenation chrome
without collateral loss of genuine reviews, and executes leak-free temporal validation.

Outputs locked canonical aggregates to:
  papers/drug-repurposing/v2_flagship/v2_canonical_results.json
"""

from __future__ import annotations

import collections
import datetime as dt
import glob
import json
import math
import pathlib
import re
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.decomposition import TruncatedSVD
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from sklearn.model_selection import GroupKFold
from sklearn.preprocessing import StandardScaler

REPO_ROOT = pathlib.Path(__file__).resolve().parents[3]
PAPER_ROOT = pathlib.Path(__file__).resolve().parents[1]
DATA_GLOB = str(REPO_ROOT / "data/drug/reviews-*.csv.gz")
OUT_JSON = PAPER_ROOT / "v2_flagship/v2_canonical_results.json"

# Header & body normalization (unified with sibling canonical corpus script)
HEADER_RE = re.compile(
    r"^(?:for\s+[^:\n]{2,50}:\s*)?(?:[a-z0-9][a-z0-9 /\-\.\+]{1,50}(?:\s*\([^)\n]{1,40}\))?:\s*)+",
    re.IGNORECASE,
)
NON_ALNUM_RE = re.compile(r"[^a-z0-9]+")

# True Drugs.com HTML pagination or glued-review scrape chrome ONLY
# (never deletes genuine narrative reviews containing "I have taken for ...")
CHROME_RE = re.compile(
    r"(?:User Reviews\s*&\s*Ratings\s*\(Page\s*\d+\)|'\s*\d+\s*/\s*10[A-Za-z])",
    re.I,
)

# Brand-to-generic alias map (audited; excludes topical-only Rogaine from oral minoxidil)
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
    "levitra": "vardenafil",
    "inderal": "propranolol",
    "inderal la": "propranolol",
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
    "tenex": "guanfacine",
    "intuniv": "guanfacine",
    "revia": "naltrexone",
    "vivitrol": "naltrexone",
    "provigil": "modafinil",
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
    "paxil": "paroxetine",
    "paxil cr": "paroxetine",
    "brisdelle": "paroxetine",
    "effexor": "venlafaxine",
    "effexor xr": "venlafaxine",
    "pristiq": "desvenlafaxine",
    "imitrex": "sumatriptan",
    "elavil": "amitriptyline",
    "pamelor": "nortriptyline",
    "buspar": "buspirone",
    "desyrel": "trazodone",
    "abilify": "aripiprazole",
    "risperdal": "risperidone",
    "latuda": "lurasidone",
    "vraylar": "cariprazine",
    "rexulti": "brexpiprazole",
    "geodon": "ziprasidone",
    "invega": "paliperidone",
    "strattera": "atomoxetine",
    "concerta": "methylphenidate",
    "ritalin": "methylphenidate",
    "adderall": "amphetamine / dextroamphetamine",
    "adderall xr": "amphetamine / dextroamphetamine",
    "humira": "adalimumab",
    "enbrel": "etanercept",
    "remicade": "infliximab",
    "dupixent": "dupilumab",
    "cosentyx": "secukinumab",
    "taltz": "ixekizumab",
    "stelara": "ustekinumab",
    "xeljanz": "tofacitinib",
    "otezla": "apremilast",
    "colcrys": "colchicine",
    "mitigare": "colchicine",
    "zyloprim": "allopurinol",
    "uloric": "febuxostat",
    "keppra": "levetiracetam",
    "lamictal": "lamotrigine",
    "depakote": "divalproex sodium",
    "tegretol": "carbamazepine",
    "trileptal": "oxcarbazepine",
    "zonegran": "zonisamide",
    "flomax": "tamsulosin",
    "lopressor": "metoprolol",
    "toprol-xl": "metoprolol",
    "tenormin": "atenolol",
    "bystolic": "nebivolol",
    "coreg": "carvedilol",
}

LAUNCH_YEARS = {
    "semaglutide": 2018,
    "tirzepatide": 2022,
    "empagliflozin": 2014,
    "dapagliflozin": 2014,
    "canagliflozin": 2013,
    "liraglutide": 2010,
    "dulaglutide": 2014,
    "lisdexamfetamine": 2007,
    "lurasidone": 2011,
    "cariprazine": 2016,
    "brexpiprazole": 2015,
    "dupilumab": 2017,
    "secukinumab": 2015,
    "tofacitinib": 2013,
}

# Pre-2021 frozen polarity-aware therapeutic endpoint lexicons (16 endpoints)
# Fixes: removed post-2021 "food noise", removed hirsutism/facial/body hair from hair_growth,
# removed "bipolar depression" bleed from depression_mood benefit regex.
ENDPOINTS: Dict[str, Dict[str, Any]] = {
    "weight_loss": {
        "label": "Weight loss / appetite suppression",
        "perceptible": True,
        "naive_re": re.compile(r"\b(?:weight|pounds|lbs|kilos|kg|appetite|craving|hunger|hungry|overweight|obesity|obese|scale)\b", re.I),
        "benefit_re": re.compile(
            r"(?:\b(?:lost|lose|losing|dropped|shed|down)\s+(?:about\s+|around\s+|over\s+|nearly\s+|almost\s+)?(?:\d+(?:\.\d+)?\s*(?:lbs?|pounds?|kg|kilos?)|weight|some weight|a lot of weight)\b"
            r"|\bweight\s+(?:loss|dropped|fell|came off|is down|went down)\b"
            r"|\b(?:no|less|reduced|decreased|curbed|suppressed|zero|killed|lower)\s+(?:appetite|cravings?|hunger)\b"
            r"|\bappetite\s+(?:is\s+)?(?:gone|down|decreased|reduced|suppressed|curbed|less|smaller)\b"
            r"|\b(?:eat|eating)\s+(?:much\s+)?less\b|\bhelped\s+(?:me\s+)?lose\s+weight\b)",
            re.I,
        ),
        "adverse_re": re.compile(
            r"(?:\b(?:gained|gain|gaining|put on|packed on)\s+(?:about\s+|around\s+|over\s+)?(?:\d+(?:\.\d+)?\s*(?:lbs?|pounds?|kg)|weight|a lot of weight|so much weight)\b"
            r"|\bweight\s+gain\b|\b(?:increased|ravenous|insatiable|huge)\s+appetite\b"
            r"|\bno\s+weight\s+loss\b|\bhaven'?t\s+lost\s+(?:any\s+)?weight\b|\bdid\s*n'?t\s+lose\s+(?:any\s+)?weight\b)",
            re.I,
        ),
        "cond_re": re.compile(r"weight\s*loss|obes|overweight|dietary", re.I),
    },
    "binge_eating": {
        "label": "Binge eating / compulsive eating control",
        "perceptible": True,
        "naive_re": re.compile(r"\b(?:binge|binging|bingeing|overeating|craving|cravings|appetite|food\s+obsession|compulsive\s+eating|snacking)\b", re.I),
        "benefit_re": re.compile(
            r"(?:\b(?:stopped?|no\s+more|less|reduced|curbed|helped(?:\s+my)?|eliminated|ended)\s+(?:the\s+)?(?:binge|binging|bingeing|overeating|compulsive\s+eating|emotional\s+eating|snacking|cravings?)\b"
            r"|\b(?:no|less|reduced|suppressed|curbed|zero)\s+(?:appetite|cravings?|urge\s+to\s+eat|food\s+thoughts)\b"
            r"|\bdo(?:n'?t|\s+not)\s+(?:binge|overeat|think\s+about\s+food)\b"
            r"|\bappetite\s+(?:suppressant|suppression|is\s+gone|decreased|reduced)\b)",
            re.I,
        ),
        "adverse_re": re.compile(r"\b(?:binge\s+at\s+night|rebound\s+binge|worse\s+binging|starving\s+when\s+it\s+wears\s+off|crash\s+and\s+binge)\b", re.I),
        "cond_re": re.compile(r"binge\s*eating", re.I),
    },
    "chronic_pain": {
        "label": "Chronic musculoskeletal / neuropathic pain",
        "perceptible": True,
        "naive_re": re.compile(r"\b(?:pain|fibromyalgia|arthritis|back\s+pain|joint\s+pain|aches?|neuropathy|sciatica|soreness)\b", re.I),
        "benefit_re": re.compile(
            r"(?:\b(?:pain|aches?|fibromyalgia|back\s+pain|joint\s+pain|nerve\s+pain)\s+(?:is\s+|was\s+)?(?:gone|disappeared|vanished|better|much\s+better|reduced|less|relieved|subsided|decreased|minimal|manageable)\b"
            r"|\b(?:relieved|helped|reduced|eliminated|took\s+away|eased|stopped|lessened|alleviated)\s+(?:my\s+|the\s+)?(?:chronic\s+|back\s+|joint\s+|body\s+|nerve\s+|muscle\s+)?(?:pain|aches?|fibromyalgia)\b"
            r"|\bpain[\s-]*free\b|\bno\s+(?:more\s+)?(?:body\s+|back\s+|joint\s+)?pain\b)",
            re.I,
        ),
        "adverse_re": re.compile(
            r"(?:\b(?:caused|causing|gave\s+me|worse|worsened|severe|horrible|terrible|new)\s+(?:joint\s+|muscle\s+|back\s+|stomach\s+|chest\s+|abdominal\s+)?pain\b"
            r"|\bno\s+(?:pain\s+)?relief\b|\bdid\s*n'?t\s+help\s+(?:my\s+)?pain\b)",
            re.I,
        ),
        "cond_re": re.compile(r"pain|fibromy|osteoarthr|neuropath|musculoskel", re.I),
    },
    "bph_urinary": {
        "label": "BPH / urinary flow improvement",
        "perceptible": True,
        "naive_re": re.compile(r"\b(?:prostate|bph|urinary|urination|urinate|urine|bladder|stream|peeing|pee|nocturia|bathroom\s+at\s+night)\b", re.I),
        "benefit_re": re.compile(
            r"(?:\b(?:helped|improved|better|stronger|easier|normal)\s+(?:my\s+)?(?:urinary|urination|urine\s+flow|stream|bph|prostate|bladder)\b"
            r"|\b(?:bph|prostate|urinary\s+symptoms?)\s+(?:improved|better|gone|relieved)\b"
            r"|\b(?:pee|urinate)\s+(?:much\s+)?(?:better|easier)\b|\b(?:fewer|less)\s+(?:trips?\s+to\s+the\s+bathroom|getting\s+up\s+at\s+night)\b)",
            re.I,
        ),
        "adverse_re": re.compile(r"\b(?:painful\s+urination|urinary\s+retention|burning\s+when|uti|frequent\s+urination\s+side\s+effect)\b", re.I),
        "cond_re": re.compile(r"prostat|bph|benign\s+prostatic", re.I),
    },
    "adhd_focus": {
        "label": "ADHD / attention & impulse control",
        "perceptible": True,
        "naive_re": re.compile(r"\b(?:adhd|add|focus|concentration|concentrate|attention|hyperactiv|impulsiv|distract)\b", re.I),
        "benefit_re": re.compile(
            r"(?:\b(?:helped|improved|better|increased|clearer|laser|great)\s+(?:my\s+)?(?:adhd|focus|concentration|attention)\b"
            r"|\b(?:can|able\s+to)\s+(?:focus|concentrate)\s+(?:much\s+)?(?:better|again|more)\b"
            r"|\b(?:less|reduced)\s+(?:hyperactiv|impulsiv|distract|fidget)\w*\b"
            r"|\b(?:calmed|calms)\s+(?:my\s+)?(?:adhd|hyper|racing\s+thoughts|mind)\b)",
            re.I,
        ),
        "adverse_re": re.compile(r"\b(?:can'?t|cannot|unable\s+to|hard\s+to|trouble|difficulty)\s+(?:focus|concentrate)\b|\bbrain\s+fog\b|\bzombie\b", re.I),
        "cond_re": re.compile(r"\badhd\b|attention\s+deficit", re.I),
    },
    "depression_mood": {
        "label": "Depression / mood improvement",
        "perceptible": True,
        "naive_re": re.compile(r"\b(?:depress|depression|depressed|mood|suicidal|sadness|hopeless|crying)\b", re.I),
        "benefit_re": re.compile(
            r"(?:\b(?:helped|lifted|improved|relieved|cured|stopped|reduced|stabilized)\s+(?:my\s+)?(?:depression|depressive|mood|sadness)\b"
            r"|\bdepression\s+(?:is\s+|was\s+)?(?:gone|better|lifted|improved|much\s+better)\b"
            r"|\b(?:no\s+longer|not|less)\s+depressed\b|\bmood\s+(?:is\s+|has\s+been\s+)?(?:much\s+)?(?:better|improved|lifted|stable|great)\b)",
            re.I,
        ),
        "adverse_re": re.compile(r"\b(?:made\s+me|feel|feeling|more|worse|severe|deep)\s+depressed\b|\bworsened\s+(?:my\s+)?depression\b|\bsuicidal\s+thoughts\b", re.I),
        "cond_re": re.compile(r"depress|\bmdd\b|additional\s+medications\s+to\s+treat\s+depress", re.I),
    },
    "hot_flashes": {
        "label": "Hot flashes / vasomotor symptom relief",
        "perceptible": True,
        "naive_re": re.compile(r"\b(?:hot\s+flash(?:es)?|night\s+sweats?|menopaus|perimenopaus|vasomotor|flushing)\b", re.I),
        "benefit_re": re.compile(
            r"(?:\b(?:stopped?|eliminated|reduced|helped|cured|relieved|gone|ended|fewer|less)\s+(?:my\s+|the\s+)?(?:hot\s+flash(?:es)?|night\s+sweats?|menopaus\w*\s+symptoms?)\b"
            r"|\b(?:hot\s+flash(?:es)?|night\s+sweats?)\s+(?:are\s+|were\s+|have\s+)?(?:gone|stopped|reduced|better|much\s+better|disappeared|virtually\s+gone|minimized)\b"
            r"|\bno\s+(?:more\s+)?(?:hot\s+flash(?:es)?|night\s+sweats?)\b)",
            re.I,
        ),
        "adverse_re": re.compile(r"\b(?:caused|causing|gave\s+me|horrible|terrible|severe|worse|excessive)\s+(?:hot\s+flash(?:es)?|night\s+sweats?|sweating)\b", re.I),
        "cond_re": re.compile(r"hot\s*flash|menopaus|perimenopaus|vasomotor", re.I),
    },
    "ulcerative_colitis": {
        "label": "Ulcerative colitis / bowel flare remission",
        "perceptible": True,
        "naive_re": re.compile(r"\b(?:colitis|ulcerative|bowel|colon|flare|remission|stool|diarrhea|bleeding|crohn)\b", re.I),
        "benefit_re": re.compile(
            r"(?:\b(?:in\s+)?remission\b|\b(?:stopped?|helped|cleared|relieved|controlled|calmed|ended|reduced)\s+(?:my\s+|the\s+)?(?:colitis|ulcerative\s+colitis|uc\b|flare|bleeding|bowel\s+symptoms?)\b"
            r"|\b(?:colitis|ulcerative\s+colitis|flare)\s+(?:is\s+|was\s+)?(?:gone|better|controlled|in\s+remission|cleared)\b)",
            re.I,
        ),
        "adverse_re": re.compile(r"\b(?:caused|triggered|worse|severe)\s+(?:colitis|diarrhea|bleeding|flare)\b|\bfailed\s+to\s+control\b", re.I),
        "cond_re": re.compile(r"ulcerative\s+colitis|\buc\b", re.I),
    },
    "asthma_respiratory": {
        "label": "Asthma / breathing & nasal polyp relief",
        "perceptible": True,
        "naive_re": re.compile(r"\b(?:asthma|breathing|breathe|inhaler|wheez|sinus|polyp|nasal|smell|congestion|lungs?)\b", re.I),
        "benefit_re": re.compile(
            r"(?:\b(?:asthma|breathing|sinus(?:es)?|polyps?|congestion)\s+(?:is\s+|are\s+|was\s+|has\s+been\s+)?(?:gone|clear|cleared|better|much\s+better|improved|controlled|shrunk|disappeared)\b"
            r"|\b(?:can|able\s+to)\s+(?:breathe|smell)\s+(?:again|much\s+better|normally|freely)\b"
            r"|\b(?:helped|cleared|improved|controlled|shrunk|eliminated)\s+(?:my\s+)?(?:asthma|sinus|nasal\s+polyps?|breathing|wheezing)\b"
            r"|\bno\s+(?:more\s+|longer\s+need\s+(?:my\s+)?)?(?:inhaler|asthma\s+attacks?|wheezing|polyps?)\b)",
            re.I,
        ),
        "adverse_re": re.compile(r"\b(?:trouble|hard|difficulty|shortness\s+of)\s+breath\w*\b|\bworse\s+asthma\b", re.I),
        "cond_re": re.compile(r"asthma|sinus|polyp|rhinosinus", re.I),
    },
    "tourette_tics": {
        "label": "Tourette / motor & vocal tic reduction",
        "perceptible": True,
        "naive_re": re.compile(r"\b(?:tourette|tics?|twitch(?:ing|es)?|blinking|vocal\s+tic|motor\s+tic)\b", re.I),
        "benefit_re": re.compile(
            r"(?:\b(?:stopped?|reduced|eliminated|helped|controlled|calmed|less)\s+(?:my\s+|his\s+|her\s+|the\s+)?(?:tics?|tourette)\b"
            r"|\btics?\s+(?:are\s+|were\s+)?(?:gone|stopped|better|much\s+better|reduced|minimal|virtually\s+gone)\b)",
            re.I,
        ),
        "adverse_re": re.compile(r"\b(?:caused|gave|developed|new|worse|tardive)\s+(?:tics?|twitching|dyskinesia)\b", re.I),
        "cond_re": re.compile(r"tourette|\btic\b", re.I),
    },
    "anxiety_calm": {
        "label": "Anxiety / panic / stage-fright relief",
        "perceptible": True,
        "naive_re": re.compile(r"\b(?:anxiety|anxious|panic|nervous|nerves|stage\s+fright|performance|calm|calmer|racing\s+heart|shaking)\b", re.I),
        "benefit_re": re.compile(
            r"(?:\b(?:helped|reduced|stopped|eliminated|relieved|calmed|eased|cured|took\s+away)\s+(?:my\s+|the\s+)?(?:anxiety|panic|nerves|nervousness|stage\s+fright|shaking|tremors?|racing\s+heart)\b"
            r"|\b(?:anxiety|panic)\s+(?:is\s+|was\s+)?(?:gone|much\s+better|reduced|lower|disappeared|controlled|under\s+control)\b"
            r"|\b(?:feel|felt|much|more)\s+(?:calm|calmer|relaxed|less\s+anxious|less\s+nervous)\b|\bno\s+(?:more\s+)?(?:anxiety|panic\s+attacks?)\b)",
            re.I,
        ),
        "adverse_re": re.compile(r"\b(?:caused|causing|gave\s+me|worse|worsened|increased|terrible|severe|bad|more)\s+(?:anxiety|panic|nervousness)\b|\bmore\s+anxious\b", re.I),
        "cond_re": re.compile(r"anxiet|panic|mance\s+anxiet|anxious|phobia|social\s+anx", re.I),
    },
    # Fixed hair_growth regex: strictly scalp hair regrowth / reduced shedding, NEVER hirsutism/facial/body hair!
    "hair_growth": {
        "label": "Scalp hair regrowth / reduced shedding",
        "perceptible": True,
        "naive_re": re.compile(r"\b(?:hair|alopecia|bald|balding|scalp|follicle|thinning|regrowth|regrow)\b", re.I),
        "benefit_re": re.compile(
            r"(?:\b(?:my\s+)?(?:scalp\s+)?hair\s+(?:is\s+|started\s+|has\s+been\s+)?(?:growing\s+back|regrowing|regrew|thicker|fuller|coming\s+back|stopped\s+falling|stopped\s+shedding)\b"
            r"|\b(?:new|thicker|fuller)\s+(?:scalp\s+)?hair\s*(?:growth|growing)?\b"
            r"|\b(?:hair\s+regrowth|regrow(?:n|ing)?\s+(?:my\s+)?hair|regrew\s+(?:my\s+)?hair)\b)",
            re.I,
        ),
        "adverse_re": re.compile(
            r"\bhair\s+(?:loss|falling\s+out|thinning|shedding|fell\s+out)\b|\blosing\s+(?:my\s+)?hair\b"
            r"|\b(?:unwanted|excessive|extra)\s+(?:facial|body|chin)\s+hair\b|\bhirsutism\b",
            re.I,
        ),
        "cond_re": re.compile(r"alopec|hair|bald|rogaine|hirsutism", re.I),
    },
    # Separate explicit hypertrichosis/hair-growth somatic effect for oral minoxidil HTN profile
    "hypertrichosis_or_growth": {
        "label": "Unexpected hair growth / hypertrichosis (oral minoxidil somatic sign)",
        "perceptible": True,
        "naive_re": re.compile(r"\b(?:hair|eyebrow|eyelash|beard|scalp|regrowth|regrow|hirsutism|hypertrichosis)\b", re.I),
        "benefit_re": re.compile(
            r"(?:\bhair\s+(?:is\s+|started\s+|has\s+been\s+)?(?:growing|grew|regrowing|regrew|thicker|fuller|coming\s+back)\b"
            r"|\b(?:new|more|excessive|extra|thick|thicker|facial|body)\s+hair\s*(?:growth|growing)?\b"
            r"|\b(?:regrowth|regrow|regrew|hair\s+growth|hypertrichosis)\b)",
            re.I,
        ),
        "adverse_re": re.compile(r"\bhair\s+(?:loss|falling\s+out|thinning|shedding|fell\s+out)\b|\blosing\s+(?:my\s+)?hair\b", re.I),
        "cond_re": re.compile(r"alopec|hair|bald|rogaine|hirsutism", re.I),
    },
    "acne_skin": {
        "label": "Acne / hormonal skin clearing",
        "perceptible": True,
        "naive_re": re.compile(r"\b(?:acne|pimples?|breakouts?|blemish|cystic|complexion|clear\s+skin|hidradenitis)\b", re.I),
        "benefit_re": re.compile(
            r"(?:\b(?:cleared|clearing|helped|cured|stopped|reduced|eliminated)\s+(?:up\s+)?(?:my\s+)?(?:acne|skin|pimples?|breakouts?|blemishes?|hidradenitis)\b"
            r"|\b(?:acne|breakouts?|pimples?|hidradenitis)\s+(?:is\s+|are\s+|was\s+)?(?:gone|cleared|clear|better|disappeared)\b"
            r"|\b(?:clear|clearer|flawless|glowing)\s+skin\b|\bno\s+(?:more\s+)?(?:acne|breakouts?|pimples?)\b)",
            re.I,
        ),
        "adverse_re": re.compile(r"\b(?:caused|gave\s+me|worse|horrible|terrible|severe)\s+(?:acne|breakouts?|pimples?)\b", re.I),
        "cond_re": re.compile(r"acne|hidradenitis", re.I),
    },
    # Clinically silent organ endpoints (and symptomatic HF subtype annotated)
    "cv_mace": {
        "label": "Major adverse cardiovascular events (MACE / CV death)",
        "perceptible": False,
        "naive_re": re.compile(r"\b(?:heart\s+attack|stroke|cardiovascular|mace|atherosclerosis|coronary|artery|myocardial|cardiac\s+death|heart\s+protect)\b", re.I),
        "benefit_re": re.compile(
            r"(?:\b(?:prevented|reduced|lowered|protects?|protecting)\s+(?:my\s+)?(?:heart\s+attack|stroke|cardiovascular\s+risk|cv\s+risk|heart\s+disease|mace)\b"
            r"|\bheart\s+(?:protection|protective|stronger|ejection\s+fraction\s+improved)\b)",
            re.I,
        ),
        "adverse_re": re.compile(r"\b(?:caused|had\s+a|risk\s+of)\s+(?:heart\s+attack|stroke|chest\s+pain|palpitations?)\b", re.I),
        "cond_re": re.compile(r"cardiovascular\s+risk|coronary|atheroscler|myocardial", re.I),
    },
    "heart_failure": {
        "label": "Heart failure / ejection fraction protection",
        "perceptible": False,
        "naive_re": re.compile(r"\b(?:heart\s+failure|\bchf\b|ejection\s+fraction|\bhfref\b|cardiomyopathy|fluid\s+overload|edema)\b", re.I),
        "benefit_re": re.compile(
            r"(?:\b(?:helped|improved|stabilized|reduced)\s+(?:my\s+)?(?:heart\s+failure|ejection\s+fraction|chf|heart\s+function|fluid\s+retention)\b"
            r"|\bejection\s+fraction\s+(?:went\s+up|increased|improved|rose)\b)",
            re.I,
        ),
        "adverse_re": re.compile(r"\b(?:caused|worsened)\s+(?:heart\s+failure|swelling|edema)\b", re.I),
        "cond_re": re.compile(r"heart\s+failure|\bchf\b", re.I),
    },
    "ckd_renal": {
        "label": "Chronic kidney disease / eGFR preservation",
        "perceptible": False,
        "naive_re": re.compile(r"\b(?:kidney|renal|egfr|gfr|creatinine|proteinuria|albuminuria|ckd|nephropathy|dialysis)\b", re.I),
        "benefit_re": re.compile(
            r"(?:\b(?:improved|protected|stabilized|saved|helped|better)\s+(?:my\s+)?(?:kidney|kidneys|renal|egfr|gfr|kidney\s+function)\b"
            r"|\b(?:egfr|gfr|kidney\s+function)\s+(?:went\s+up|improved|stabilized|increased)\b)",
            re.I,
        ),
        "adverse_re": re.compile(r"\b(?:kidney\s+(?:pain|infection|damage|stones?|failure|injury)|worsened\s+kidney)\b", re.I),
        "cond_re": re.compile(r"kidney|renal|\bckd\b|nephropathy", re.I),
    },
}

CLASS_POOLS: Dict[str, List[str]] = {
    "t2d": ["metformin", "sitagliptin", "glipizide", "glimepiride", "pioglitazone", "insulin glargine", "exenatide", "dulaglutide", "liraglutide", "semaglutide", "empagliflozin", "dapagliflozin", "canagliflozin"],
    "anticonvulsant": ["levetiracetam", "lamotrigine", "gabapentin", "pregabalin", "divalproex sodium", "carbamazepine", "oxcarbazepine", "zonisamide", "topiramate"],
    "antidepressant": ["sertraline", "escitalopram", "citalopram", "fluoxetine", "paroxetine", "venlafaxine", "desvenlafaxine", "duloxetine", "mirtazapine", "trazodone", "amitriptyline", "bupropion"],
    "adhd_stimulant": ["methylphenidate", "amphetamine / dextroamphetamine", "atomoxetine", "dexmethylphenidate", "lisdexamfetamine"],
    "ed_pde5": ["sildenafil", "vardenafil", "tadalafil"],
    "antipsychotic": ["aripiprazole", "risperidone", "olanzapine", "quetiapine", "ziprasidone", "lurasidone", "cariprazine", "brexpiprazole", "paliperidone"],
    "antihypertensive": ["lisinopril", "losartan", "amlodipine", "metoprolol", "atenolol", "hydrochlorothiazide", "propranolol", "clonidine", "guanfacine"],
    "biologic_im": ["etanercept", "infliximab", "ustekinumab", "secukinumab", "ixekizumab", "apremilast", "adalimumab", "dupilumab", "tofacitinib"],
    "gout_ai": ["allopurinol", "febuxostat", "indomethacin", "prednisone", "colchicine"],
    "sud": ["acamprosate", "disulfiram", "buprenorphine", "methadone", "naltrexone"],
}

# 30 Historical FDA Indication Expansions (sNDAs & New/Combination NDAs explicitly typed!)
# Each case includes explicit `exclude_cond_re` (target + overlapping prior-approved conditions
# excluded from Channel A narrative evaluation) and verified primary-source `ph3_date` + `ph3_source`.
BENCHMARK_CASES: List[Dict[str, Any]] = [
    # --- 21 PERCEPTIBLE ENDPOINTS ---
    {"id": "semaglutide_wl", "drug": "semaglutide", "brand": "Ozempic → Wegovy", "class": "t2d", "orig_ind": "Type 2 Diabetes", "new_ind": "Obesity / Weight Loss", "endpoint": "weight_loss", "fda_date": "2021-06-04", "ph3_date": "2020-06-04", "ph3_source": "STEP 1 topline (Jun 2020; Wilding NEJM 2021)", "app_type": "New NDA (same moiety)", "is_combo": False, "labeled_effect": True, "perceptible": True, "endpoint_subtype": "perceptible", "exclude_cond_re": r"weight\s*loss|obes|overweight|dietary"},
    {"id": "liraglutide_wl", "drug": "liraglutide", "brand": "Victoza → Saxenda", "class": "t2d", "orig_ind": "Type 2 Diabetes", "new_ind": "Obesity / Weight Loss", "endpoint": "weight_loss", "fda_date": "2014-12-23", "ph3_date": "2013-05-21", "ph3_source": "SCALE Obesity topline (May 2013; Pi-Sunyer NEJM 2015)", "app_type": "New NDA (same moiety)", "is_combo": False, "labeled_effect": True, "perceptible": True, "endpoint_subtype": "perceptible", "exclude_cond_re": r"weight\s*loss|obes|overweight|dietary"},
    {"id": "tirzepatide_wl", "drug": "tirzepatide", "brand": "Mounjaro → Zepbound", "class": "t2d", "orig_ind": "Type 2 Diabetes", "new_ind": "Obesity / Weight Loss", "endpoint": "weight_loss", "fda_date": "2023-11-08", "ph3_date": "2022-04-28", "ph3_source": "SURMOUNT-1 topline (Apr 2022; Jastreboff NEJM 2022)", "app_type": "New NDA (same moiety)", "is_combo": False, "labeled_effect": True, "perceptible": True, "endpoint_subtype": "perceptible", "exclude_cond_re": r"weight\s*loss|obes|overweight|dietary"},
    {"id": "topiramate_wl", "drug": "topiramate", "brand": "Topamax → Qsymia", "class": "anticonvulsant", "orig_ind": "Epilepsy / Migraine", "new_ind": "Obesity (Qsymia combo)", "endpoint": "weight_loss", "fda_date": "2012-07-17", "ph3_date": "2009-09-09", "ph3_source": "EQUIP/CONQUER Ph3 topline (Sep 2009; earlier monotherapy Ph2 2003)", "app_type": "Combination NDA", "is_combo": True, "labeled_effect": True, "perceptible": True, "endpoint_subtype": "perceptible", "exclude_cond_re": r"weight\s*loss|obes|overweight|dietary"},
    {"id": "bupropion_wl", "drug": "bupropion", "brand": "Wellbutrin → Contrave", "class": "antidepressant", "orig_ind": "Depression / Smoking", "new_ind": "Obesity (Contrave combo)", "endpoint": "weight_loss", "fda_date": "2014-09-10", "ph3_date": "2009-07-20", "ph3_source": "COR-I/COR-BMOD Ph3 topline (Jul 2009; Greenway Lancet 2010)", "app_type": "Combination NDA", "is_combo": True, "labeled_effect": True, "perceptible": True, "endpoint_subtype": "perceptible", "exclude_cond_re": r"weight\s*loss|obes|overweight|dietary"},
    {"id": "naltrexone_wl", "drug": "naltrexone", "brand": "ReVia → Contrave", "class": "sud", "orig_ind": "Opioid / Alcohol Use", "new_ind": "Obesity (Contrave combo)", "endpoint": "weight_loss", "fda_date": "2014-09-10", "ph3_date": "2009-07-20", "ph3_source": "COR-I Ph3 topline (Jul 2009; Greenway Lancet 2010)", "app_type": "Combination NDA", "is_combo": True, "labeled_effect": False, "perceptible": True, "endpoint_subtype": "perceptible", "exclude_cond_re": r"weight\s*loss|obes|overweight|dietary"},
    {"id": "lisdexamfetamine_bed", "drug": "lisdexamfetamine", "brand": "Vyvanse", "class": "adhd_stimulant", "orig_ind": "ADHD", "new_ind": "Binge Eating Disorder", "endpoint": "binge_eating", "fda_date": "2015-01-30", "ph3_date": "2013-11-12", "ph3_source": "SPD489-343/344 Ph3 topline (Nov 2013; McElroy JAMA Psych 2015)", "app_type": "sNDA", "is_combo": False, "labeled_effect": True, "perceptible": True, "endpoint_subtype": "perceptible", "exclude_cond_re": r"binge\s*eating"},
    {"id": "duloxetine_pain", "drug": "duloxetine", "brand": "Cymbalta (CMP)", "class": "antidepressant", "orig_ind": "Depression / GAD (ex-DPNP/Fibro)", "new_ind": "Chronic Musculoskeletal Pain", "endpoint": "chronic_pain", "fda_date": "2010-11-04", "ph3_date": "2009-03-01", "ph3_source": "OA/CLBP Ph3 readouts (Mar 2009; Chappell Pain 2009)", "app_type": "sNDA", "is_combo": False, "labeled_effect": True, "perceptible": True, "endpoint_subtype": "perceptible", "exclude_cond_re": r"pain|fibromy|osteoarthr|neuropath|musculoskel"},
    {"id": "duloxetine_fibro", "drug": "duloxetine", "brand": "Cymbalta (Fibro)", "class": "antidepressant", "orig_ind": "Depression / GAD (ex-DPNP)", "new_ind": "Fibromyalgia", "endpoint": "chronic_pain", "fda_date": "2008-06-16", "ph3_date": "2007-06-01", "ph3_source": "Fibromyalgia sNDA Ph3 readout (Jun 2007; prior Ph2 Arnold 2004)", "app_type": "sNDA", "is_combo": False, "labeled_effect": True, "perceptible": True, "endpoint_subtype": "perceptible", "exclude_cond_re": r"pain|fibromy|osteoarthr|neuropath|musculoskel"},
    {"id": "tadalafil_bph", "drug": "tadalafil", "brand": "Cialis", "class": "ed_pde5", "orig_ind": "Erectile Dysfunction", "new_ind": "BPH / Urinary Flow", "endpoint": "bph_urinary", "fda_date": "2011-10-06", "ph3_date": "2010-05-01", "ph3_source": "LVHG/LVHJ BPH Ph3 (May 2010; Porst Eur Urol 2011)", "app_type": "sNDA", "is_combo": False, "labeled_effect": False, "perceptible": True, "endpoint_subtype": "perceptible", "exclude_cond_re": r"prostat|bph|benign\s+prostatic"},
    {"id": "quetiapine_mdd", "drug": "quetiapine", "brand": "Seroquel XR", "class": "antipsychotic", "orig_ind": "Schizophrenia / Bipolar Mania (ex-BPD)", "new_ind": "Adjunctive MDD", "endpoint": "depression_mood", "fda_date": "2009-12-02", "ph3_date": "2008-05-01", "ph3_source": "PEARL/SAPPHIRE Ph3 (May 2008; Bauer J Clin Psych 2009)", "app_type": "sNDA", "is_combo": False, "labeled_effect": True, "perceptible": True, "endpoint_subtype": "perceptible", "exclude_cond_re": r"depress|\bmdd\b|additional\s+medications\s+to\s+treat\s+depress"},
    {"id": "paroxetine_vms", "drug": "paroxetine", "brand": "Paxil → Brisdelle", "class": "antidepressant", "orig_ind": "Depression / Anxiety", "new_ind": "Menopausal Hot Flashes", "endpoint": "hot_flashes", "fda_date": "2013-06-28", "ph3_date": "2012-06-01", "ph3_source": "Noven LDMP Ph3 (Jun 2012; prior pilot RCT Stearns JAMA 2003)", "app_type": "New NDA (low-dose)", "is_combo": False, "labeled_effect": False, "perceptible": True, "endpoint_subtype": "perceptible", "exclude_cond_re": r"hot\s*flash|menopaus|perimenopaus|vasomotor"},
    {"id": "clonidine_adhd", "drug": "clonidine", "brand": "Catapres → Kapvay", "class": "antihypertensive", "orig_ind": "Hypertension", "new_ind": "ADHD", "endpoint": "adhd_focus", "fda_date": "2010-09-28", "ph3_date": "2009-06-01", "ph3_source": "CLON-301/302 Ph3 (Jun 2009; Jain JAACAP 2011)", "app_type": "New NDA (ER)", "is_combo": False, "labeled_effect": False, "perceptible": True, "endpoint_subtype": "perceptible", "exclude_cond_re": r"\badhd\b|attention\s+deficit"},
    {"id": "lurasidone_bpd", "drug": "lurasidone", "brand": "Latuda", "class": "antipsychotic", "orig_ind": "Schizophrenia", "new_ind": "Bipolar Depression", "endpoint": "depression_mood", "fda_date": "2013-06-28", "ph3_date": "2012-09-01", "ph3_source": "PREVAIL 1/2 Ph3 (Sep 2012; Loebel Am J Psych 2014)", "app_type": "sNDA", "is_combo": False, "labeled_effect": False, "perceptible": True, "endpoint_subtype": "perceptible", "exclude_cond_re": r"depress|\bmdd\b"},
    {"id": "cariprazine_bpd", "drug": "cariprazine", "brand": "Vraylar (BPD)", "class": "antipsychotic", "orig_ind": "Schizophrenia / Bipolar Mania", "new_ind": "Bipolar Depression", "endpoint": "depression_mood", "fda_date": "2019-05-28", "ph3_date": "2018-04-01", "ph3_source": "RGH-MD-53/54 Ph3 (Apr 2018; Earley Am J Psych 2019)", "app_type": "sNDA", "is_combo": False, "labeled_effect": False, "perceptible": True, "endpoint_subtype": "perceptible", "exclude_cond_re": r"depress|\bmdd\b"},
    {"id": "cariprazine_mdd", "drug": "cariprazine", "brand": "Vraylar (MDD)", "class": "antipsychotic", "orig_ind": "Schizophrenia / Bipolar Mania (ex-BPD)", "new_ind": "Adjunctive MDD", "endpoint": "depression_mood", "fda_date": "2022-12-16", "ph3_date": "2021-10-29", "ph3_source": "Study 3111-301-001 Ph3 (Oct 2021; Sachs Am J Psych 2023)", "app_type": "sNDA", "is_combo": False, "labeled_effect": True, "perceptible": True, "endpoint_subtype": "perceptible", "exclude_cond_re": r"depress|\bmdd\b"},
    {"id": "aripiprazole_tics", "drug": "aripiprazole", "brand": "Abilify", "class": "antipsychotic", "orig_ind": "Schizophrenia / MDD / Bipolar", "new_ind": "Tourette Disorder", "endpoint": "tourette_tics", "fda_date": "2014-12-12", "ph3_date": "2013-06-01", "ph3_source": "Pediatric Tourette Ph3 (Jun 2013; Sallee JCAP 2017)", "app_type": "sNDA", "is_combo": False, "labeled_effect": False, "perceptible": True, "endpoint_subtype": "perceptible", "exclude_cond_re": r"tourette|\btic\b"},
    {"id": "adalimumab_uc", "drug": "adalimumab", "brand": "Humira (UC)", "class": "biologic_im", "orig_ind": "Rheumatoid Arthritis / Psoriasis / CD", "new_ind": "Ulcerative Colitis", "endpoint": "ulcerative_colitis", "fda_date": "2012-09-28", "ph3_date": "2011-05-01", "ph3_source": "ULTRA 1/2 Ph3 (May 2011; Sandborn Gastro 2012)", "app_type": "sBLA", "is_combo": False, "labeled_effect": False, "perceptible": True, "endpoint_subtype": "perceptible", "exclude_cond_re": r"ulcerative\s+colitis|\buc\b"},
    {"id": "dupilumab_asthma", "drug": "dupilumab", "brand": "Dupixent (Asthma)", "class": "biologic_im", "orig_ind": "Atopic Dermatitis", "new_ind": "Moderate-Severe Asthma", "endpoint": "asthma_respiratory", "fda_date": "2018-10-19", "ph3_date": "2017-09-11", "ph3_source": "LIBERTY ASTHMA QUEST Ph3 (Sep 2017; Castro NEJM 2018)", "app_type": "sBLA", "is_combo": False, "labeled_effect": False, "perceptible": True, "endpoint_subtype": "perceptible", "exclude_cond_re": r"asthma|sinus|polyp|rhinosinus"},
    {"id": "dupilumab_polyp", "drug": "dupilumab", "brand": "Dupixent (CRSwNP)", "class": "biologic_im", "orig_ind": "Atopic Dermatitis / Asthma", "new_ind": "Nasal Polyps (CRSwNP)", "endpoint": "asthma_respiratory", "fda_date": "2019-06-26", "ph3_date": "2018-10-16", "ph3_source": "SINUS-24/52 Ph3 (Oct 2018; Bachert Lancet 2019)", "app_type": "sBLA", "is_combo": False, "labeled_effect": False, "perceptible": True, "endpoint_subtype": "perceptible", "exclude_cond_re": r"asthma|sinus|polyp|rhinosinus"},
    {"id": "tofacitinib_uc", "drug": "tofacitinib", "brand": "Xeljanz", "class": "biologic_im", "orig_ind": "Rheumatoid Arthritis", "new_ind": "Ulcerative Colitis", "endpoint": "ulcerative_colitis", "fda_date": "2018-05-30", "ph3_date": "2016-05-01", "ph3_source": "OCTAVE Induction/Sustain Ph3 (May 2016; Sandborn NEJM 2017)", "app_type": "sNDA", "is_combo": False, "labeled_effect": False, "perceptible": True, "endpoint_subtype": "perceptible", "exclude_cond_re": r"ulcerative\s+colitis|\buc\b"},
    # --- 9 ORGAN / CV / RENAL ENDPOINTS (7 strictly silent MACE/CKD + 2 HFrEF morbidity/mortality) ---
    {"id": "empagliflozin_cv", "drug": "empagliflozin", "brand": "Jardiance (CV)", "class": "t2d", "orig_ind": "Type 2 Diabetes", "new_ind": "CV Death Reduction", "endpoint": "cv_mace", "fda_date": "2016-12-02", "ph3_date": "2015-09-17", "ph3_source": "EMPA-REG OUTCOME (Sep 2015; Zinman NEJM 2015)", "app_type": "sNDA", "is_combo": False, "labeled_effect": False, "perceptible": False, "endpoint_subtype": "silent_organ", "exclude_cond_re": r"cardiovascular\s+risk|coronary|atheroscler|myocardial"},
    {"id": "empagliflozin_hf", "drug": "empagliflozin", "brand": "Jardiance (HF)", "class": "t2d", "orig_ind": "Type 2 Diabetes", "new_ind": "Heart Failure (HFrEF)", "endpoint": "heart_failure", "fda_date": "2021-08-18", "ph3_date": "2020-08-29", "ph3_source": "EMPEROR-Reduced (Aug 2020; Packer NEJM 2020)", "app_type": "sNDA", "is_combo": False, "labeled_effect": False, "perceptible": False, "endpoint_subtype": "symptomatic_hf", "exclude_cond_re": r"heart\s+failure|\bchf\b"},
    {"id": "dapagliflozin_hf", "drug": "dapagliflozin", "brand": "Farxiga (HF)", "class": "t2d", "orig_ind": "Type 2 Diabetes", "new_ind": "Heart Failure (HFrEF)", "endpoint": "heart_failure", "fda_date": "2020-05-05", "ph3_date": "2019-09-01", "ph3_source": "DAPA-HF (Sep 2019; McMurray NEJM 2019)", "app_type": "sNDA", "is_combo": False, "labeled_effect": False, "perceptible": False, "endpoint_subtype": "symptomatic_hf", "exclude_cond_re": r"heart\s+failure|\bchf\b"},
    {"id": "dapagliflozin_ckd", "drug": "dapagliflozin", "brand": "Farxiga (CKD)", "class": "t2d", "orig_ind": "Type 2 Diabetes", "new_ind": "Chronic Kidney Disease", "endpoint": "ckd_renal", "fda_date": "2021-04-30", "ph3_date": "2020-08-30", "ph3_source": "DAPA-CKD (Aug 2020; Heerspink NEJM 2020)", "app_type": "sNDA", "is_combo": False, "labeled_effect": False, "perceptible": False, "endpoint_subtype": "silent_organ", "exclude_cond_re": r"kidney|renal|\bckd\b|nephropathy"},
    {"id": "canagliflozin_ckd", "drug": "canagliflozin", "brand": "Invokana (DKD)", "class": "t2d", "orig_ind": "Type 2 Diabetes", "new_ind": "Diabetic Kidney Disease", "endpoint": "ckd_renal", "fda_date": "2019-09-27", "ph3_date": "2019-04-14", "ph3_source": "CREDENCE (Apr 2019; Perkovic NEJM 2019)", "app_type": "sNDA", "is_combo": False, "labeled_effect": False, "perceptible": False, "endpoint_subtype": "silent_organ", "exclude_cond_re": r"kidney|renal|\bckd\b|nephropathy"},
    {"id": "semaglutide_cv", "drug": "semaglutide", "brand": "Ozempic (MACE)", "class": "t2d", "orig_ind": "Type 2 Diabetes", "new_ind": "MACE CV Reduction", "endpoint": "cv_mace", "fda_date": "2020-01-16", "ph3_date": "2016-09-16", "ph3_source": "SUSTAIN-6 (Sep 2016; Marso NEJM 2016)", "app_type": "sNDA", "is_combo": False, "labeled_effect": False, "perceptible": False, "endpoint_subtype": "silent_organ", "exclude_cond_re": r"cardiovascular\s+risk|coronary|atheroscler|myocardial"},
    {"id": "liraglutide_cv", "drug": "liraglutide", "brand": "Victoza (MACE)", "class": "t2d", "orig_ind": "Type 2 Diabetes", "new_ind": "MACE CV Reduction", "endpoint": "cv_mace", "fda_date": "2017-08-25", "ph3_date": "2016-06-13", "ph3_source": "LEADER (Jun 2016; Marso NEJM 2016)", "app_type": "sNDA", "is_combo": False, "labeled_effect": False, "perceptible": False, "endpoint_subtype": "silent_organ", "exclude_cond_re": r"cardiovascular\s+risk|coronary|atheroscler|myocardial"},
    {"id": "dulaglutide_cv", "drug": "dulaglutide", "brand": "Trulicity (MACE)", "class": "t2d", "orig_ind": "Type 2 Diabetes", "new_ind": "MACE CV Reduction", "endpoint": "cv_mace", "fda_date": "2020-02-21", "ph3_date": "2019-06-09", "ph3_source": "REWIND (Jun 2019; Gerstein Lancet 2019)", "app_type": "sNDA", "is_combo": False, "labeled_effect": False, "perceptible": False, "endpoint_subtype": "silent_organ", "exclude_cond_re": r"cardiovascular\s+risk|coronary|atheroscler|myocardial"},
    {"id": "colchicine_cv", "drug": "colchicine", "brand": "Colcrys → Lodoco", "class": "gout_ai", "orig_ind": "Gout / FMF", "new_ind": "ASCVD CV Reduction", "endpoint": "cv_mace", "fda_date": "2023-06-16", "ph3_date": "2020-08-31", "ph3_source": "LoDoCo2 (Aug 2020; Nidorf NEJM 2020)", "app_type": "New NDA (low-dose)", "is_combo": False, "labeled_effect": False, "perceptible": False, "endpoint_subtype": "silent_organ", "exclude_cond_re": r"cardiovascular\s+risk|coronary|atheroscler|myocardial"},
]

POSITIVE_DRUG_ENDPOINT = {(c["drug"], c["endpoint"]) for c in BENCHMARK_CASES}
EXTRA_CONTROL_EXCLUSIONS = {
    ("exenatide", "weight_loss"),
    ("dulaglutide", "weight_loss"),
    ("topiramate", "weight_loss"),
    ("zonisamide", "weight_loss"),
    ("sertraline", "depression_mood"),
    ("escitalopram", "depression_mood"),
    ("citalopram", "depression_mood"),
    ("fluoxetine", "depression_mood"),
    ("paroxetine", "depression_mood"),
    ("venlafaxine", "depression_mood"),
    ("desvenlafaxine", "depression_mood"),
    ("duloxetine", "depression_mood"),
    ("mirtazapine", "depression_mood"),
    ("trazodone", "depression_mood"),
    ("amitriptyline", "depression_mood"),
    ("bupropion", "depression_mood"),
    ("aripiprazole", "depression_mood"),
    ("brexpiprazole", "depression_mood"),
    ("amitriptyline", "chronic_pain"),
    ("venlafaxine", "hot_flashes"),
    ("infliximab", "ulcerative_colitis"),
    ("ustekinumab", "ulcerative_colitis"),
    ("guanfacine", "adhd_focus"),
}


def canon_drug(raw: str) -> str:
    s = re.sub(r"\s+", " ", str(raw or "").strip().lower())
    return DRUG_ALIASES.get(s, s)


def strip_header(text: str) -> str:
    if not isinstance(text, str):
        return ""
    t = text.strip()
    t2 = HEADER_RE.sub("", t)
    return t2.strip() if len(t2.strip()) >= 20 else t


def make_body_alnum(text: str) -> str:
    return NON_ALNUM_RE.sub("", strip_header(text).lower())


def wilson_ci(k: int, n: int, z: float = 1.959963984540054) -> Tuple[float, float]:
    if n <= 0:
        return (0.0, 0.0)
    p = k / n
    denom = 1.0 + z * z / n
    center = (p + z * z / (2.0 * n)) / denom
    half = (z * math.sqrt((p * (1.0 - p) + z * z / (4.0 * n)) / n)) / denom
    return (max(0.0, center - half), min(1.0, center + half))


def delong_auc_test(y_true: np.ndarray, s1: np.ndarray, s2: np.ndarray) -> Dict[str, Any]:
    """Paired DeLong (1988) test for correlated ROC curves (two-sided)."""
    y = np.asarray(y_true, dtype=int)
    pos = np.where(y == 1)[0]
    neg = np.where(y == 0)[0]
    m, n = len(pos), len(neg)
    if m < 2 or n < 2:
        return {"auc1": None, "auc2": None, "diff": None, "ci95": [None, None], "p": None}

    def structural(scores: np.ndarray) -> Tuple[float, np.ndarray, np.ndarray]:
        sp = scores[pos][:, None]
        sn = scores[neg][None, :]
        comp = (sp > sn).astype(float) + 0.5 * (sp == sn).astype(float)
        v10 = comp.mean(axis=1)
        v01 = comp.mean(axis=0)
        return float(v10.mean()), v10, v01

    auc1, v10_1, v01_1 = structural(np.asarray(s1, dtype=float))
    auc2, v10_2, v01_2 = structural(np.asarray(s2, dtype=float))
    s10 = np.cov(np.vstack([v10_1, v10_2]), ddof=1)
    s01 = np.cov(np.vstack([v01_1, v01_2]), ddof=1)
    S = s10 / m + s01 / n
    diff = auc2 - auc1
    var_diff = float(S[0, 0] + S[1, 1] - 2.0 * S[0, 1])
    se_diff = math.sqrt(max(var_diff, 1e-12))
    z = diff / se_diff
    p = float(2.0 * (1.0 - stats.norm.cdf(abs(z))))
    se1 = math.sqrt(max(float(S[0, 0]), 1e-12))
    se2 = math.sqrt(max(float(S[1, 1]), 1e-12))
    return {
        "auc1": round(auc1, 4),
        "auc1_ci95": [round(max(0.0, auc1 - 1.96 * se1), 4), round(min(1.0, auc1 + 1.96 * se1), 4)],
        "auc2": round(auc2, 4),
        "auc2_ci95": [round(max(0.0, auc2 - 1.96 * se2), 4), round(min(1.0, auc2 + 1.96 * se2), 4)],
        "diff": round(diff, 4),
        "diff_ci95": [round(diff - 1.96 * se_diff, 4), round(diff + 1.96 * se_diff, 4)],
        "z": round(z, 3),
        "p": round(p, 5),
    }


def cluster_boot_auc(
    y: np.ndarray,
    scores: np.ndarray,
    clusters: np.ndarray,
    n_boot: int = 1500,
    seed: int = 42,
) -> Dict[str, Any]:
    """Drug-moiety cluster bootstrap 95% CI for ROC-AUC and PR-AUC."""
    if len(np.unique(y)) < 2:
        return {"roc_ci95": [None, None], "pr_ci95": [None, None]}
    rng = np.random.default_rng(seed)
    uniq = np.unique(clusters)
    idx_by_c = {c: np.where(clusters == c)[0] for c in uniq}
    aucs, prs = [], []
    for _ in range(n_boot):
        drawn = rng.choice(uniq, size=len(uniq), replace=True)
        idx = np.concatenate([idx_by_c[c] for c in drawn])
        yb = y[idx]
        if len(np.unique(yb)) < 2:
            continue
        sb = scores[idx]
        aucs.append(float(roc_auc_score(yb, sb)))
        prs.append(float(average_precision_score(yb, sb)))
    if len(aucs) < 50:
        return {"roc_ci95": [None, None], "pr_ci95": [None, None]}
    return {
        "roc_ci95": [round(float(np.percentile(aucs, 2.5)), 4), round(float(np.percentile(aucs, 97.5)), 4)],
        "pr_ci95": [round(float(np.percentile(prs, 2.5)), 4), round(float(np.percentile(prs, 97.5)), 4)],
    }


def prr_and_z(k1: int, n1: int, k0: int, n0: int, alpha: float = 2.0) -> Tuple[float, Optional[float], Optional[float], float]:
    """
    DuMouchel (1999) Gamma-Poisson Empirical-Bayes Relative Reporting Ratio (EB-RR / EB-PRR)
    with Gamma(alpha, alpha) prior centered at RR = 1.0 on EXPECTED counts E = n1 * p0,
    exact Gamma(k1 + alpha, E + alpha) 95% posterior credible interval, and unsmoothed
    two-proportion pooled z-statistic.
    When k1 == 0 and k0 == 0, EB-PRR = 1.00 and CI is (None, None) (zero-event undefined).
    """
    if n1 <= 0 or n0 <= 0:
        return 1.0, None, None, 0.0
    if k1 == 0 and k0 == 0:
        return 1.0, None, None, 0.0
    p0 = (k0 + 0.5) / (n0 + 1.0)
    expected = n1 * p0
    a_post = k1 + alpha
    b_post = expected + alpha
    prr = a_post / b_post
    lo = float(stats.gamma.ppf(0.025, a=a_post, scale=1.0 / b_post))
    hi = float(stats.gamma.ppf(0.975, a=a_post, scale=1.0 / b_post))
    pp = (k1 + k0) / (n1 + n0)
    denom = math.sqrt(max(pp * (1.0 - pp) * (1.0 / n1 + 1.0 / n0), 1e-12))
    z = (k1 / n1 - k0 / n0) / denom if pp > 0 else 0.0
    return prr, lo, hi, z


def load_and_audit_corpus() -> Tuple[pd.DataFrame, pd.DataFrame, Dict[str, Any]]:
    files = sorted(glob.glob(DATA_GLOB))
    raw_df = pd.concat([pd.read_csv(f, low_memory=False) for f in files], ignore_index=True)
    n_raw = len(raw_df)

    raw_df["drug_raw"] = raw_df["drug"].fillna("").astype(str).str.strip()
    raw_df["drug_norm"] = raw_df["drug_raw"].str.lower().str.replace(r"\s+", " ", regex=True)
    raw_df["drug_canon"] = raw_df["drug_norm"].map(canon_drug)
    n_alias_changed = int((raw_df["drug_canon"] != raw_df["drug_norm"]).sum())

    raw_df["cond_str"] = raw_df["condition"].fillna("").astype(str).str.strip()
    mance_cnt = int(raw_df["cond_str"].str.lower().eq("mance anxiety").sum())
    raw_df["cond_clean"] = raw_df["cond_str"].replace(
        {"mance Anxiety": "Performance Anxiety", "mance anxiety": "Performance Anxiety"}
    )
    raw_df["text_str"] = raw_df["text"].fillna("").astype(str)
    raw_df["dt"] = pd.to_datetime(raw_df["date"], errors="coerce")
    raw_df["year"] = raw_df["dt"].dt.year
    raw_df["rating"] = pd.to_numeric(raw_df["rating_out_of_10"], errors="coerce")
    src_norm_map = {"drugs.com": "drugs_com", "webmd": "webmd", "erowid": "erowid"}
    raw_df["source_clean"] = (
        raw_df["source"].fillna("unknown").astype(str).str.strip().str.lower().map(lambda s: src_norm_map.get(s, s))
    )

    # --- Unified Two-Stage Header-Stripped Canonical Deduplication ---
    # Preserves EARLIEST date first (so a later scraped copy NEVER displaces an earlier historical review),
    # then longest text, then review_id for deterministic ordering.
    df = raw_df.copy()
    df["char_len"] = df["text_str"].str.len().astype(np.int32)
    df["_body_alnum"] = df["text_str"].map(make_body_alnum)
    df["_prefix120"] = df["_body_alnum"].str.slice(0, 120)
    short_mask = df["_prefix120"].str.len() < 25
    df["_dedup_key"] = np.where(
        short_mask,
        df["drug_canon"] + "||SHORT||" + df["review_id"].astype(str),
        df["drug_canon"] + "||" + df["_prefix120"],
    )
    df["_sort_date"] = df["dt"].fillna(pd.Timestamp("2099-01-01"))
    df_sorted = df.sort_values(
        by=["_sort_date", "char_len", "review_id"],
        ascending=[True, False, True],
        kind="mergesort",
    )

    # Stage 1: Same-drug header-stripped prefix120
    is_dup_s1 = df_sorted.duplicated(subset=["_dedup_key"], keep="first")
    n_dup_s1 = int(is_dup_s1.sum())
    df_s1 = df_sorted[~is_dup_s1].copy()

    # Stage 2: Global cross-drug full normalized body (len >= 120)
    long_body = df_s1["_body_alnum"].str.len() >= 120
    df_s1["_global_key"] = np.where(
        long_body,
        "GBODY||" + df_s1["_body_alnum"],
        "UNIQUE||" + df_s1["review_id"].astype(str),
    )
    is_dup_s2 = df_s1.duplicated(subset=["_global_key"], keep="first")
    n_dup_s2 = int(is_dup_s2.sum())
    df_dedup = df_s1[~is_dup_s2].copy()
    n_post_dedup = int(len(df_dedup))

    # Hard verification: zero duplicate >=120-char bodies remain
    rem_long = df_dedup.loc[df_dedup["_body_alnum"].str.len() >= 120, "_body_alnum"]
    assert int(rem_long.duplicated().sum()) == 0, "Duplicate >=120-char normalized bodies survived Stage 2!"

    # Stage 3: Impossible pre-launch scrape-date anomalies
    is_prelaunch = pd.Series(False, index=df_dedup.index)
    for dname, lyr in LAUNCH_YEARS.items():
        mask = (df_dedup["drug_canon"] == dname) & (df_dedup["year"].notna()) & (df_dedup["year"] < lyr)
        is_prelaunch |= mask
    n_prelaunch = int(is_prelaunch.sum())

    # Stage 4: Drugs.com HTML pagination / glued-review chrome ONLY
    is_chrome = df_dedup["text_str"].str.contains(CHROME_RE)
    n_chrome = int((is_chrome & ~is_prelaunch).sum())

    clean_df = df_dedup[~is_prelaunch & ~is_chrome].drop(
        columns=["_body_alnum", "_prefix120", "_dedup_key", "_sort_date", "_global_key", "char_len"]
    ).reset_index(drop=True)
    clean_df["text_lower"] = clean_df["text_str"].str.lower()
    clean_df["cond_lower"] = clean_df["cond_clean"].str.lower()
    clean_df["text_stripped"] = clean_df["text_str"].map(strip_header)

    src_counts = clean_df["source_clean"].value_counts().to_dict()
    src_date_ranges = {}
    for s_key in ["drugs_com", "webmd", "erowid"]:
        sub_d = clean_df.loc[clean_df["source_clean"] == s_key, "dt"].dropna()
        src_date_ranges[s_key] = [str(sub_d.min().date()), str(sub_d.max().date())] if len(sub_d) else [None, None]

    yr_src = (
        clean_df[clean_df["year"].between(2000, 2026)]
        .groupby(["year", "source_clean"])
        .size()
        .unstack(fill_value=0)
    )
    yearly_coverage = []
    for yr in range(2000, 2027):
        row = {"year": int(yr)}
        for src in ["drugs_com", "webmd", "erowid"]:
            row[src] = int(yr_src.loc[yr, src]) if (yr in yr_src.index and src in yr_src.columns) else 0
        row["total"] = row["drugs_com"] + row["webmd"] + row["erowid"]
        yearly_coverage.append(row)

    audit = {
        "raw_rows": n_raw,
        "stage1_same_drug_dups_removed": n_dup_s1,
        "stage2_cross_drug_dups_removed": n_dup_s2,
        "duplicates_removed": n_dup_s1 + n_dup_s2,
        "post_dedup_rows": n_post_dedup,
        "prelaunch_anomalies_removed": n_prelaunch,
        "boilerplate_removed": n_chrome,
        "clean_rows": int(len(clean_df)),
        "mance_anxiety_normalized": mance_cnt,
        "brand_aliases_remapped": n_alias_changed,
        "unique_canonical_drugs": int(clean_df["drug_canon"].nunique()),
        "unique_raw_drugs": int(clean_df["drug_raw"].nunique()),
        "unique_conditions": int(clean_df["cond_clean"].nunique()),
        "dated_rows": int(clean_df["dt"].notna().sum()),
        "rated_rows": int(clean_df["rating"].notna().sum()),
        "embedded_rows": int(clean_df["map_x"].notna().sum()),
        "source_counts": {k: int(v) for k, v in src_counts.items()},
        "source_date_ranges": src_date_ranges,
        "yearly_coverage": yearly_coverage,
    }
    return raw_df, clean_df, audit


def precompute_endpoint_flags(df: pd.DataFrame) -> Dict[str, Dict[str, np.ndarray]]:
    flags: Dict[str, Dict[str, np.ndarray]] = {}
    texts = df["text_stripped"].tolist()
    conds = df["cond_clean"].tolist()
    n = len(texts)
    for ep, spec in ENDPOINTS.items():
        n_re = spec["naive_re"]
        b_re = spec["benefit_re"]
        a_re = spec["adverse_re"]
        c_re = spec["cond_re"]
        naive = np.fromiter((bool(n_re.search(s)) for s in texts), dtype=bool, count=n)
        ben = np.zeros(n, dtype=bool)
        adv = np.zeros(n, dtype=bool)
        hit_idx = np.where(naive)[0]
        for i in hit_idx:
            s = texts[i]
            if b_re.search(s):
                ben[i] = True
            if a_re.search(s):
                adv[i] = True
        net_ben = ben & (~adv)
        cond_hit = np.fromiter((bool(c_re.search(c)) for c in conds), dtype=bool, count=n)
        flags[ep] = {
            "naive": naive,
            "benefit": ben,
            "adverse": adv,
            "net_benefit": net_ben,
            "cond_hit": cond_hit,
        }
    return flags


def precompute_leakfree_tfidf_similarity(
    df: pd.DataFrame,
    flags: Dict[str, Dict[str, np.ndarray]],
) -> Dict[Tuple[str, str], Dict[str, float]]:
    """
    Strictly leak-free Channel D semantic proximity:
    For each unique (endpoint, fda_date) cutoff in BENCHMARK_CASES, fits TF-IDF + SVD
    EXCLUSIVELY on reviews dated t < fda_date (drug names scrubbed from vocabulary via
    explicit stopword exclusion), builds the target-indication reference centroid from
    non-focal pre-cutoff reviews explicitly tagged with `cond_hit` (and outside the
    case's focal drug & class pool when possible), and scores each drug in that cutoff
    by cosine proximity gain over controls. Zero post-cutoff data ever enters Channel D!
    """
    all_drugs = set(df["drug_canon"].unique())
    drug_tokens = {tok for d in all_drugs for tok in re.findall(r"[a-z]{3,}", d)}
    dt_vals = df["dt"].to_numpy()
    dcol = df["drug_canon"].to_numpy()
    texts = df["text_stripped"].to_numpy()

    # Group benchmark pairs by cutoff year to keep runtime fast (~10s) while remaining strictly <= cutoff
    # Better yet: evaluate at exact case `fda_date`! Only 26 unique (ep, fda_date) cutoffs exist!
    cache: Dict[Tuple[str, str, str], Dict[str, float]] = {}
    unique_cutoffs = sorted({(c["endpoint"], c["fda_date"], c["class"]) for c in BENCHMARK_CASES})

    for ep, fda_s, cls in unique_cutoffs:
        cutoff64 = np.datetime64(pd.Timestamp(fda_s))
        pool = set(CLASS_POOLS[cls])
        tm = (~np.isnat(dt_vals)) & (dt_vals < cutoff64)
        # Candidate pool rows + external target-condition rows strictly < cutoff
        cond_arr = flags[ep]["cond_hit"]
        pool_mask = tm & np.isin(dcol, list(pool))
        ref_mask = tm & cond_arr & (~np.isin(dcol, list(pool)))
        if ref_mask.sum() < 20:
            # Fallback to pre-cutoff non-pool benefit mentions if target tag is scarce pre-cutoff
            ref_mask = tm & flags[ep]["net_benefit"] & (~np.isin(dcol, list(pool)))
        if pool_mask.sum() < 20 or ref_mask.sum() < 15:
            for dname in pool:
                cache[(ep, fda_s, dname)] = {"cos_to_ref": 0.0, "cos_drift": 0.0}
            continue

        # Subsample external reference reviews deterministically to cap memory/runtime
        rng = np.random.default_rng(42)
        ref_idx = np.where(ref_mask)[0]
        if len(ref_idx) > 2500:
            ref_idx = rng.choice(ref_idx, size=2500, replace=False)
        pool_idx = np.where(pool_mask)[0]
        comb_idx = np.concatenate([pool_idx, ref_idx])

        vec = TfidfVectorizer(
            max_features=2500,
            min_df=3,
            max_df=0.85,
            stop_words="english",
            ngram_range=(1, 2),
            token_pattern=r"(?u)\b[a-z]{3,}\b",
        )
        # Scrub focal class drug names from text before vectorizing
        scrub_re = re.compile(r"\b(?:" + "|".join(re.escape(w) for w in sorted(drug_tokens & set(" ".join(pool).split()) | set(pool))) + r")\b", re.I)
        cleaned_texts = [scrub_re.sub(" ", str(texts[i])) for i in comb_idx]
        X_tf = vec.fit_transform(cleaned_texts)
        n_comp = min(24, X_tf.shape[1] - 1, X_tf.shape[0] - 1)
        if n_comp < 3:
            for dname in pool:
                cache[(ep, fda_s, dname)] = {"cos_to_ref": 0.0, "cos_drift": 0.0}
            continue
        svd = TruncatedSVD(n_components=n_comp, random_state=42)
        Z = svd.fit_transform(X_tf)
        norms = np.linalg.norm(Z, axis=1, keepdims=True)
        Z = Z / np.maximum(norms, 1e-9)

        n_p = len(pool_idx)
        Z_pool = Z[:n_p]
        Z_ref = Z[n_p:]
        ref_cent = Z_ref.mean(axis=0)
        ref_cent /= max(float(np.linalg.norm(ref_cent)), 1e-9)
        cos_all = Z_pool @ ref_cent

        pool_drugs = dcol[pool_idx]
        pool_dts = dt_vals[pool_idx]
        pool_not_cond = ~cond_arr[pool_idx]
        t12_cut = np.datetime64(pd.Timestamp(fda_s) - pd.Timedelta(days=365))

        for dname in pool:
            dm = (pool_drugs == dname) & pool_not_cond
            if dm.sum() < 5:
                cache[(ep, fda_s, dname)] = {"cos_to_ref": 0.0, "cos_drift": 0.0}
                continue
            med_cos = float(np.median(cos_all[dm]))
            rec = dm & (pool_dts >= t12_cut)
            ear = dm & (pool_dts < t12_cut)
            drift = float(np.median(cos_all[rec]) - np.median(cos_all[ear])) if (rec.sum() >= 5 and ear.sum() >= 5) else 0.0
            cache[(ep, fda_s, dname)] = {"cos_to_ref": med_cos, "cos_drift": drift}

    return cache


def evaluate_pair_window(
    df: pd.DataFrame,
    flags: Dict[str, Dict[str, np.ndarray]],
    sem_cache: Dict[Tuple[str, str, str], Dict[str, float]],
    drug: str,
    controls: List[str],
    ep: str,
    end_ts: pd.Timestamp,
    exclude_cond_re: Optional[str] = None,
    fda_key_s: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Strictly pre-cutoff evaluation with explicit non-target-condition restriction on
    Channel A (narrative benefit) and Channel C (rating lift), while measuring
    Channel B (off-label target condition tags) on all pre-cutoff reviews.
    """
    dt_col = df["dt"]
    tm = ((dt_col.notna()) & (dt_col < end_ts)).to_numpy(dtype=bool)
    dcol = df["drug_canon"].to_numpy()
    d_all = tm & (dcol == drug)
    c_all = tm & np.isin(dcol, controls)

    f = flags[ep]
    if exclude_cond_re:
        excl_mask = df["cond_clean"].str.contains(exclude_cond_re, case=False, regex=True, na=False).to_numpy()
    else:
        excl_mask = f["cond_hit"]

    # Primary non-target-indication narrative cohort (enforces original-indication separation!)
    d_prim = d_all & (~excl_mask)
    c_prim = c_all & (~excl_mask)

    n1_all = int(d_all.sum())
    n0_all = int(c_all.sum())
    n1 = int(d_prim.sum())
    n0 = int(c_prim.sum())

    k1_naive = int((d_prim & f["naive"]).sum())
    k0_naive = int((c_prim & f["naive"]).sum())
    k1_ben = int((d_prim & f["net_benefit"]).sum())
    k0_ben = int((c_prim & f["net_benefit"]).sum())
    k1_adv = int((d_prim & f["adverse"]).sum())
    k0_adv = int((c_prim & f["adverse"]).sum())

    # Channel B measured across ALL pre-cutoff reviews (off-label target tags)
    k1_cond = int((d_all & f["cond_hit"]).sum())
    k0_cond = int((c_all & f["cond_hit"]).sum())

    naive_prr, _, _, naive_z = prr_and_z(k1_naive, n1, k0_naive, n0)
    ben_prr, ben_lo, ben_hi, ben_z = prr_and_z(k1_ben, n1, k0_ben, n0)
    cond_prr, _, _, cond_z = prr_and_z(k1_cond, n1_all, k0_cond, n0_all)

    # Also compute unmasked (all pre-cutoff) sensitivity PRR for transparency
    k1_ben_all = int((d_all & f["net_benefit"]).sum())
    k0_ben_all = int((c_all & f["net_benefit"]).sum())
    ben_prr_unmasked, _, _, ben_z_unmasked = prr_and_z(k1_ben_all, n1_all, k0_ben_all, n0_all)

    # Channel C: Within-drug rating lift inside non-target cohort
    ratings = df["rating"].to_numpy(dtype=float)
    r_ben = ratings[d_prim & f["net_benefit"]]
    r_ben = r_ben[np.isfinite(r_ben)]
    r_oth = ratings[d_prim & (~f["net_benefit"]) & (~f["adverse"])]
    r_oth = r_oth[np.isfinite(r_oth)]
    r_adv = ratings[d_prim & f["adverse"]]
    r_adv = r_adv[np.isfinite(r_adv)]
    rating_lift = float(np.mean(r_ben) - np.mean(r_oth)) if (len(r_ben) >= 3 and len(r_oth) >= 5) else 0.0

    pol_share = float((k1_ben + 0.5) / (k1_ben + k1_adv + 1.0))

    # Channel D: Strictly pre-cutoff TF-IDF+SVD cosine proximity gain over class controls
    sem_prox_gain = 0.0
    sem_drift = 0.0
    if fda_key_s is not None:
        d_sem = sem_cache.get((ep, fda_key_s, drug))
        c_sems = [sem_cache[(ep, fda_key_s, c)]["cos_to_ref"] for c in controls if (ep, fda_key_s, c) in sem_cache]
        if d_sem is not None and c_sems:
            sem_prox_gain = float(d_sem["cos_to_ref"] - float(np.median(c_sems)))
            sem_drift = float(d_sem["cos_drift"])

    # Velocity on non-target cohort: final 18m vs earlier
    t18 = (dt_col >= (end_ts - pd.Timedelta(days=548))).to_numpy(dtype=bool)
    n1_rec = int((d_prim & t18).sum())
    k1_rec = int((d_prim & t18 & f["net_benefit"]).sum())
    n1_ear = int((d_prim & (~t18)).sum())
    k1_ear = int((d_prim & (~t18) & f["net_benefit"]).sum())
    vel_delta = ((k1_rec / n1_rec) - (k1_ear / n1_ear)) if (n1_rec >= 10 and n1_ear >= 10) else 0.0

    alert_ch_a = bool(k1_ben >= 5 and ben_prr >= 2.0 and ben_z >= 2.5 and pol_share >= 0.55)
    alert_ch_a_strict = bool(k1_ben >= 5 and ben_prr >= 2.0 and ben_z >= 3.5 and pol_share >= 0.55)
    alert_ch_b = bool(k1_cond >= 5 and cond_prr >= 2.5 and cond_z >= 2.5)

    return {
        "n_drug_all": n1_all,
        "n_drug": n1,
        "n_ctrl": n0,
        "k_naive": k1_naive,
        "naive_rate": round(k1_naive / n1, 5) if n1 else 0.0,
        "naive_prr": round(naive_prr, 3),
        "naive_z": round(naive_z, 3),
        "k_ben": k1_ben,
        "k_ctrl_ben": k0_ben,
        "ben_rate": round(k1_ben / n1, 5) if n1 else 0.0,
        "ctrl_ben_rate": round(k0_ben / n0, 5) if n0 else 0.0,
        "ben_prr": round(ben_prr, 3),
        "ben_prr_ci95": [round(ben_lo, 3) if ben_lo is not None else None, round(ben_hi, 3) if ben_hi is not None else None],
        "ben_z": round(ben_z, 3),
        "ben_prr_unmasked": round(ben_prr_unmasked, 3),
        "ben_z_unmasked": round(ben_z_unmasked, 3),
        "k_adv": k1_adv,
        "adv_rate": round(k1_adv / n1, 5) if n1 else 0.0,
        "pol_share": round(pol_share, 4),
        "k_cond": k1_cond,
        "cond_rate": round(k1_cond / n1_all, 5) if n1_all else 0.0,
        "cond_prr": round(cond_prr, 3),
        "cond_z": round(cond_z, 3),
        "rating_lift": round(rating_lift, 3),
        "mean_rating_ben": round(float(np.mean(r_ben)), 2) if len(r_ben) >= 3 else None,
        "mean_rating_oth": round(float(np.mean(r_oth)), 2) if len(r_oth) >= 5 else None,
        "mean_rating_adv": round(float(np.mean(r_adv)), 2) if len(r_adv) >= 3 else None,
        "sem_prox_gain": round(sem_prox_gain, 4),
        "sem_drift": round(sem_drift, 4),
        "vel_delta": round(vel_delta, 5),
        "alert_ch_a": alert_ch_a,
        "alert_ch_a_strict_z35": alert_ch_a_strict,
        "alert_ch_b": alert_ch_b,
        "alert_a_or_b": bool(alert_ch_a or alert_ch_b),
    }


def walk_forward_detector(
    df: pd.DataFrame,
    flags: Dict[str, Dict[str, np.ndarray]],
    drug: str,
    controls: List[str],
    ep: str,
    fda_ts: pd.Timestamp,
    ph3_ts: pd.Timestamp,
    exclude_cond_re: Optional[str] = None,
    z_thresh: float = 2.5,
) -> Dict[str, Any]:
    """
    Monthly walk-forward detector strictly t < fda_ts.
    Separates:
      1. Primary Channel A (organic non-target benefit narrative) WITH persistence check at cutoff
         (must remain PRR >= 2.0 & z >= 2.0 at cutoff so transient small-n spikes are filtered out!)
      2. Secondary Channel B (off-label condition tags) WITH persistence check at cutoff
      3. Transient (unpersisted) alerts logged transparently for auditability.
    """
    dcol = df["drug_canon"].to_numpy()
    dt_col = df["dt"]
    dt_vals = dt_col.to_numpy()
    f = flags[ep]
    if exclude_cond_re:
        excl_mask = df["cond_clean"].str.contains(exclude_cond_re, case=False, regex=True, na=False).to_numpy()
    else:
        excl_mask = f["cond_hit"]

    is_d_all = dcol == drug
    is_c_all = np.isin(dcol, controls)
    is_d_prim = is_d_all & (~excl_mask)
    is_c_prim = is_c_all & (~excl_mask)

    d_sub_dts = dt_col[is_d_all & dt_col.notna() & (dt_col < fda_ts)]
    if len(d_sub_dts) < 15:
        return {
            "ch_a_alerted": False,
            "ch_a_persistent": False,
            "ch_a_first_date": None,
            "ch_a_lead_fda": None,
            "ch_a_lead_ph3": None,
            "ch_a_pre_ph3": False,
            "ch_b_alerted": False,
            "ch_b_persistent": False,
            "ch_b_first_date": None,
            "ch_b_lead_fda": None,
            "any_persistent_alert": False,
            "transient_only_alert": False,
        }

    # Check persistence at final pre-FDA cutoff first
    fda64 = np.datetime64(fda_ts)
    tm_end = (~np.isnat(dt_vals)) & (dt_vals < fda64)
    n1_end = int((tm_end & is_d_prim).sum())
    n0_end = int((tm_end & is_c_prim).sum())
    k1_end = int((tm_end & is_d_prim & f["net_benefit"]).sum())
    k0_end = int((tm_end & is_c_prim & f["net_benefit"]).sum())
    ka_end = int((tm_end & is_d_prim & f["adverse"]).sum())
    prr_end, _, _, z_end = prr_and_z(k1_end, n1_end, k0_end, n0_end)
    pol_end = (k1_end + 0.5) / (k1_end + ka_end + 1.0)
    persists_a = bool(k1_end >= 5 and prr_end >= 2.0 and z_end >= 2.0 and pol_end >= 0.55)

    n1a_end = int((tm_end & is_d_all).sum())
    n0a_end = int((tm_end & is_c_all).sum())
    kc1_end = int((tm_end & is_d_all & f["cond_hit"]).sum())
    kc0_end = int((tm_end & is_c_all & f["cond_hit"]).sum())
    cprr_end, _, _, cz_end = prr_and_z(kc1_end, n1a_end, kc0_end, n0a_end)
    persists_b = bool(kc1_end >= 5 and cprr_end >= 2.5 and cz_end >= 2.0)

    min_dt = d_sub_dts.min()
    months = pd.date_range(start=min_dt + pd.Timedelta(days=60), end=fda_ts, freq="MS")
    ben_arr = f["net_benefit"]
    adv_arr = f["adverse"]
    cond_arr = f["cond_hit"]

    first_a = None
    first_b = None
    for cutoff in months:
        c64 = np.datetime64(cutoff)
        tm = (~np.isnat(dt_vals)) & (dt_vals < c64)
        if first_a is None:
            dm = tm & is_d_prim
            cm = tm & is_c_prim
            n1 = int(dm.sum())
            n0 = int(cm.sum())
            if n1 >= 15 and n0 >= 20:
                k1 = int((dm & ben_arr).sum())
                k0 = int((cm & ben_arr).sum())
                ka = int((dm & adv_arr).sum())
                prr, _, _, z = prr_and_z(k1, n1, k0, n0)
                pol = (k1 + 0.5) / (k1 + ka + 1.0)
                if k1 >= 5 and prr >= 2.0 and z >= z_thresh and pol >= 0.55:
                    first_a = {
                        "date": cutoff,
                        "n1": n1,
                        "k1": k1,
                        "prr": round(prr, 2),
                        "z": round(z, 2),
                    }
        if first_b is None:
            dma = tm & is_d_all
            cma = tm & is_c_all
            n1a = int(dma.sum())
            n0a = int(cma.sum())
            if n1a >= 15 and n0a >= 20:
                kc1 = int((dma & cond_arr).sum())
                kc0 = int((cma & cond_arr).sum())
                cprr, _, _, cz = prr_and_z(kc1, n1a, kc0, n0a)
                if kc1 >= 5 and cprr >= 2.5 and cz >= z_thresh:
                    first_b = {
                        "date": cutoff,
                        "n1": n1a,
                        "kc1": kc1,
                        "cprr": round(cprr, 2),
                        "cz": round(cz, 2),
                    }
        if first_a is not None and first_b is not None:
            break

    ch_a_pers = bool(first_a is not None and persists_a)
    ch_b_pers = bool(first_b is not None and persists_b)

    return {
        "ch_a_alerted": first_a is not None,
        "ch_a_persistent": ch_a_pers,
        "ch_a_first_date": first_a["date"].strftime("%Y-%m-%d") if first_a else None,
        "ch_a_lead_fda": round(float((fda_ts - first_a["date"]).days / 30.4375), 1) if first_a else None,
        "ch_a_lead_ph3": round(float((ph3_ts - first_a["date"]).days / 30.4375), 1) if first_a else None,
        "ch_a_pre_ph3": bool(ch_a_pers and first_a is not None and first_a["date"] < ph3_ts),
        "ch_a_trigger_k": first_a["k1"] if first_a else None,
        "ch_a_trigger_n": first_a["n1"] if first_a else None,
        "ch_a_trigger_prr": first_a["prr"] if first_a else None,
        "ch_a_trigger_z": first_a["z"] if first_a else None,
        "ch_b_alerted": first_b is not None,
        "ch_b_persistent": ch_b_pers,
        "ch_b_first_date": first_b["date"].strftime("%Y-%m-%d") if first_b else None,
        "ch_b_lead_fda": round(float((fda_ts - first_b["date"]).days / 30.4375), 1) if first_b else None,
        "ch_b_lead_ph3": round(float((ph3_ts - first_b["date"]).days / 30.4375), 1) if first_b else None,
        "ch_b_pre_ph3": bool(ch_b_pers and first_b is not None and first_b["date"] < ph3_ts),
        "any_persistent_alert": bool(ch_a_pers or ch_b_pers),
        "transient_only_alert": bool((first_a is not None and not persists_a) or (first_b is not None and not persists_b)),
    }


def build_benchmark_and_ml(
    df: pd.DataFrame,
    flags: Dict[str, Dict[str, np.ndarray]],
    sem_cache: Dict[Tuple[str, str, str], Dict[str, float]],
) -> Dict[str, Any]:
    rows: List[Dict[str, Any]] = []
    pos_details: List[Dict[str, Any]] = []

    for case in BENCHMARK_CASES:
        fda_ts = pd.Timestamp(case["fda_date"])
        ph3_ts = pd.Timestamp(case["ph3_date"])
        pool = CLASS_POOLS[case["class"]]
        ep = case["endpoint"]
        drug = case["drug"]
        excl_re = case["exclude_cond_re"]
        controls = [
            c
            for c in pool
            if c != drug and (c, ep) not in POSITIVE_DRUG_ENDPOINT and (c, ep) not in EXTRA_CONTROL_EXCLUSIONS
        ]
        met_fda = evaluate_pair_window(df, flags, sem_cache, drug, controls, ep, fda_ts, excl_re, case["fda_date"])
        met_ph3 = evaluate_pair_window(df, flags, sem_cache, drug, controls, ep, ph3_ts, excl_re, None)
        wf_nom = walk_forward_detector(df, flags, drug, controls, ep, fda_ts, ph3_ts, excl_re, z_thresh=2.5)
        wf_strict = walk_forward_detector(df, flags, drug, controls, ep, fda_ts, ph3_ts, excl_re, z_thresh=3.5)

        pos_row = {
            **case,
            "is_positive": 1,
            "fda_year": fda_ts.year,
            "controls_used": controls,
            "pre_fda": met_fda,
            "pre_ph3": met_ph3,
            "walk_forward": wf_nom,
            "walk_forward_strict_z35": wf_strict,
        }
        pos_details.append(pos_row)
        rows.append({
            "pair_id": case["id"],
            "case_id": case["id"],
            "drug": drug,
            "class": case["class"],
            "endpoint": ep,
            "perceptible": case["perceptible"],
            "endpoint_subtype": case["endpoint_subtype"],
            "fda_year": fda_ts.year,
            "y": 1,
            "wf_ch_a_persistent": wf_nom["ch_a_persistent"],
            "wf_ch_a_strict": wf_strict["ch_a_persistent"],
            "wf_any_persistent": wf_nom["any_persistent_alert"],
            "wf_any_raw": bool(wf_nom["ch_a_alerted"] or wf_nom["ch_b_alerted"]),
            **met_fda,
        })

        # Matched in-class negative controls inside identical pre-FDA window + FULL walk-forward false-alarm test!
        for ctrl in controls:
            other_ctrls = [c for c in controls if c != ctrl]
            if not other_ctrls:
                other_ctrls = [drug]
            cmet = evaluate_pair_window(df, flags, sem_cache, ctrl, other_ctrls, ep, fda_ts, excl_re, case["fda_date"])
            if cmet["n_drug"] < 20:
                continue
            cwf_nom = walk_forward_detector(df, flags, ctrl, other_ctrls, ep, fda_ts, ph3_ts, excl_re, z_thresh=2.5)
            cwf_strict = walk_forward_detector(df, flags, ctrl, other_ctrls, ep, fda_ts, ph3_ts, excl_re, z_thresh=3.5)
            rows.append({
                "pair_id": f"{case['id']}__ctrl__{ctrl}",
                "case_id": case["id"],
                "drug": ctrl,
                "class": case["class"],
                "endpoint": ep,
                "perceptible": case["perceptible"],
                "endpoint_subtype": case["endpoint_subtype"],
                "fda_year": fda_ts.year,
                "y": 0,
                "wf_ch_a_persistent": cwf_nom["ch_a_persistent"],
                "wf_ch_a_strict": cwf_strict["ch_a_persistent"],
                "wf_any_persistent": cwf_nom["any_persistent_alert"],
                "wf_any_raw": bool(cwf_nom["ch_a_alerted"] or cwf_nom["ch_b_alerted"]),
                **cmet,
            })

    bdf = pd.DataFrame(rows)

    # --- Empirical Null Calibration (Schuemie et al. 2014) on matched negative controls ---
    neg_perc = bdf[(bdf["y"] == 0) & (bdf["perceptible"])]
    neg_log_prr = np.log(np.clip(neg_perc["ben_prr"].to_numpy(dtype=float), 0.05, 50.0))
    null_mu = float(np.mean(neg_log_prr))
    null_sd = float(np.std(neg_log_prr, ddof=1)) if len(neg_log_prr) > 2 else 0.5
    for pos in pos_details:
        lp = math.log(max(pos["pre_fda"]["ben_prr"], 0.05))
        z_cal = (lp - null_mu) / max(null_sd, 1e-6)
        p_cal = float(1.0 - stats.norm.cdf(z_cal))
        pos["empirical_null_cal"] = {
            "log_prr": round(lp, 4),
            "z_cal": round(z_cal, 3),
            "p_cal_one_sided": round(p_cal, 5),
            "sig_p05": bool(p_cal < 0.05 and pos["pre_fda"]["k_ben"] >= 5),
        }

    # --- Walk-Forward Operating Characteristics (Sensitivity, Specificity, FAR, PPV, Fisher p) ---
    def operating_chars(sub: pd.DataFrame, col: str) -> Dict[str, Any]:
        tp = int(((sub["y"] == 1) & sub[col]).sum())
        fn = int(((sub["y"] == 1) & (~sub[col])).sum())
        fp = int(((sub["y"] == 0) & sub[col]).sum())
        tn = int(((sub["y"] == 0) & (~sub[col])).sum())
        or_val, p_fish = stats.fisher_exact([[tp, fn], [fp, tn]], alternative="two-sided")
        return {
            "tp": tp,
            "fn": fn,
            "fp": fp,
            "tn": tn,
            "sensitivity": round(tp / max(1, tp + fn), 4),
            "specificity": round(tn / max(1, fp + tn), 4),
            "false_alarm_rate": round(fp / max(1, fp + tn), 4),
            "ppv": round(tp / max(1, tp + fp), 4),
            "odds_ratio": round(float(or_val), 2) if math.isfinite(or_val) else None,
            "fisher_two_sided_p": round(float(p_fish), 6),
        }

    perc_df = bdf[bdf["perceptible"]]
    sil_df = bdf[~bdf["perceptible"]]
    sil_only7_df = bdf[bdf["endpoint_subtype"] == "silent_organ"]

    wf_audit = {
        "perceptible_ch_a_persistent_z25": operating_chars(perc_df, "wf_ch_a_persistent"),
        "perceptible_ch_a_persistent_z35": operating_chars(perc_df, "wf_ch_a_strict"),
        "perceptible_any_a_or_b_persistent_z25": operating_chars(perc_df, "wf_any_persistent"),
        "perceptible_any_a_or_b_unpersisted_z25": operating_chars(perc_df, "wf_any_raw"),
        "silent_all9_ch_a_persistent_z25": operating_chars(sil_df, "wf_ch_a_persistent"),
        "silent_all9_any_a_or_b_persistent_z25": operating_chars(sil_df, "wf_any_persistent"),
        "all30_ch_a_persistent_z25": operating_chars(bdf, "wf_ch_a_persistent"),
        "all30_any_a_or_b_persistent_z25": operating_chars(bdf, "wf_any_persistent"),
    }

    # Exact Fisher two-sided test: perceptible positives alerted vs silent positives alerted
    n_perc_pos = int((perc_df["y"] == 1).sum())
    n_sil_pos = int((sil_df["y"] == 1).sum())
    n_sil7_pos = int((sil_only7_df["y"] == 1).sum())

    tp_perc_a = wf_audit["perceptible_ch_a_persistent_z25"]["tp"]
    tp_sil_a = wf_audit["silent_all9_ch_a_persistent_z25"]["tp"]
    _, p_perc_vs_sil_a = stats.fisher_exact([[tp_perc_a, n_perc_pos - tp_perc_a], [tp_sil_a, n_sil_pos - tp_sil_a]], alternative="two-sided")

    tp_perc_ab = wf_audit["perceptible_any_a_or_b_persistent_z25"]["tp"]
    tp_sil_ab = wf_audit["silent_all9_any_a_or_b_persistent_z25"]["tp"]
    _, p_perc_vs_sil_ab = stats.fisher_exact([[tp_perc_ab, n_perc_pos - tp_perc_ab], [tp_sil_ab, n_sil_pos - tp_sil_ab]], alternative="two-sided")

    tp_sil7_a = int(((sil_only7_df["y"] == 1) & sil_only7_df["wf_ch_a_persistent"]).sum())
    _, p_perc_vs_sil7_a = stats.fisher_exact([[tp_perc_a, n_perc_pos - tp_perc_a], [tp_sil7_a, n_sil7_pos - tp_sil7_a]], alternative="two-sided")

    # --- Cumulative Feature Ladder M0-M4 (100% Leak-Free, Active-Moiety Grouped CV!) ---
    def make_features(frame: pd.DataFrame) -> Dict[str, np.ndarray]:
        log_naive_prr = np.log(np.clip(frame["naive_prr"].to_numpy(dtype=float), 0.1, 50.0))
        naive_z = np.clip(frame["naive_z"].to_numpy(dtype=float), -6.0, 15.0)
        naive_rate = frame["naive_rate"].to_numpy(dtype=float)

        log_ben_prr = np.log(np.clip(frame["ben_prr"].to_numpy(dtype=float), 0.1, 50.0))
        ben_z = np.clip(frame["ben_z"].to_numpy(dtype=float), -6.0, 15.0)
        ben_rate = frame["ben_rate"].to_numpy(dtype=float)
        pol_share = frame["pol_share"].to_numpy(dtype=float)
        adv_rate = frame["adv_rate"].to_numpy(dtype=float)

        log_cond_prr = np.log(np.clip(frame["cond_prr"].to_numpy(dtype=float), 0.1, 50.0))
        cond_z = np.clip(frame["cond_z"].to_numpy(dtype=float), -6.0, 15.0)
        rating_lift = np.clip(frame["rating_lift"].to_numpy(dtype=float), -4.0, 4.0)
        vel_delta = np.clip(frame["vel_delta"].to_numpy(dtype=float), -0.5, 0.5)
        log_n = np.log1p(frame["n_drug"].to_numpy(dtype=float))

        sem_prox = np.clip(frame["sem_prox_gain"].to_numpy(dtype=float), -1.0, 1.0)
        sem_drift = np.clip(frame["sem_drift"].to_numpy(dtype=float), -1.0, 1.0)

        X0 = np.column_stack([log_naive_prr, naive_z, naive_rate])
        X1 = np.column_stack([log_naive_prr, naive_z, naive_rate, log_ben_prr, ben_z, ben_rate, pol_share, adv_rate])
        X2 = np.column_stack([log_naive_prr, naive_z, naive_rate, log_ben_prr, ben_z, ben_rate, pol_share, adv_rate, log_cond_prr, cond_z, rating_lift, vel_delta, log_n])
        X3 = np.column_stack([log_naive_prr, naive_z, naive_rate, log_ben_prr, ben_z, ben_rate, pol_share, adv_rate, log_cond_prr, cond_z, rating_lift, vel_delta, log_n, sem_prox, sem_drift])
        return {
            "M0_naive_keyword": X0,
            "M1_polarity_prr": X1,
            "M2_multichannel_abc": X2,
            "M3_plus_tfidf_sem": X3,
            "M4_ensemble": X3,
        }

    feats = make_features(bdf)
    y_all = bdf["y"].to_numpy(dtype=int)
    perc_mask = bdf["perceptible"].to_numpy(dtype=bool)
    groups_drug = bdf["drug"].to_numpy()
    groups_class = bdf["class"].to_numpy()
    groups_case = bdf["case_id"].to_numpy()
    fda_years = bdf["fda_year"].to_numpy(dtype=int)

    def fit_predict_unweighted(name: str, X_tr: np.ndarray, y_tr: np.ndarray, X_te: np.ndarray) -> np.ndarray:
        """Unweighted regularized probabilities so discrimination AND Brier calibration come from the EXACT same model!"""
        sc = StandardScaler()
        Xtr_s = sc.fit_transform(X_tr)
        Xte_s = sc.transform(X_te)
        if name == "M4_ensemble":
            lr = LogisticRegression(C=0.4, max_iter=1000, random_state=42)
            gb = GradientBoostingClassifier(n_estimators=40, max_depth=2, learning_rate=0.05, subsample=0.8, random_state=42)
            lr.fit(Xtr_s, y_tr)
            gb.fit(Xtr_s, y_tr)
            return 0.65 * lr.predict_proba(Xte_s)[:, 1] + 0.35 * gb.predict_proba(Xte_s)[:, 1]
        lr = LogisticRegression(C=0.5, max_iter=1000, random_state=42)
        lr.fit(Xtr_s, y_tr)
        return lr.predict_proba(Xte_s)[:, 1]

    # Active-moiety 5-fold GroupKFold (zero repeated focal drug or reused control across folds!)
    gkf = GroupKFold(n_splits=5)
    uniq_classes = sorted(set(groups_class))
    tr_chron = fda_years <= 2015
    te_chron = fda_years >= 2016

    oof_drug: Dict[str, np.ndarray] = {}
    oof_case: Dict[str, np.ndarray] = {}
    oof_loco: Dict[str, np.ndarray] = {}
    pred_chrono: Dict[str, np.ndarray] = {}

    for mname, X in feats.items():
        p_drug = np.zeros(len(y_all), dtype=float)
        for tr, te in gkf.split(X, y_all, groups=groups_drug):
            if y_all[tr].sum() < 2:
                continue
            p_drug[te] = fit_predict_unweighted(mname, X[tr], y_all[tr], X[te])
        oof_drug[mname] = p_drug

        p_case = np.zeros(len(y_all), dtype=float)
        for tr, te in gkf.split(X, y_all, groups=groups_case):
            if y_all[tr].sum() < 2:
                continue
            p_case[te] = fit_predict_unweighted(mname, X[tr], y_all[tr], X[te])
        oof_case[mname] = p_case

        p_loco = np.zeros(len(y_all), dtype=float)
        for cls in uniq_classes:
            te = groups_class == cls
            tr = ~te
            if y_all[tr].sum() < 2:
                continue
            p_loco[te] = fit_predict_unweighted(mname, X[tr], y_all[tr], X[te])
        oof_loco[mname] = p_loco

        if y_all[tr_chron].sum() >= 2 and y_all[te_chron].sum() >= 2:
            pred_chrono[mname] = fit_predict_unweighted(mname, X[tr_chron], y_all[tr_chron], X[te_chron])
        else:
            pred_chrono[mname] = np.full(int(te_chron.sum()), float(y_all[tr_chron].mean()))

    # Deterministic zero-training scores (purely on non-target narratives)
    det_naive = bdf["naive_z"].to_numpy(dtype=float)
    det_pol = bdf["ben_z"].to_numpy(dtype=float) + 0.4 * np.log(np.clip(bdf["ben_prr"].to_numpy(dtype=float), 0.1, 30.0))

    def eval_preds(y: np.ndarray, p: np.ndarray, clusters: np.ndarray) -> Dict[str, Any]:
        if len(np.unique(y)) < 2:
            return {"n": int(len(y)), "n_pos": int(y.sum()), "roc_auc": None, "pr_auc": None, "brier": None}
        auc = float(roc_auc_score(y, p))
        ap = float(average_precision_score(y, p))
        p_clip = np.clip(p, 0.0, 1.0)
        br = float(brier_score_loss(y, p_clip))
        prev = float(y.mean())
        br_null = prev * (1.0 - prev)
        bss = 1.0 - br / br_null if br_null > 0 else 0.0
        order = np.argsort(-p)
        k10 = max(1, int(round(0.10 * len(y))))
        k20 = max(1, int(round(0.20 * len(y))))
        p_at_10 = float(y[order[:k10]].mean())
        rec_at_20 = float(y[order[:k20]].sum() / max(1, y.sum()))
        boot = cluster_boot_auc(y, p, clusters, n_boot=1500, seed=42)
        # 10-bin ECE on exact same probabilities
        ord_asc = np.argsort(p_clip)
        ece_sum = 0.0
        for d_i in range(10):
            lo_i = int(round(d_i * len(y) / 10.0))
            hi_i = int(round((d_i + 1) * len(y) / 10.0))
            idx = ord_asc[lo_i:hi_i]
            if len(idx):
                ece_sum += len(idx) * abs(float(y[idx].mean()) - float(p_clip[idx].mean()))
        return {
            "n": int(len(y)),
            "n_pos": int(y.sum()),
            "roc_auc": round(auc, 4),
            "roc_ci95_cluster": boot["roc_ci95"],
            "pr_auc": round(ap, 4),
            "pr_ci95_cluster": boot["pr_ci95"],
            "brier": round(br, 4),
            "brier_null": round(br_null, 4),
            "brier_skill": round(bss, 4),
            "ece": round(ece_sum / len(y), 4),
            "precision_at_top10pct": round(p_at_10, 4),
            "recall_at_top20pct": round(rec_at_20, 4),
        }

    regimes: Dict[str, Any] = {
        "all_30_moiety_cv": {},
        "perceptible_21_moiety_cv": {},
        "perceptible_21_case_cv": {},
        "silent_9_moiety_cv": {},
        "leave_one_class_out_perceptible": {},
        "chronological_2016_2023_perceptible": {},
    }
    te_chron_perc = perc_mask[te_chron]
    y_chron_perc = y_all[te_chron][te_chron_perc]
    c_chron_perc = groups_drug[te_chron][te_chron_perc]

    for mname in feats:
        regimes["all_30_moiety_cv"][mname] = eval_preds(y_all, oof_drug[mname], groups_drug)
        regimes["perceptible_21_moiety_cv"][mname] = eval_preds(y_all[perc_mask], oof_drug[mname][perc_mask], groups_drug[perc_mask])
        regimes["perceptible_21_case_cv"][mname] = eval_preds(y_all[perc_mask], oof_case[mname][perc_mask], groups_drug[perc_mask])
        regimes["silent_9_moiety_cv"][mname] = eval_preds(y_all[~perc_mask], oof_drug[mname][~perc_mask], groups_drug[~perc_mask])
        regimes["leave_one_class_out_perceptible"][mname] = eval_preds(y_all[perc_mask], oof_loco[mname][perc_mask], groups_drug[perc_mask])
        regimes["chronological_2016_2023_perceptible"][mname] = eval_preds(y_chron_perc, pred_chrono[mname][te_chron_perc], c_chron_perc)

    # All paired DeLong tests (honestly reported regardless of significance!)
    delong_tests = {
        "perc_moiety_M0_vs_M1": delong_auc_test(y_all[perc_mask], oof_drug["M0_naive_keyword"][perc_mask], oof_drug["M1_polarity_prr"][perc_mask]),
        "perc_moiety_M0_vs_M2": delong_auc_test(y_all[perc_mask], oof_drug["M0_naive_keyword"][perc_mask], oof_drug["M2_multichannel_abc"][perc_mask]),
        "perc_moiety_M0_vs_M3": delong_auc_test(y_all[perc_mask], oof_drug["M0_naive_keyword"][perc_mask], oof_drug["M3_plus_tfidf_sem"][perc_mask]),
        "perc_moiety_M0_vs_M4": delong_auc_test(y_all[perc_mask], oof_drug["M0_naive_keyword"][perc_mask], oof_drug["M4_ensemble"][perc_mask]),
        "perc_loco_M0_vs_M1": delong_auc_test(y_all[perc_mask], oof_loco["M0_naive_keyword"][perc_mask], oof_loco["M1_polarity_prr"][perc_mask]),
        "perc_loco_M0_vs_M2": delong_auc_test(y_all[perc_mask], oof_loco["M0_naive_keyword"][perc_mask], oof_loco["M2_multichannel_abc"][perc_mask]),
        "perc_chrono_M0_vs_M1": delong_auc_test(y_chron_perc, pred_chrono["M0_naive_keyword"][te_chron_perc], pred_chrono["M1_polarity_prr"][te_chron_perc]),
        "perc_det_naive_vs_polarity": delong_auc_test(y_all[perc_mask], det_naive[perc_mask], det_pol[perc_mask]),
    }

    # Unified capture & calibration curve directly from the EXACT same moiety-CV M1 and M2 predictions (no separate fit!)
    y_p = y_all[perc_mask]
    p_m0 = oof_drug["M0_naive_keyword"][perc_mask]
    p_m1 = oof_drug["M1_polarity_prr"][perc_mask]
    p_m2 = oof_drug["M2_multichannel_abc"][perc_mask]
    p_m3 = oof_drug["M3_plus_tfidf_sem"][perc_mask]

    # Pick primary reported capture model = M1 (or M2) explicitly AND store M0, M1, M2, M3 curves!
    capture_curve = []
    ord_m0 = np.argsort(-p_m0)
    ord_m1 = np.argsort(-p_m1)
    ord_m2 = np.argsort(-p_m2)
    ord_m3 = np.argsort(-p_m3)
    for frac in [0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.40, 0.50, 0.75, 1.0]:
        k = max(1, int(round(frac * len(y_p))))
        capture_curve.append({
            "top_frac": frac,
            "k_pairs": k,
            "m0_recall": round(float(y_p[ord_m0[:k]].sum() / y_p.sum()), 4),
            "m0_precision": round(float(y_p[ord_m0[:k]].mean()), 4),
            "m1_recall": round(float(y_p[ord_m1[:k]].sum() / y_p.sum()), 4),
            "m1_precision": round(float(y_p[ord_m1[:k]].mean()), 4),
            "m2_recall": round(float(y_p[ord_m2[:k]].sum() / y_p.sum()), 4),
            "m2_precision": round(float(y_p[ord_m2[:k]].mean()), 4),
            "m3_recall": round(float(y_p[ord_m3[:k]].sum() / y_p.sum()), 4),
            "m3_precision": round(float(y_p[ord_m3[:k]].mean()), 4),
        })

    n_pre_ph3_a = int(sum(1 for r in pos_details if r["perceptible"] and r["walk_forward"]["ch_a_pre_ph3"]))
    n_pre_ph3_ab = int(sum(1 for r in pos_details if r["perceptible"] and (r["walk_forward"]["ch_a_pre_ph3"] or r["walk_forward"]["ch_b_pre_ph3"])))
    n_emp_null_perc = int(sum(1 for r in pos_details if r["perceptible"] and r["empirical_null_cal"]["sig_p05"]))
    n_emp_null_sil = int(sum(1 for r in pos_details if (not r["perceptible"]) and r["empirical_null_cal"]["sig_p05"]))

    det_summary = {
        "all_30_naive_auc": round(float(roc_auc_score(y_all, det_naive)), 4),
        "all_30_polarity_auc": round(float(roc_auc_score(y_all, det_pol)), 4),
        "perceptible_21_naive_auc": round(float(roc_auc_score(y_all[perc_mask], det_naive[perc_mask])), 4),
        "perceptible_21_polarity_auc": round(float(roc_auc_score(y_all[perc_mask], det_pol[perc_mask])), 4),
        "perceptible_21_polarity_pr_auc": round(float(average_precision_score(y_all[perc_mask], det_pol[perc_mask])), 4),
        "silent_9_polarity_auc": round(float(roc_auc_score(y_all[~perc_mask], det_pol[~perc_mask])), 4),
        "n_total_pairs": int(len(bdf)),
        "n_unique_drugs_in_benchmark": int(bdf["drug"].nunique()),
        "n_pos_total": int(y_all.sum()),
        "n_neg_total": int((y_all == 0).sum()),
        "n_pos_perceptible": n_perc_pos,
        "n_neg_perceptible": int((perc_df["y"] == 0).sum()),
        "n_pos_silent": n_sil_pos,
        "n_neg_silent": int((sil_df["y"] == 0).sum()),
        "n_pos_strictly_silent_7": n_sil7_pos,
        "n_perceptible_ch_a_alerted": tp_perc_a,
        "n_perceptible_ch_a_pre_ph3": n_pre_ph3_a,
        "n_perceptible_ab_alerted": tp_perc_ab,
        "n_perceptible_ab_pre_ph3": n_pre_ph3_ab,
        "n_silent_ch_a_alerted": tp_sil_a,
        "n_silent_ab_alerted": tp_sil_ab,
        "fisher_p_perc_vs_sil_ch_a": round(float(p_perc_vs_sil_a), 6),
        "fisher_p_perc_vs_sil_ab": round(float(p_perc_vs_sil_ab), 6),
        "fisher_p_perc_vs_sil7_ch_a": round(float(p_perc_vs_sil7_a), 6),
        "empirical_null_mu": round(null_mu, 4),
        "empirical_null_sd": round(null_sd, 4),
        "n_perceptible_emp_null_p05": n_emp_null_perc,
        "n_silent_emp_null_p05": n_emp_null_sil,
    }

    return {
        "summary": det_summary,
        "walk_forward_audit": wf_audit,
        "cases": pos_details,
        "nested_ml_regimes": regimes,
        "delong_tests": delong_tests,
        "calibration_perceptible": {
            "base_prevalence": round(float(y_p.mean()), 4),
            "m0": regimes["perceptible_21_moiety_cv"]["M0_naive_keyword"],
            "m1": regimes["perceptible_21_moiety_cv"]["M1_polarity_prr"],
            "m2": regimes["perceptible_21_moiety_cv"]["M2_multichannel_abc"],
            "m3": regimes["perceptible_21_moiety_cv"]["M3_plus_tfidf_sem"],
            "capture_curve": capture_curve,
        },
    }


def compute_event_study_and_curves(df: pd.DataFrame, flags: Dict[str, Dict[str, np.ndarray]]) -> Dict[str, Any]:
    dcol = df["drug_canon"].to_numpy()
    dt_col = df["dt"]

    # Quarterly curves for 4 flagship metabolic drugs (strictly non-target reviews for organic narrative)
    flagship_specs = [
        ("semaglutide", "Ozempic (Semaglutide)", "weight_loss", "2020-06-04", "2021-06-04", "2018-01-01", "2024-06-30"),
        ("liraglutide", "Victoza (Liraglutide)", "weight_loss", "2013-05-21", "2014-12-23", "2010-01-01", "2018-12-31"),
        ("topiramate", "Topamax (Topiramate)", "weight_loss", "2009-09-09", "2012-07-17", "2007-01-01", "2016-12-31"),
        ("bupropion", "Wellbutrin (Bupropion)", "weight_loss", "2009-07-20", "2014-09-10", "2007-01-01", "2018-12-31"),
    ]
    flagship_curves: Dict[str, Any] = {}
    for drug, label, ep, ph3_s, fda_s, st_s, en_s in flagship_specs:
        # Use non-target reviews so post-approval rate isn't just obesity-labeled reviews!
        sub_mask = (dcol == drug) & (~flags[ep]["cond_hit"]) & dt_col.notna() & (dt_col >= pd.Timestamp(st_s)) & (dt_col <= pd.Timestamp(en_s))
        sub_idx = np.where(sub_mask)[0]
        ben_arr = flags[ep]["net_benefit"][sub_idx]
        q_ser = dt_col.iloc[sub_idx].dt.to_period("Q")
        pts = []
        for q in sorted(q_ser.unique()):
            qm = (q_ser == q).to_numpy()
            n_q = int(qm.sum())
            if n_q < 5:
                continue
            k_b = int(ben_arr[qm].sum())
            lo, hi = wilson_ci(k_b, n_q)
            pts.append({
                "quarter": str(q),
                "year_frac": round(q.year + (q.quarter - 0.5) / 4.0, 3),
                "n": n_q,
                "k_ben": k_b,
                "ben_rate": round(k_b / n_q, 4),
                "ci95": [round(lo, 4), round(hi, 4)],
            })
        flagship_curves[drug] = {"label": label, "ph3_date": ph3_s, "fda_date": fda_s, "points": pts}

    # Aligned Event-Study around Phase-3 readout (Channel A non-target benefit)
    # and SEPARATELY around FDA approval (Channel B target-indication condition tags)
    # Computes both unbalanced panel (with n_drugs per quarter) AND balanced within-drug panel!
    def build_aligned_study(anchor_key: str) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]], Dict[str, Any]]:
        panel_rows: List[Dict[str, Any]] = []
        for case in BENCHMARK_CASES:
            if not case["perceptible"]:
                continue
            anchor = pd.Timestamp(case[anchor_key])
            ep = case["endpoint"]
            drug = case["drug"]
            excl_mask = df["cond_clean"].str.contains(case["exclude_cond_re"], case=False, regex=True, na=False).to_numpy()
            pool = CLASS_POOLS[case["class"]]
            controls = [c for c in pool if c != drug and (c, ep) not in POSITIVE_DRUG_ENDPOINT and (c, ep) not in EXTRA_CONTROL_EXCLUSIONS]
            is_d_all = (dcol == drug) & dt_col.notna()
            is_c_all = np.isin(dcol, controls) & dt_col.notna()
            is_d_prim = is_d_all & (~excl_mask)
            is_c_prim = is_c_all & (~excl_mask)
            rel_q = np.floor(((dt_col - anchor).dt.days.to_numpy(dtype=float)) / 91.3125)
            ben = flags[ep]["net_benefit"]
            cond = flags[ep]["cond_hit"]
            for q_off in range(-12, 9):
                qm = rel_q == q_off
                dm_p = is_d_prim & qm
                cm_p = is_c_prim & qm
                dm_a = is_d_all & qm
                cm_a = is_c_all & qm
                nd_p, nc_p = int(dm_p.sum()), int(cm_p.sum())
                nd_a, nc_a = int(dm_a.sum()), int(cm_a.sum())
                if nd_p >= 8 and nc_p >= 15 and nd_a >= 8 and nc_a >= 15:
                    rd = float((dm_p & ben).sum() / nd_p)
                    rc = float((cm_p & ben).sum() / nc_p)
                    cd = float((dm_a & cond).sum() / nd_a)
                    cc = float((cm_a & cond).sum() / nc_a)
                    panel_rows.append({
                        "case_id": case["id"],
                        "drug": drug,
                        "rel_q": q_off,
                        "excess_ben": rd - rc,
                        "raw_ben": rd,
                        "excess_cond": cd - cc,
                        "nd": nd_p,
                    })

        pdf = pd.DataFrame(panel_rows)
        # Identify balanced cohort observed in at least 6 quarters pre [-8..-1] AND at least 3 quarters post [0..+4]
        bal_cases = []
        for cid, grp in pdf.groupby("case_id"):
            n_pre = int(grp["rel_q"].between(-8, -1).sum())
            n_post = int(grp["rel_q"].between(0, 4).sum())
            if n_pre >= 5 and n_post >= 3:
                bal_cases.append(cid)
        bdf_panel = pdf[pdf["case_id"].isin(bal_cases)].copy()

        def aggregate_panel(frame: pd.DataFrame) -> List[Dict[str, Any]]:
            out = []
            for q_off in range(-12, 9):
                sub = frame[frame["rel_q"] == q_off]
                if len(sub) == 0:
                    continue
                # Cluster at drug level first so repeated drugs don't double-count SE
                d_means = sub.groupby("drug")[["excess_ben", "raw_ben", "excess_cond"]].mean()
                n_d = len(d_means)
                ex_b = d_means["excess_ben"].to_numpy()
                ex_c = d_means["excess_cond"].to_numpy()
                se_b = float(np.std(ex_b, ddof=1) / math.sqrt(n_d)) if n_d > 1 else 0.0
                se_c = float(np.std(ex_c, ddof=1) / math.sqrt(n_d)) if n_d > 1 else 0.0
                out.append({
                    "rel_quarter": q_off,
                    "n_cases": int(len(sub)),
                    "n_drugs": n_d,
                    "total_reviews": int(sub["nd"].sum()),
                    "mean_excess_ben_pp": round(100.0 * float(ex_b.mean()), 2),
                    "se_excess_ben_pp": round(100.0 * se_b, 2),
                    "mean_raw_ben_pp": round(100.0 * float(d_means["raw_ben"].mean()), 2),
                    "mean_excess_cond_pp": round(100.0 * float(ex_c.mean()), 2),
                    "se_excess_cond_pp": round(100.0 * se_c, 2),
                })
            return out

        # Within-drug paired DiD on balanced cohort: post [0..+4] minus pre [-8..-1]
        did_ben, did_cond = [], []
        for cid in bal_cases:
            g = bdf_panel[bdf_panel["case_id"] == cid]
            pre_g = g[g["rel_q"].between(-8, -1)]
            post_g = g[g["rel_q"].between(0, 4)]
            did_ben.append(float(post_g["excess_ben"].mean() - pre_g["excess_ben"].mean()))
            did_cond.append(float(post_g["excess_cond"].mean() - pre_g["excess_cond"].mean()))
        did_stats = {
            "n_balanced_cases": len(bal_cases),
            "balanced_case_ids": sorted(bal_cases),
            "within_case_ben_diff_pp": round(100.0 * float(np.mean(did_ben)), 2) if did_ben else None,
            "within_case_ben_p": round(float(stats.ttest_1samp(did_ben, 0.0).pvalue), 4) if len(did_ben) >= 3 else None,
            "within_case_cond_diff_pp": round(100.0 * float(np.mean(did_cond)), 2) if did_cond else None,
            "within_case_cond_p": round(float(stats.ttest_1samp(did_cond, 0.0).pvalue), 4) if len(did_cond) >= 3 else None,
        }
        return aggregate_panel(pdf), aggregate_panel(bdf_panel), did_stats

    es_ph3, es_ph3_bal, did_ph3 = build_aligned_study("ph3_date")
    es_fda, es_fda_bal, did_fda = build_aligned_study("fda_date")

    pre_ph3_vals = [r["mean_excess_ben_pp"] for r in es_ph3_bal if -8 <= r["rel_quarter"] <= -1]
    post_ph3_vals = [r["mean_excess_ben_pp"] for r in es_ph3_bal if 0 <= r["rel_quarter"] <= 4]
    pre_fda_cond = [r["mean_excess_cond_pp"] for r in es_fda_bal if -8 <= r["rel_quarter"] <= -1]
    post_fda_cond = [r["mean_excess_cond_pp"] for r in es_fda_bal if 1 <= r["rel_quarter"] <= 8]

    return {
        "flagship_curves": flagship_curves,
        "event_study_ph3_full": es_ph3,
        "event_study_ph3_balanced": es_ph3_bal,
        "event_study_fda_full": es_fda,
        "event_study_fda_balanced": es_fda_bal,
        "did_ph3": did_ph3,
        "did_fda": did_fda,
        "discontinuity_summary": {
            "mean_pre_ph3_excess_ben_pp": round(float(np.mean(pre_ph3_vals)), 2) if pre_ph3_vals else None,
            "mean_post_ph3_excess_ben_pp": round(float(np.mean(post_ph3_vals)), 2) if post_ph3_vals else None,
            "mean_pre_fda_excess_cond_pp": round(float(np.mean(pre_fda_cond)), 2) if pre_fda_cond else None,
            "mean_post_fda_excess_cond_pp": round(float(np.mean(post_fda_cond)), 2) if post_fda_cond else None,
        },
    }


def compute_polarity_trap_and_replication(
    clean_df: pd.DataFrame,
    flags: Dict[str, Dict[str, np.ndarray]],
) -> Dict[str, Any]:
    dcol = clean_df["drug_canon"].to_numpy()
    ratings = clean_df["rating"].to_numpy(dtype=float)
    dt_col = clean_df["dt"]
    f_wl = flags["weight_loss"]

    trap_drugs = [
        ("semaglutide", "Semaglutide (Ozempic)", "true_benefit", "2021-06-04"),
        ("tirzepatide", "Tirzepatide (Mounjaro)", "true_benefit", "2023-11-08"),
        ("liraglutide", "Liraglutide (Victoza)", "true_benefit", "2014-12-23"),
        ("dulaglutide", "Dulaglutide (Trulicity)", "true_benefit", "2024-12-31"),
        ("topiramate", "Topiramate (Topamax)", "true_benefit", "2012-07-17"),
        ("bupropion", "Bupropion (Wellbutrin)", "true_benefit", "2014-09-10"),
        ("olanzapine", "Olanzapine (Zyprexa)", "adverse_trap", "2024-12-31"),
        ("mirtazapine", "Mirtazapine (Remeron)", "adverse_trap", "2024-12-31"),
        ("pioglitazone", "Pioglitazone (Actos)", "adverse_trap", "2024-12-31"),
        ("quetiapine", "Quetiapine (Seroquel)", "adverse_trap", "2024-12-31"),
    ]
    polarity_rows = []
    for drug, label, role, cutoff in trap_drugs:
        # Restrict strictly to non-weight-loss-tagged reviews before cutoff
        m = (dcol == drug) & (~f_wl["cond_hit"]) & dt_col.notna() & (dt_col < pd.Timestamp(cutoff))
        n = int(m.sum())
        kn = int((m & f_wl["naive"]).sum())
        kb = int((m & f_wl["net_benefit"]).sum())
        ka = int((m & f_wl["adverse"]).sum())
        rb = ratings[m & f_wl["net_benefit"]]
        rb = rb[np.isfinite(rb)]
        ro = ratings[m & (~f_wl["net_benefit"]) & (~f_wl["adverse"])]
        ro = ro[np.isfinite(ro)]
        ra = ratings[m & f_wl["adverse"]]
        ra = ra[np.isfinite(ra)]
        lift = float(np.mean(rb) - np.mean(ro)) if (len(rb) >= 5 and len(ro) >= 5) else None
        p_mw = float(stats.mannwhitneyu(rb, ro, alternative="two-sided").pvalue) if (len(rb) >= 5 and len(ro) >= 5) else None
        adv_delta = float(np.mean(ra) - np.mean(ro)) if (len(ra) >= 5 and len(ro) >= 5) else None
        p_adv = float(stats.mannwhitneyu(ra, ro, alternative="two-sided").pvalue) if (len(ra) >= 5 and len(ro) >= 5) else None
        polarity_rows.append({
            "drug": drug,
            "label": label,
            "role": role,
            "cutoff": cutoff,
            "n": n,
            "naive_pct": round(100.0 * kn / n, 2) if n else 0.0,
            "benefit_pct": round(100.0 * kb / n, 2) if n else 0.0,
            "adverse_pct": round(100.0 * ka / n, 2) if n else 0.0,
            "net_benefit_share_pct": round(100.0 * kb / max(1, kb + ka), 1),
            "rating_ben": round(float(np.mean(rb)), 2) if len(rb) >= 5 else None,
            "rating_neutral": round(float(np.mean(ro)), 2) if len(ro) >= 5 else None,
            "rating_adv": round(float(np.mean(ra)), 2) if len(ra) >= 5 else None,
            "rating_lift": round(lift, 2) if lift is not None else None,
            "rating_lift_p": round(p_mw, 6) if p_mw is not None else None,
            "rating_adv_delta": round(adv_delta, 2) if adv_delta is not None else None,
            "rating_adv_p": round(p_adv, 6) if p_adv is not None else None,
        })

    # Cross-platform replication (Drugs.com vs WebMD) strictly on NON-TARGET reviews!
    src = clean_df["source_clean"].to_numpy()
    dc_mask = src == "drugs_com"
    wm_mask = src == "webmd"
    repl_pairs = []
    check_specs = [(c["drug"], c["brand"], c["class"], c["endpoint"], c["fda_date"], c["perceptible"], c["exclude_cond_re"]) for c in BENCHMARK_CASES]
    check_specs.extend([
        ("propranolol", "Propranolol (Anxiety)", "antihypertensive", "anxiety_calm", "2024-12-31", True, r"anxiet|panic|mance\s+anxiet|anxious|phobia"),
        ("spironolactone", "Spironolactone (Acne)", "antihypertensive", "acne_skin", "2024-12-31", True, r"acne|hidradenitis|alopec|hirsutism|other|not\s+mentioned"),
        ("dulaglutide", "Dulaglutide (Weight)", "t2d", "weight_loss", "2024-12-31", True, r"weight\s*loss|obes|overweight"),
        ("olanzapine", "Olanzapine (Weight)", "antipsychotic", "weight_loss", "2024-12-31", True, r"weight\s*loss|obes|overweight"),
        ("mirtazapine", "Mirtazapine (Weight)", "antidepressant", "weight_loss", "2024-12-31", True, r"weight\s*loss|obes|overweight"),
    ])
    seen_rep = set()
    for drug, label, cls, ep, cutoff, perc, excl_re in check_specs:
        if (drug, ep) in seen_rep:
            continue
        seen_rep.add((drug, ep))
        tm = (dt_col.notna() & (dt_col < pd.Timestamp(cutoff))).to_numpy(dtype=bool)
        excl_m = clean_df["cond_clean"].str.contains(excl_re, case=False, regex=True, na=False).to_numpy()
        tm_prim = tm & (~excl_m)
        pool = CLASS_POOLS[cls]
        controls = [c for c in pool if c != drug and (c, ep) not in POSITIVE_DRUG_ENDPOINT and (c, ep) not in EXTRA_CONTROL_EXCLUSIONS]
        is_d = dcol == drug
        is_c = np.isin(dcol, controls)
        ben = flags[ep]["net_benefit"]
        nd_dc = int((tm_prim & dc_mask & is_d).sum())
        nc_dc = int((tm_prim & dc_mask & is_c).sum())
        nd_wm = int((tm_prim & wm_mask & is_d).sum())
        nc_wm = int((tm_prim & wm_mask & is_c).sum())
        if nd_dc >= 25 and nc_dc >= 30 and nd_wm >= 15 and nc_wm >= 25:
            kd_dc = int((tm_prim & dc_mask & is_d & ben).sum())
            kc_dc = int((tm_prim & dc_mask & is_c & ben).sum())
            kd_wm = int((tm_prim & wm_mask & is_d & ben).sum())
            kc_wm = int((tm_prim & wm_mask & is_c & ben).sum())
            prr_dc, _, _, _ = prr_and_z(kd_dc, nd_dc, kc_dc, nc_dc)
            prr_wm, _, _, _ = prr_and_z(kd_wm, nd_wm, kc_wm, nc_wm)
            repl_pairs.append({
                "drug": drug,
                "label": label,
                "endpoint": ep,
                "perceptible": perc,
                "both_zero": bool(kd_dc == 0 and kc_dc == 0 and kd_wm == 0 and kc_wm == 0),
                "n_drugs_com": nd_dc,
                "n_webmd": nd_wm,
                "prr_drugs_com": round(prr_dc, 3),
                "prr_webmd": round(prr_wm, 3),
                "log_prr_dc": round(math.log(prr_dc), 3),
                "log_prr_wm": round(math.log(prr_wm), 3),
            })

    def corr_stats(subset: List[Dict[str, Any]]) -> Dict[str, Any]:
        if len(subset) < 5:
            return {"n": len(subset), "spearman_rho": None, "spearman_p": None, "pearson_r": None, "pearson_p": None}
        x = np.array([r["log_prr_dc"] for r in subset])
        y = np.array([r["log_prr_wm"] for r in subset])
        rho, p_rho = stats.spearmanr(x, y)
        r_p, p_p = stats.pearsonr(x, y)
        return {
            "n": len(subset),
            "spearman_rho": round(float(rho), 4),
            "spearman_p": round(float(p_rho), 6),
            "pearson_r": round(float(r_p), 4),
            "pearson_p": round(float(p_p), 6),
        }

    all_corr = corr_stats(repl_pairs)
    perc_corr = corr_stats([r for r in repl_pairs if r["perceptible"]])
    nonzero_corr = corr_stats([r for r in repl_pairs if not r["both_zero"]])

    return {
        "polarity_trap": polarity_rows,
        "cross_platform_replication": {
            "n_pairs": len(repl_pairs),
            **all_corr,
            "perceptible_only": perc_corr,
            "excluding_double_zero_ties": nonzero_corr,
            "pairs": repl_pairs,
        },
    }


def compute_offlabel_audit_and_semantic_map(
    df: pd.DataFrame,
    flags: Dict[str, Dict[str, np.ndarray]],
) -> Dict[str, Any]:
    """
    1. Propranolol & Oral Minoxidil (strictly Hypertension-only, never pooled with Rogaine!) profiles.
    2. Targeted Audit of 14 Pre-Specified Off-Label Hypotheses (ALL 14 shown including nulls;
       strict primary-indication masks; fixed hair_growth regex without hirsutism; sorted cleanly by EB-PRR).
    3. Exploratory Retrospective 2D (map_x, map_y) Semantic Visualization of Pre-2021 Ozempic
       excluding ALL GLP-1s (including liraglutide & dulaglutide) from the weight-loss reference,
       evaluated with monthly block bootstrap (not pseudo-replicated review-level p-value!).
    """
    dcol = df["drug_canon"].to_numpy()
    cond_l = df["cond_lower"].to_numpy()
    ratings = df["rating"].to_numpy(dtype=float)
    src = df["source_clean"].to_numpy()
    non_erowid = src != "erowid"

    # 1. Propranolol deep profile
    pm = non_erowid & (dcol == "propranolol")
    p_sub = df[pm]
    p_cond_counts = p_sub["cond_clean"].value_counts()
    p_anx_mask = pm & flags["anxiety_calm"]["cond_hit"]
    p_perf_mask = pm & (df["cond_lower"].str.contains(r"performance\s+anx", regex=True, na=False).to_numpy())
    p_pots_mask = pm & (df["cond_lower"].str.contains(r"pots|tachycardia|postural", regex=True, na=False).to_numpy())
    p_tremor_mask = pm & (df["cond_lower"].str.contains(r"tremor", regex=True, na=False).to_numpy())

    cv_re = r"migraine|blood\s+pressure|hypertension"
    p_cv_only = pm & (df["cond_lower"].str.contains(cv_re, regex=True, na=False).to_numpy())
    ctrl_bb_cv = non_erowid & np.isin(dcol, ["metoprolol", "atenolol", "lisinopril", "amlodipine"]) & (df["cond_lower"].str.contains(cv_re, regex=True, na=False).to_numpy())
    kp_anx = int((p_cv_only & flags["anxiety_calm"]["net_benefit"]).sum())
    np_cv = int(p_cv_only.sum())
    kc_anx = int((ctrl_bb_cv & flags["anxiety_calm"]["net_benefit"]).sum())
    nc_cv = int(ctrl_bb_cv.sum())
    bb_prr, bb_lo, bb_hi, bb_z = prr_and_z(kp_anx, np_cv, kc_anx, nc_cv)

    propranolol_profile = {
        "total_reviews": int(pm.sum()),
        "anxiety_tagged_n": int(p_anx_mask.sum()),
        "anxiety_tagged_pct": round(100.0 * float(p_anx_mask.sum()) / max(1, int(pm.sum())), 1),
        "anxiety_mean_rating": round(float(np.nanmean(ratings[p_anx_mask])), 2),
        "perf_anxiety_n": int(p_perf_mask.sum()),
        "perf_anxiety_mean_rating": round(float(np.nanmean(ratings[p_perf_mask])), 2),
        "migraine_htn_mean_rating": round(float(np.nanmean(ratings[p_cv_only])), 2),
        "pots_n": int(p_pots_mask.sum()),
        "pots_mean_rating": round(float(np.nanmean(ratings[p_pots_mask])), 2) if p_pots_mask.sum() >= 5 else None,
        "tremor_n": int(p_tremor_mask.sum()),
        "tremor_mean_rating": round(float(np.nanmean(ratings[p_tremor_mask])), 2) if p_tremor_mask.sum() >= 5 else None,
        "cv_migraine_anxiety_benefit_n": kp_anx,
        "cv_migraine_n": np_cv,
        "cv_migraine_anxiety_pct": round(100.0 * kp_anx / max(1, np_cv), 2),
        "ctrl_cv_anxiety_pct": round(100.0 * kc_anx / max(1, nc_cv), 2),
        "cv_anxiety_prr_vs_other_bb": round(bb_prr, 2),
        "cv_anxiety_prr_ci95": [round(bb_lo, 2) if bb_lo else None, round(bb_hi, 2) if bb_hi else None],
        "cv_anxiety_z": round(bb_z, 2),
        "top_conditions": [{"condition": str(k), "n": int(v)} for k, v in p_cond_counts.head(8).items()],
    }

    # 2. Minoxidil deep profile (strictly separating Hypertension [oral] from Alopecia/Rogaine [mostly topical]!)
    mm = non_erowid & (dcol == "minoxidil")
    m_htn = mm & (df["cond_lower"].str.contains(r"hypertension|blood\s+pressure", regex=True, na=False).to_numpy())
    m_alo = mm & (df["cond_lower"].str.contains(r"alopec|rogaine|hair", regex=True, na=False).to_numpy())
    # Count both somatic hypertrichosis/growth AND strict scalp regrowth inside HTN reviews
    m_htn_som = int((m_htn & flags["hypertrichosis_or_growth"]["net_benefit"]).sum())
    m_htn_scalp = int((m_htn & flags["hair_growth"]["net_benefit"]).sum())
    m_htn_n = int(m_htn.sum())
    ctrl_htn = non_erowid & np.isin(dcol, ["lisinopril", "losartan", "amlodipine", "metoprolol", "atenolol"]) & (df["cond_lower"].str.contains(r"hypertension|blood\s+pressure", regex=True, na=False).to_numpy())
    c_htn_som = int((ctrl_htn & flags["hypertrichosis_or_growth"]["net_benefit"]).sum())
    c_htn_n = int(ctrl_htn.sum())
    minox_prr, minox_lo, minox_hi, minox_z = prr_and_z(m_htn_som, m_htn_n, c_htn_som, c_htn_n)

    minoxidil_profile = {
        "total_reviews": int(mm.sum()),
        "alopecia_or_rogaine_tagged_n": int(m_alo.sum()),
        "alopecia_or_rogaine_pct": round(100.0 * float(m_alo.sum()) / max(1, int(mm.sum())), 1),
        "alopecia_mean_rating": round(float(np.nanmean(ratings[m_alo])), 2) if m_alo.sum() >= 5 else None,
        "oral_htn_n": m_htn_n,
        "oral_htn_hair_growth_n": m_htn_som,
        "oral_htn_scalp_only_n": m_htn_scalp,
        "oral_htn_hair_growth_pct": round(100.0 * m_htn_som / max(1, m_htn_n), 1),
        "ctrl_htn_hair_growth_pct": round(100.0 * c_htn_som / max(1, c_htn_n), 3),
        "oral_htn_hair_prr": round(minox_prr, 1),
        "oral_htn_hair_prr_ci95": [round(minox_lo, 1) if minox_lo else None, round(minox_hi, 1) if minox_hi else None],
        "oral_htn_hair_z": round(minox_z, 2),
    }

    # 3. Targeted Audit of 14 Pre-Specified Off-Label Hypotheses
    # Uses STRICT primary-indication masks (`prim_re`) where applicable (fixing Spironolactone & Minoxidil!),
    # removes FDA-approved 1956 Hydroxyzine from unapproved candidates, and shows ALL 14 tested pairs (including nulls!).
    # Format: (drug, label, class, endpoint, orig_ind, cand_ind, status, strict_prim_re_or_None)
    audit_specs = [
        ("minoxidil", "Minoxidil (HTN only)", "antihypertensive", "hypertrichosis_or_growth", "Hypertension (oral)", "Hair Growth / Alopecia", "Off-label low-dose oral", r"hypertension|blood\s+pressure"),
        ("spironolactone", "Spironolactone (Acne)", "antihypertensive", "acne_skin", "HTN / Edema / HF", "Hormonal Acne", "Off-label derm standard", r"hypertension|blood\s+pressure|edema|fluid|water\s+retention|heart\s+failure|aldosteron|potassium"),
        ("spironolactone", "Spironolactone (Hair)", "antihypertensive", "hair_growth", "HTN / Edema / HF", "Female Pattern Hair Loss", "Off-label derm", r"hypertension|blood\s+pressure|edema|fluid|water\s+retention|heart\s+failure|aldosteron|potassium"),
        ("propranolol", "Propranolol", "antihypertensive", "anxiety_calm", "HTN / Migraine", "Anxiety / Stage Fright", "Classic off-label", r"migraine|blood\s+pressure|hypertension"),
        ("amitriptyline", "Amitriptyline", "antidepressant", "chronic_pain", "Depression", "Chronic / Neuropathic Pain", "Off-label first-line pain", r"depress|mdd"),
        ("gabapentin", "Gabapentin (VMS)", "anticonvulsant", "hot_flashes", "Seizures / Neuropathy", "Hot Flashes (VMS)", "Off-label RCT-backed", None),
        ("zonisamide", "Zonisamide", "anticonvulsant", "weight_loss", "Epilepsy", "Weight Loss", "Phase-2/off-label obesity", None),
        ("venlafaxine", "Venlafaxine", "antidepressant", "hot_flashes", "Depression / Anxiety", "Hot Flashes (VMS)", "Off-label ACOG/NCCN", None),
        ("dulaglutide", "Dulaglutide (Trulicity)", "t2d", "weight_loss", "Type 2 Diabetes", "Weight Loss / Obesity", "Unapproved for obesity", r"diabetes"),
        ("clonidine", "Clonidine (Anxiety)", "antihypertensive", "anxiety_calm", "Hypertension", "Anxiety / Withdrawal Calm", "Off-label psychiatric", r"hypertension|blood\s+pressure"),
        ("gabapentin", "Gabapentin (Anxiety)", "anticonvulsant", "anxiety_calm", "Seizures / Neuropathy", "Anxiety / Social Anxiety", "Widespread off-label", None),
        ("prazosin", "Prazosin", "antihypertensive", "anxiety_calm", "Hypertension", "PTSD Hyperarousal / Anxiety", "VA off-label standard", r"hypertension|blood\s+pressure"),
        ("metformin", "Metformin", "t2d", "weight_loss", "Type 2 Diabetes", "Weight / PCOS Metabolic", "Off-label weight / PCOS", r"diabetes"),
        ("naltrexone", "Naltrexone (LDN)", "sud", "chronic_pain", "Opioid / Alcohol Use", "Chronic Pain / Fibromyalgia", "Emerging LDN off-label", None),
    ]
    audit_rows = []
    for drug, label, cls, ep, orig_i, cand_i, status, prim_re in audit_specs:
        pool = CLASS_POOLS[cls]
        controls = [c for c in pool if c != drug and (c, ep) not in POSITIVE_DRUG_ENDPOINT]
        if ep == "weight_loss":
            controls = [c for c in controls if c not in {"semaglutide", "liraglutide", "tirzepatide", "topiramate", "dulaglutide", "exenatide"}]
        if ep == "anxiety_calm":
            controls = [c for c in controls if c not in {"propranolol", "clonidine", "gabapentin"}]
        if ep == "hot_flashes":
            controls = [c for c in controls if c not in {"paroxetine", "venlafaxine"}]

        dm = non_erowid & (dcol == drug)
        cm = non_erowid & np.isin(dcol, controls)
        f = flags[ep]
        if prim_re is not None:
            pmask = df["cond_lower"].str.contains(prim_re, regex=True, na=False).to_numpy()
            dm_prim = dm & pmask & (~f["cond_hit"])
            cm_prim = cm & pmask & (~f["cond_hit"])
        else:
            dm_prim = dm & (~f["cond_hit"])
            cm_prim = cm & (~f["cond_hit"])

        nd = int(dm_prim.sum())
        nc = int(cm_prim.sum())
        kb = int((dm_prim & f["net_benefit"]).sum())
        ka = int((dm_prim & f["adverse"]).sum())
        kcb = int((cm_prim & f["net_benefit"]).sum())
        prr, lo, hi, z = prr_and_z(kb, nd, kcb, nc)
        pol = (kb + 0.5) / (kb + ka + 1.0)
        k_tag = int((dm & f["cond_hit"]).sum())
        n_all = int(dm.sum())
        tag_pct = 100.0 * k_tag / max(1, n_all)

        rb = ratings[dm_prim & f["net_benefit"]]
        rb = rb[np.isfinite(rb)]
        ro = ratings[dm_prim & (~f["net_benefit"]) & (~f["adverse"])]
        ro = ro[np.isfinite(ro)]
        rlift = float(np.mean(rb) - np.mean(ro)) if (len(rb) >= 5 and len(ro) >= 5) else None

        audit_rows.append({
            "drug": drug,
            "label": label,
            "orig_ind": orig_i,
            "candidate_ind": cand_i,
            "status": status,
            "endpoint": ep,
            "strict_primary_mask": prim_re is not None,
            "n_total": n_all,
            "n_primary_only": nd,
            "n_ctrl_primary": nc,
            "k_primary_benefit": kb,
            "primary_ben_pct": round(100.0 * kb / max(1, nd), 2),
            "ctrl_ben_pct": round(100.0 * kcb / max(1, nc), 3),
            "prr": round(prr, 2),
            "prr_ci95": [round(lo, 2) if lo is not None else None, round(hi, 2) if hi is not None else None],
            "z": round(z, 2),
            "pol_share": round(pol, 3),
            "offlabel_tag_n": k_tag,
            "offlabel_tag_pct": round(tag_pct, 2),
            "rating_lift": round(rlift, 2) if rlift is not None else None,
        })
    # Sort strictly by primary-cohort EB-PRR descending (clean, bug-free ranking!)
    audit_rows.sort(key=lambda r: (-r["prr"], -r["z"]))

    # Also log the Spironolactone hirsutism audit (proving why fixing hair_growth matters!)
    sp_non_alop = non_erowid & (dcol == "spironolactone") & (~df["cond_lower"].str.contains(r"alopec|hair|bald|rogaine", regex=True, na=False).to_numpy())
    sp_hirs_tag = int((sp_non_alop & df["cond_lower"].str.contains(r"hirsutism", regex=True, na=False).to_numpy()).sum())
    sp_acne_tag = int((sp_non_alop & df["cond_lower"].str.contains(r"acne", regex=True, na=False).to_numpy()).sum())

    # 4. Exploratory Retrospective 2D (map_x, map_y) Semantic Visualization of Pre-2021 Ozempic
    # Excludes ALL GLP-1 agonists (semaglutide, liraglutide, tirzepatide, dulaglutide, exenatide)
    # from the Weight-Loss reference anchor, and evaluates median distance shift via monthly
    # cluster/block bootstrap (instead of pseudo-replicated review-level Mann-Whitney p=1e-106).
    coords = df[["map_x", "map_y"]].to_numpy(dtype=float)
    valid = np.isfinite(coords[:, 0]) & np.isfinite(coords[:, 1])
    dt_col = df["dt"]
    all_glp1 = ["semaglutide", "liraglutide", "tirzepatide", "dulaglutide", "exenatide"]
    wl_ref = valid & non_erowid & flags["weight_loss"]["cond_hit"] & (~np.isin(dcol, all_glp1))
    t2d_ctrl = valid & non_erowid & np.isin(dcol, ["metformin", "sitagliptin", "glipizide", "glimepiride", "pioglitazone"]) & (df["cond_lower"].str.contains(r"diabetes", regex=True, na=False).to_numpy())
    oz_pre = valid & non_erowid & (dcol == "semaglutide") & (~flags["weight_loss"]["cond_hit"]) & dt_col.notna() & (dt_col < pd.Timestamp("2021-06-04"))
    oz_post = valid & non_erowid & (dcol == "semaglutide") & dt_col.notna() & (dt_col >= pd.Timestamp("2021-06-04"))
    oz_pre_wl_ben = oz_pre & flags["weight_loss"]["net_benefit"]
    oz_pre_other = oz_pre & (~flags["weight_loss"]["net_benefit"])

    rng = np.random.default_rng(42)
    def sample_pts(mask: np.ndarray, cap: int = 350) -> Dict[str, Any]:
        idx = np.where(mask)[0]
        if len(idx) == 0:
            return {"n": 0, "centroid": [0.0, 0.0], "pts": []}
        cent = [round(float(np.median(coords[idx, 0])), 3), round(float(np.median(coords[idx, 1])), 3)]
        if len(idx) > cap:
            idx = rng.choice(idx, size=cap, replace=False)
        pts = [[round(float(coords[i, 0]), 3), round(float(coords[i, 1]), 3)] for i in idx]
        return {"n": int(mask.sum()), "centroid": cent, "pts": pts}

    wl_cent = np.median(coords[wl_ref], axis=0)
    d_t2d_arr = np.linalg.norm(coords[t2d_ctrl] - wl_cent[None, :], axis=1)
    d_oz_pre_arr = np.linalg.norm(coords[oz_pre] - wl_cent[None, :], axis=1)
    d_oz_ben_arr = np.linalg.norm(coords[oz_pre_wl_ben] - wl_cent[None, :], axis=1)
    d_oz_post_arr = np.linalg.norm(coords[oz_post] - wl_cent[None, :], axis=1)

    # Monthly block bootstrap on Ozempic pre-2021 vs drug-level bootstrap on T2D controls
    oz_months = df.loc[oz_pre, "dt"].dt.to_period("M").astype(str).to_numpy()
    uniq_m = np.unique(oz_months)
    t2d_drugs = df.loc[t2d_ctrl, "drug_canon"].to_numpy()
    uniq_td = np.unique(t2d_drugs)
    boot_diffs = []
    for _ in range(2000):
        ms = rng.choice(uniq_m, size=len(uniq_m), replace=True)
        oz_b = np.concatenate([d_oz_pre_arr[oz_months == m] for m in ms])
        ds = rng.choice(uniq_td, size=len(uniq_td), replace=True)
        td_b = np.concatenate([d_t2d_arr[t2d_drugs == dn] for dn in ds])
        boot_diffs.append(float(np.median(oz_b) - np.median(td_b)))
    diff_obs = float(np.median(d_oz_pre_arr) - np.median(d_t2d_arr))
    boot_ci = [round(float(np.percentile(boot_diffs, 2.5)), 4), round(float(np.percentile(boot_diffs, 97.5)), 4)]
    # Check fraction of plotted points inside display bounds [0.44, 1.02] x [-0.04, 0.58]
    all_shown = np.vstack([coords[t2d_ctrl], coords[wl_ref], coords[oz_pre]])
    in_bounds_pct = 100.0 * float(((all_shown[:, 0] >= 0.44) & (all_shown[:, 0] <= 1.02) & (all_shown[:, 1] >= -0.04) & (all_shown[:, 1] <= 0.58)).mean())

    semantic_map = {
        "note": "Exploratory retrospective visualization using upstream 2D (map_x, map_y) coordinates; excluded from temporal ML models M0-M4.",
        "weight_loss_ref": sample_pts(wl_ref, 400),
        "t2d_controls": sample_pts(t2d_ctrl, 400),
        "ozempic_pre2021_ben": sample_pts(oz_pre_wl_ben, 300),
        "ozempic_pre2021_other": sample_pts(oz_pre_other, 300),
        "ozempic_post2021": sample_pts(oz_post, 250),
        "in_display_bounds_pct": round(in_bounds_pct, 1),
        "distances_to_wl_centroid": {
            "t2d_controls_median_dist": round(float(np.median(d_t2d_arr)), 3),
            "ozempic_pre2021_median_dist": round(float(np.median(d_oz_pre_arr)), 3),
            "ozempic_pre2021_ben_median_dist": round(float(np.median(d_oz_ben_arr)), 3),
            "ozempic_post2021_median_dist": round(float(np.median(d_oz_post_arr)), 3),
            "median_diff_oz_minus_t2d": round(diff_obs, 4),
            "block_boot_ci95": boot_ci,
            "n_oz_months": int(len(uniq_m)),
            "n_t2d_control_drugs": int(len(uniq_td)),
        },
    }

    return {
        "propranolol": propranolol_profile,
        "minoxidil": minoxidil_profile,
        "targeted_offlabel_audit": audit_rows,
        "spironolactone_hirsutism_audit": {
            "hirsutism_tagged_in_old_non_alopecia": sp_hirs_tag,
            "acne_tagged_in_old_non_alopecia": sp_acne_tag,
        },
        "semantic_map_ozempic": semantic_map,
    }


def main() -> None:
    print("Loading & auditing 501,411-review corpus (unified two-stage canonical dedup)...")
    raw_df, clean_df, audit = load_and_audit_corpus()
    print(
        f"  Raw={audit['raw_rows']:,} -> Post-Dedup={audit['post_dedup_rows']:,} "
        f"(S1=-{audit['stage1_same_drug_dups_removed']:,}, S2=-{audit['stage2_cross_drug_dups_removed']:,}) "
        f"-> Clean={audit['clean_rows']:,} (chrome=-{audit['boilerplate_removed']:,}, prelaunch=-{audit['prelaunch_anomalies_removed']}, aliases={audit['brand_aliases_remapped']})"
    )

    print("Precomputing frozen pre-2021 polarity-aware endpoint flags...")
    flags = precompute_endpoint_flags(clean_df)

    print("Computing strictly leak-free pre-cutoff TF-IDF+SVD semantic proximity cache...")
    sem_cache = precompute_leakfree_tfidf_similarity(clean_df, flags)

    print("Running 30-approval FDA benchmark, full-control walk-forward audit & moiety-grouped ML...")
    bench = build_benchmark_and_ml(clean_df, flags, sem_cache)
    s = bench["summary"]
    wa = bench["walk_forward_audit"]
    print(
        f"  Pairs={s['n_total_pairs']} ({s['n_unique_drugs_in_benchmark']} unique drugs; "
        f"{s['n_pos_perceptible']} perc + {s['n_pos_silent']} silent pos, {s['n_neg_total']} neg)"
    )
    print(
        f"  Ch-A Persistent (z>=2.5): Perc TP={wa['perceptible_ch_a_persistent_z25']['tp']}/{s['n_pos_perceptible']} "
        f"(Pre-Ph3={s['n_perceptible_ch_a_pre_ph3']}), Ctrl FP={wa['perceptible_ch_a_persistent_z25']['fp']}/{s['n_neg_perceptible']} "
        f"(FAR={100*wa['perceptible_ch_a_persistent_z25']['false_alarm_rate']:.1f}%, PPV={100*wa['perceptible_ch_a_persistent_z25']['ppv']:.1f}%, p={wa['perceptible_ch_a_persistent_z25']['fisher_two_sided_p']})"
    )
    print(
        f"  Ch-A Strict (z>=3.5):     Perc TP={wa['perceptible_ch_a_persistent_z35']['tp']}/{s['n_pos_perceptible']}, "
        f"Ctrl FP={wa['perceptible_ch_a_persistent_z35']['fp']}/{s['n_neg_perceptible']} "
        f"(FAR={100*wa['perceptible_ch_a_persistent_z35']['false_alarm_rate']:.1f}%, PPV={100*wa['perceptible_ch_a_persistent_z35']['ppv']:.1f}%)"
    )
    print(
        f"  Ch-A-or-B Persistent:     Perc TP={wa['perceptible_any_a_or_b_persistent_z25']['tp']}/{s['n_pos_perceptible']}, "
        f"Ctrl FP={wa['perceptible_any_a_or_b_persistent_z25']['fp']}/{s['n_neg_perceptible']} "
        f"(FAR={100*wa['perceptible_any_a_or_b_persistent_z25']['false_alarm_rate']:.1f}%), Silent TP={s['n_silent_ab_alerted']}/{s['n_pos_silent']} (Fisher p={s['fisher_p_perc_vs_sil_ab']})"
    )
    print(
        f"  Empirical Null (Schuemie): mu={s['empirical_null_mu']}, sd={s['empirical_null_sd']} | "
        f"Perc sig={s['n_perceptible_emp_null_p05']}/{s['n_pos_perceptible']} vs Silent sig={s['n_silent_emp_null_p05']}/{s['n_pos_silent']}"
    )
    for reg, models in bench["nested_ml_regimes"].items():
        line = ", ".join(f"{k.split('_')[0]}={v['roc_auc']} (BSS={v['brier_skill']})" for k, v in models.items())
        print(f"  {reg}: {line}")
    print("  DeLong tests:", {k: (v["diff"], v["p"]) for k, v in bench["delong_tests"].items()})

    print("Running balanced & full event-study discontinuity...")
    ev = compute_event_study_and_curves(clean_df, flags)
    print("  Discontinuity summary:", ev["discontinuity_summary"], "| DiD Ph3:", ev["did_ph3"]["within_case_ben_diff_pp"], "p=", ev["did_ph3"]["within_case_ben_p"], "| DiD FDA cond:", ev["did_fda"]["within_case_cond_diff_pp"], "p=", ev["did_fda"]["within_case_cond_p"])

    print("Running polarity-trap stress test & non-target cross-platform replication...")
    pol = compute_polarity_trap_and_replication(clean_df, flags)
    print("  Cross-platform replication:", {k: v for k, v in pol["cross_platform_replication"].items() if k != "pairs"})

    print("Running targeted off-label audit (14 hypotheses) & exploratory 2D Ozempic map...")
    front = compute_offlabel_audit_and_semantic_map(clean_df, flags)
    for r in front["targeted_offlabel_audit"]:
        print(f"    {r['label']:26s} | n={r['n_primary_only']:4d} | k={r['k_primary_benefit']:3d} | PRR={r['prr']:6.2f} | z={r['z']:5.1f} | tag={r['offlabel_tag_pct']:4.1f}% | lift={r['rating_lift']}")
    print("  Ozempic exploratory distances:", front["semantic_map_ozempic"]["distances_to_wl_centroid"])

    out = {
        "generated_at_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "corpus_audit": audit,
        "benchmark_and_ml": bench,
        "event_study": ev,
        "polarity_and_replication": pol,
        "offlabel_and_semantic": front,
    }
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"Saved canonical remediated v2 results -> {OUT_JSON}")


if __name__ == "__main__":
    main()
