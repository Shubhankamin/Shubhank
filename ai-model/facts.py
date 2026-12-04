"""
Fact search over resume_data.json.

When a question doesn't fit any intent ("any real estate work?",
"has he done 3d model processing"), we search every answer in the
resume data for the one that shares the most meaningful words with
the question.

Common words ("what", "your", "is") are ignored, so off-topic
questions ("capital of germany") don't match anything.
"""

import json

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from nlp import normalize


with open("data/resume_data.json", encoding="utf-8") as file:
    _resume = json.load(file)


# Generic words that appear in almost every answer and carry no
# meaning for search on top of sklearn's English stop words.
_EXTRA_STOP = {
    "you", "your", "worked", "work", "experience", "including",
    "using", "used", "built", "application", "app", "project",
    "development", "developed", "modern", "related", "also", "other",
    "various", "range", "tell", "know", "done", "any", "ha", "have",
}


def _collect(node, intent, topic=None):
    """Yield (intent, topic, text) for every answer string."""

    if isinstance(node, str):
        yield intent, topic, node
        return

    if not isinstance(node, dict):
        return

    for key, value in node.items():

        if (
            intent == "projects"
            and key in ("project_details", "project_followups")
            and isinstance(value, dict)
        ):
            for project, sub in value.items():
                yield from _collect(sub, intent, project)
        else:
            yield from _collect(value, intent, topic)


_FACTS = []
for _intent, _node in _resume.items():
    if _intent in ("greeting",):
        continue
    for item in _collect(_node, _intent):
        if item not in _FACTS:
            _FACTS.append(item)


_vectorizer = TfidfVectorizer(
    stop_words=list(
        TfidfVectorizer(stop_words="english").get_stop_words() | _EXTRA_STOP
    ),
    ngram_range=(1, 2),
    sublinear_tf=True,
    token_pattern=r"(?u)\b[a-z0-9][a-z0-9]+\b",
)

_matrix = _vectorizer.fit_transform(normalize(text) for _, _, text in _FACTS)


MIN_FACT_SCORE = 0.25


def search_facts(question, min_score=MIN_FACT_SCORE):
    """
    Returns {"intent", "topic", "answer", "score"} for the best
    matching fact, or None if nothing matches well enough.
    """

    query = _vectorizer.transform([normalize(question)])

    if query.nnz == 0:
        return None

    scores = cosine_similarity(query, _matrix)[0]
    best = int(scores.argmax())

    if scores[best] < min_score:
        return None

    intent, topic, text = _FACTS[best]

    return {
        "intent": intent,
        "topic": topic,
        "answer": text,
        "score": float(scores[best]),
    }


if __name__ == "__main__":
    while True:
        q = input("\nQuestion: ").strip()
        if q in ("exit", "quit"):
            break
        print(search_facts(q, min_score=0.0))
