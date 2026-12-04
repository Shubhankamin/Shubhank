"""
Text normalisation shared by training and inference.

Both train.py and the live API run every sentence through normalize(),
so the classifier always sees text in the same canonical form:

    "Does he know Vue.js?"      -> "do you know vue"
    "What's Shubhank's stack"   -> "what is your stack"
    "list your technical skils" -> "list your technical skills"
"""

import re
from difflib import get_close_matches


# ============================================================
# CONTRACTIONS
# ============================================================

CONTRACTIONS = {
    "what's": "what is",
    "whats": "what is",
    "where's": "where is",
    "who's": "who is",
    "how's": "how is",
    "that's": "that is",
    "it's": "it is",
    "he's": "he is",
    "you've": "you have",
    "he've": "he has",
    "you're": "you are",
    "i'm": "i am",
    "i'd": "i would",
    "can't": "can not",
    "don't": "do not",
    "doesn't": "does not",
    "didn't": "did not",
    "isn't": "is not",
    "hasn't": "has not",
    "haven't": "have not",
}


# ============================================================
# PERSON MAPPING
#
# The training patterns are written in the second person
# ("What are your skills?"), but visitors mostly ask in the
# third person ("What are his skills?"). Mapping everything to
# the second person means one pattern covers both.
# ============================================================

PERSON = {
    "shubhank's": "your",
    "shubhanks": "your",
    "his": "your",
    "he": "you",
    "him": "you",
    "himself": "yourself",
    "shubhank": "you",
    "does": "do",
    "has": "have",
    "was": "were",
    "is": "are",
}


# ============================================================
# SYNONYMS / SPELLING VARIANTS
#
# Applied to whole tokens after person mapping.
# ============================================================

SYNONYMS = {
    "u": "you",
    "ur": "your",
    "r": "are",
    "pls": "please",
    "plz": "please",
    "hii": "hi",
    "hiii": "hi",
    "helo": "hello",
    "hey": "hello",
    "cv": "resume",
    "résumé": "resume",
    "uni": "university",
    "varsity": "university",
    "techs": "tech",
    "techstack": "tech stack",
    "fullstack": "full stack",
    "ecommerce": "ecommerce",
    "apps": "app",
    "websites": "website",
    "sites": "website",
    "site": "website",
    "projects": "project",
    "skills": "skill",
    "internships": "internship",
    "interned": "intern",
    "interning": "intern",
    "technologies": "technology",
    "languages": "language",
    "frameworks": "framework",
    "companies": "company",
    "databases": "database",
    "apis": "api",
    "colour": "color",
}


# Multi-word phrases joined before tokenising so they survive as one unit.
PHRASES = [
    (r"\bfront\s+end\b", "frontend"),
    (r"\bback\s+end\b", "backend"),
    (r"\bweb\s+dev\b", "web development"),
    (r"\bvue\s*\.?\s*js\b", "vue"),
    (r"\bnuxt\s*\.?\s*js\b", "nuxt"),
    (r"\bnext\s*\.?\s*js\b", "nextjs"),
    (r"\bnode\s*\.?\s*js\b", "nodejs"),
    (r"\breact\s*\.?\s*js\b", "react"),
    (r"\bexpress\s*\.?\s*js\b", "express"),
    (r"\bfront-end\b", "frontend"),
    (r"\bback-end\b", "backend"),
    (r"\bfull-stack\b", "full stack"),
    (r"\be-commerce\b", "ecommerce"),
    (r"&", " and "),
]


TOKEN_RE = re.compile(r"[a-z0-9#+]+(?:\.[a-z0-9]+)*")


def _clean(text):

    text = text.lower().strip()
    text = text.replace("’", "'").replace("`", "'")

    # "skillsss" -> "skills", "hellooo" -> "hello"
    text = re.sub(r"([a-z])\1{2,}", r"\1", text)

    for short, full in CONTRACTIONS.items():
        text = re.sub(rf"\b{re.escape(short)}\b", full, text)

    for pattern, replacement in PHRASES:
        text = re.sub(pattern, replacement, text)

    return text


def tokenize(text):
    """Lowercased tokens, no person mapping. Used for entity matching."""
    return TOKEN_RE.findall(_clean(text))


def normalize(text, vocabulary=None):
    """
    Canonical form used by the classifier.

    If a vocabulary is given, unknown words of 4+ letters are snapped
    to the closest known word (simple typo correction).
    """

    tokens = []

    for token in TOKEN_RE.findall(_clean(text)):

        token = SYNONYMS.get(token, token)
        token = PERSON.get(token, token)

        if (
            vocabulary
            and token not in vocabulary
            and len(token) >= 4
            and token.isalpha()
        ):
            # 0.75 lets a 4-letter word differ by one letter ("teck" -> "tech")
            match = get_close_matches(token, vocabulary, n=1, cutoff=0.75)
            # Length guard: a typo rarely changes length by more than one
            # letter, while real words do ("internet" must not -> "intern").
            if match and abs(len(match[0]) - len(token)) <= 1:
                token = match[0]

        tokens.append(token)

    return " ".join(tokens)
