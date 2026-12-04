"""
Hybrid intent ranking.

Three independent signals are combined, because each fails in
different ways on a small dataset:

  1. classifier  - logistic regression probability (generalises)
  2. similarity  - cosine similarity to the closest training example
                   (precise when a question resembles a known one)
  3. keywords    - domain terms from lexicon.py ("amdox", "linkedin",
                   "mca"), which work even for one-word questions

Out-of-domain questions are rejected when none of the signals is
convincing.
"""

import pickle
import re

from sklearn.metrics.pairwise import cosine_similarity

from lexicon import INTENT_KEYWORDS
from nlp import normalize


with open("model/intent_model.pkl", "rb") as file:
    _bundle = pickle.load(file)

_pipeline = _bundle["pipeline"]
_features = _pipeline.named_steps["features"]
_classes = list(_pipeline.classes_)
_vocabulary = _bundle["vocabulary"]
_pattern_matrix = _bundle["pattern_matrix"]
_pattern_labels = _bundle["pattern_labels"]


_KEYWORD_RES = {
    intent: [
        (re.compile(rf"\b{re.escape(keyword)}\b"), weight)
        for keyword, weight in keywords.items()
    ]
    for intent, keywords in INTENT_KEYWORDS.items()
}


# ============================================================
# TUNING
# ============================================================

W_CLASSIFIER = 0.5
W_SIMILARITY = 0.5
W_KEYWORD = 0.4

# Without any keyword hit, the best domain intent must reach this
# combined score (and beat "unknown") to be accepted.
MIN_SCORE = 0.40


def normalize_question(question):
    return normalize(question, _vocabulary)


def keyword_scores(normalized):
    """intent -> strongest keyword weight found in the question."""

    scores = {}

    for intent, patterns in _KEYWORD_RES.items():
        best = max(
            (w for rx, w in patterns if rx.search(normalized)),
            default=0.0,
        )
        if best:
            scores[intent] = best

    return scores


def rank_intents(question):
    """
    Returns (ranking, normalized_question, keyword_hits) where
    ranking is a list of dicts sorted best-first.
    """

    normalized = normalize_question(question)

    if not normalized:
        return [], normalized, {}

    probabilities = _pipeline.predict_proba([normalized])[0]

    query_vector = _features.transform([normalized])
    similarities = cosine_similarity(query_vector, _pattern_matrix)[0]

    keywords = keyword_scores(normalized)

    ranking = []

    for index, intent in enumerate(_classes):

        mask = _pattern_labels == intent
        similarity = float(similarities[mask].max()) if mask.any() else 0.0
        probability = float(probabilities[index])
        keyword = keywords.get(intent, 0.0)

        score = (
            W_CLASSIFIER * probability
            + W_SIMILARITY * similarity
            + W_KEYWORD * keyword
        )

        ranking.append({
            "intent": intent,
            "score": score,
            "probability": probability,
            "similarity": similarity,
            "keyword": keyword,
        })

    ranking.sort(key=lambda r: r["score"], reverse=True)

    return ranking, normalized, keywords


def predict_intent(question):
    """
    Returns (intent, confidence, details).

    intent is "unknown" when the question is out of scope.
    """

    ranking, normalized, keywords = rank_intents(question)

    if not ranking:
        return "unknown", 0.0, {"normalized": normalized, "ranking": []}

    domain = [r for r in ranking if r["intent"] != "unknown"]
    unknown = next((r for r in ranking if r["intent"] == "unknown"), None)

    best = domain[0]

    # "hello, what projects has he made" -> answer the question, not
    # the greeting, when another topic is also clearly present.
    if best["intent"] == "greeting" and len(domain) > 1:
        runner_up = domain[1]
        if runner_up["keyword"] > 0 or runner_up["score"] >= MIN_SCORE:
            best = runner_up

    unknown_score = unknown["score"] if unknown else 0.0

    details = {
        "normalized": normalized,
        "keywords": keywords,
        "ranking": ranking[:3],
    }

    # A domain keyword is strong evidence on its own
    # ("linkedin?", "mca?", "internships").
    if best["keyword"] > 0 and best["score"] >= unknown_score:
        return best["intent"], best["score"], details

    if best["score"] >= MIN_SCORE and best["score"] > unknown_score:
        return best["intent"], best["score"], details

    return "unknown", best["score"], details


# ============================================================
# DEBUG
#
#   python predict.py
# ============================================================

if __name__ == "__main__":

    while True:
        question = input("\nYou: ").strip()
        if question.lower() in ("exit", "quit"):
            break

        intent, confidence, details = predict_intent(question)
        print(f"normalized : {details['normalized']}")
        print(f"intent     : {intent} ({confidence:.2f})")
        for r in details["ranking"]:
            print(
                f"   {r['intent']:<16} score={r['score']:.2f} "
                f"p={r['probability']:.2f} sim={r['similarity']:.2f} "
                f"kw={r['keyword']:.1f}"
            )
