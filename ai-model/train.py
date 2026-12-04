"""
Train the intent classifier.

    python train.py

Reads data/intents.json and writes model/intent_model.pkl.
Re-run it whenever intents.json changes, then run evaluate.py.
"""

import json
import pickle

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.pipeline import FeatureUnion, Pipeline

from lexicon import INTENT_KEYWORDS, TECHNOLOGIES
from nlp import normalize, tokenize


# ============================================================
# 1. LOAD + NORMALISE TRAINING DATA
# ============================================================

with open("data/intents.json", encoding="utf-8") as file:
    data = json.load(file)

raw_sentences = []
labels = []

for intent in data["intents"]:
    for pattern in intent["patterns"]:
        raw_sentences.append(pattern)
        labels.append(intent["tag"])


# Vocabulary used for typo correction at inference time:
# every word in the (normalised) patterns plus every keyword and
# technology alias, so "skils" -> "skill" and "teck" -> "tech".
vocabulary = set()

for sentence in raw_sentences:
    vocabulary.update(normalize(sentence).split())

for keywords in INTENT_KEYWORDS.values():
    for keyword in keywords:
        vocabulary.update(keyword.split())

for aliases in TECHNOLOGIES.values():
    for alias in aliases:
        vocabulary.update(tokenize(alias))

vocabulary = sorted(vocabulary)

sentences = [normalize(s, vocabulary) for s in raw_sentences]


print("=" * 50)
print("SHUBHANK AI - MODEL TRAINING")
print("=" * 50)
print(f"Training examples: {len(sentences)}")
print(f"Number of intents: {len(set(labels))}")
print(f"Vocabulary size:   {len(vocabulary)}")


# ============================================================
# 2. MODEL
#
# Word n-grams capture phrasing ("work experience"),
# character n-grams make it robust to typos and word forms
# ("internship" / "interned", "skils" / "skills").
# ============================================================

def build_pipeline():

    features = FeatureUnion([
        ("words", TfidfVectorizer(
            ngram_range=(1, 2),
            sublinear_tf=True,
        )),
        ("chars", TfidfVectorizer(
            analyzer="char_wb",
            ngram_range=(2, 5),
            sublinear_tf=True,
        )),
    ])

    classifier = LogisticRegression(
        C=10,
        max_iter=5000,
        class_weight="balanced",
    )

    return Pipeline([
        ("features", features),
        ("classifier", classifier),
    ])


# ============================================================
# 3. CROSS-VALIDATION (for reporting only)
#
# 5-fold CV gives a far more stable accuracy estimate than a
# single 80/20 split on a dataset this small.
# ============================================================

cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)

scores = cross_val_score(
    build_pipeline(), sentences, labels, cv=cv, scoring="accuracy"
)

print(f"\n5-fold CV accuracy: {scores.mean():.3f} (+/- {scores.std():.3f})")


# ============================================================
# 4. FINAL MODEL - TRAINED ON *ALL* DATA
#
# (The old script saved the model trained on only 80% of the
# patterns, silently throwing away a fifth of the training data.)
# ============================================================

pipeline = build_pipeline()
pipeline.fit(sentences, labels)

features = pipeline.named_steps["features"]
pattern_matrix = features.transform(sentences)


# ============================================================
# 5. SAVE
# ============================================================

bundle = {
    "pipeline": pipeline,
    "vocabulary": vocabulary,
    # used for nearest-example similarity at inference time
    "pattern_matrix": pattern_matrix,
    "pattern_labels": np.array(labels),
    "pattern_texts": raw_sentences,
}

with open("model/intent_model.pkl", "wb") as file:
    pickle.dump(bundle, file)

print("\nSaved model/intent_model.pkl")
