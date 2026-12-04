"""
Entity and follow-up detection.

  detect_project(question)        -> "healthstream" | ... | None
  detect_technologies(question)   -> ["React Native", "Docker", ...]
  detect_followup(normalized, previous_intent, keyword_hits)
                                  -> "technologies" | "features" | ... | None
"""

import re
from difflib import SequenceMatcher, get_close_matches

from lexicon import (
    AMBIGUOUS_TECH_ALIASES,
    PROJECT_ALIASES,
    TECHNOLOGIES,
)
from nlp import tokenize


# ============================================================
# PROJECTS
# ============================================================

_PROJECT_LOOKUP = {
    alias: project
    for project, aliases in PROJECT_ALIASES.items()
    for alias in aliases
}


def _joined_ngrams(tokens, max_n=4):
    """'lost and found app' -> {'lost', 'lostand', 'lostandfound', ...}"""
    grams = set()
    for n in range(1, max_n + 1):
        for i in range(len(tokens) - n + 1):
            grams.add("".join(tokens[i:i + n]))
    return grams


# Typo tolerance for project names ("helthstream", "agrimrt").
# Only aliases of 8+ letters, so short words can't be "corrected"
# into a project name by accident.
_FUZZY_PROJECT_CUTOFF = 0.85


def detect_project(question):
    """
    Spacing/punctuation/typo-insensitive:
    'Health Stream', 'chaton', 'Lost & Found', 'helthstream'.
    """

    grams = _joined_ngrams(tokenize(question))

    for alias, project in _PROJECT_LOOKUP.items():
        if alias in grams:
            return project

    best, best_ratio = None, 0.0

    for gram in grams:
        for alias, project in _PROJECT_LOOKUP.items():
            if len(alias) < 8 or abs(len(gram) - len(alias)) > 2:
                continue
            ratio = SequenceMatcher(None, gram, alias).ratio()
            if ratio > best_ratio:
                best, best_ratio = project, ratio

    return best if best_ratio >= _FUZZY_PROJECT_CUTOFF else None


# ============================================================
# TECHNOLOGIES
# ============================================================

_TECH_LOOKUP = {}
for name, aliases in TECHNOLOGIES.items():
    for alias in aliases:
        _TECH_LOOKUP[tuple(tokenize(alias))] = name

_MAX_TECH_TOKENS = max(len(k) for k in _TECH_LOOKUP)

# Single-word aliases eligible for typo matching ("typscript",
# "postgress", "reactt"). Short and ambiguous aliases are excluded.
_FUZZY_TECH = {
    key[0]: name for key, name in _TECH_LOOKUP.items()
    if len(key) == 1 and len(key[0]) >= 6
    and key[0] not in AMBIGUOUS_TECH_ALIASES
}

# Words that show the question is about technology, used to accept
# aliases that are also normal English words ("next", "rest", "go").
_TECH_CONTEXT = re.compile(
    r"\b(know|knows|use|uses|used|using|experience|experienced|"
    r"familiar|proficient|skilled|worked|work with|good (at|with)|"
    r"tech|technology|technologies|stack|framework|language|library|"
    r"code|coding|program)\b"
)


def detect_technologies(question):
    """Technologies named in the question, longest match first."""

    tokens = tokenize(question)
    tech_context = bool(_TECH_CONTEXT.search(" ".join(tokens)))

    found = []
    i = 0

    while i < len(tokens):

        for n in range(min(_MAX_TECH_TOKENS, len(tokens) - i), 0, -1):

            key = tuple(tokens[i:i + n])
            name = _TECH_LOOKUP.get(key)

            if name is None:
                continue

            if n == 1 and key[0] in AMBIGUOUS_TECH_ALIASES and not tech_context:
                continue

            if name not in found:
                found.append(name)
            i += n
            break

        else:
            name = _fuzzy_tech(tokens[i])
            if name and name not in found:
                found.append(name)
            i += 1

    return found


def _fuzzy_tech(token):

    if len(token) < 6 or not token.isalpha():
        return None

    match = get_close_matches(token, _FUZZY_TECH, n=1, cutoff=0.85)

    if match and abs(len(match[0]) - len(token)) <= 1:
        return _FUZZY_TECH[match[0]]

    return None


# ============================================================
# FOLLOW-UPS
#
# Patterns run on the normalised question (second person,
# singular), e.g. "which tech was used?" -> "which tech were used".
# ============================================================

FOLLOWUP_PATTERNS = [
    ("features", re.compile(
        r"\bfeatures?\b|\bfunctionalit|"
        r"\bwhat (can|do) (it|that|this)( app| project| application)? do\b"
    )),
    ("workflow", re.compile(
        r"\bhow (do|did|are|were) (it|that|this|the (app|project|application|platform))"
        r"( \w+)? work|\bworkflow\b|\bprocess\b"
    )),
    ("technologies", re.compile(
        r"\b(tech|technology|stack|tool|tools|framework|language|librar(y|ies))\b|"
        r"\b(built|made|developed|build|make) (it |that |this )?(with|using|in)\b"
    )),
    ("mobile", re.compile(r"\b(mobile|android|ios)\b")),
    ("role", re.compile(r"\b(role|position|title|designation)\b")),
    ("what_did_you_do", re.compile(
        r"\bwhat (did|do|were|are) you do(ing)?\b|\bresponsibilit|"
        r"\bwork(ed)? on\b|\bduties\b"
    )),
    ("details", re.compile(
        r"\btell me more\b|\bmore (about|detail|details|info)\b|"
        r"\belaborate\b|\bexplain (it|that|this)\b|\bgo on\b|\bdetails?\b"
    )),
]


# Strong keyword hits for these intents do NOT count as "the user
# changed topic" for the given follow-up type. E.g. "what tech did
# he use there?" contains the skills keyword "tech", but it is still
# a follow-up.
_ABSORBED = {
    "technologies": {"skills", "frontend", "backend"},
    "mobile": {"mobile", "projects"},
    "features": {"projects", "mobile"},
    "workflow": {"projects", "mobile"},
    "details": {"projects"},
    "role": set(),
    "what_did_you_do": set(),
}

_REFERENCE = re.compile(r"\b(it|that|this|there|them|those|they|one|ones)\b")


def detect_followup(normalized, previous_intent, keyword_hits):
    """
    Returns the follow-up type, or None if the question should be
    treated as a fresh question.
    """

    if not previous_intent or previous_intent in ("unknown", "greeting"):
        return None

    followup_type = next(
        (name for name, rx in FOLLOWUP_PATTERNS if rx.search(normalized)),
        None,
    )

    if followup_type is None:
        return None

    # Did the user clearly switch topic? ("what did you do at college")
    new_topics = {
        intent for intent, weight in keyword_hits.items()
        if weight >= 1.0
        and intent != previous_intent
        and intent not in _ABSORBED[followup_type]
    }

    if new_topics:
        return None

    # Long questions with no reference word are usually new questions.
    if len(normalized.split()) > 8 and not _REFERENCE.search(normalized):
        return None

    return followup_type
