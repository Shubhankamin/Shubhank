"""
Decision engine: question + conversation -> answer.

Order of checks (first match wins):

  1. a specific project is named         ("tell me about healthstream")
  2. specific technologies are named     ("does he know docker?")
  3. follow-up on the previous answer    ("what features does it have?")
  4. hybrid intent ranking (predict.py)  ("where did he study?")
"""

import json
import re

from context import detect_followup, detect_project, detect_technologies
from conversation import ConversationContext
from facts import search_facts
from lexicon import PROJECT_DISPLAY, TECHNOLOGIES
from predict import keyword_scores, normalize_question, predict_intent


with open("data/resume_data.json", encoding="utf-8") as file:
    resume_data = json.load(file)


PROJECTS = resume_data.get("projects", {})
PROJECT_DETAILS = PROJECTS.get("project_details", {})
PROJECT_FOLLOWUPS = PROJECTS.get("project_followups", {})


UNKNOWN_ANSWER = (
    "I'm designed to answer questions about Shubhank's skills, "
    "experience, education, projects and professional background. "
    "Try asking something like \"What are his skills?\" or "
    "\"Tell me about his projects.\""
)


# ============================================================
# TECHNOLOGY INDEX
#
# Built from resume_data.json at start-up, so "does he know X" is
# answered only from what the resume actually says.
# ============================================================

def _tech_regex(name):
    # "React" must not match inside "React Native".
    suffix = r"(?! Native)" if name == "React" else ""
    return re.compile(rf"(?<![\w.]){re.escape(name)}(?![\w]){suffix}", re.I)


def _strings(node):
    if isinstance(node, str):
        yield node
    elif isinstance(node, dict):
        for value in node.values():
            yield from _strings(value)


AREA_LABELS = {
    "frontend": "frontend work",
    "backend": "backend work",
    "mobile": "mobile development work",
    "experience": "professional work",
    "internships": "internships",
}


def _build_tech_index():

    index = {}

    for name in TECHNOLOGIES:

        rx = _tech_regex(name)

        on_resume = any(
            rx.search(text) for text in _strings(resume_data)
        )

        projects = [
            project for project in PROJECT_DETAILS
            if any(rx.search(t) for t in _strings({
                "d": PROJECT_DETAILS.get(project, ""),
                "f": PROJECT_FOLLOWUPS.get(project, {}),
            }))
        ]

        areas = [
            label for intent, label in AREA_LABELS.items()
            if any(rx.search(t) for t in _strings(resume_data.get(intent, {})))
        ]

        index[name] = {
            "on_resume": on_resume,
            "projects": projects,
            "areas": areas,
        }

    return index


TECH_INDEX = _build_tech_index()


def _join(items):
    items = list(items)
    if len(items) <= 1:
        return "".join(items)
    return ", ".join(items[:-1]) + " and " + items[-1]


def tech_answer(technologies):

    known = [t for t in technologies if TECH_INDEX[t]["on_resume"]]
    unknown = [t for t in technologies if not TECH_INDEX[t]["on_resume"]]

    sentences = []

    for name in known:

        info = TECH_INDEX[name]
        sentence = f"Yes, Shubhank has worked with {name}."

        if info["projects"]:
            names = [PROJECT_DISPLAY.get(p, p) for p in info["projects"]]
            sentence += f" He used it in {_join(names)}."

        if info["areas"]:
            sentence += f" He has also used it in his {_join(info['areas'])}."

        sentences.append(sentence)

    if unknown:
        verb = "isn't" if len(unknown) == 1 else "aren't"
        sentences.append(
            f"{_join(unknown)} {verb} listed on Shubhank's resume."
        )
        if not known:
            sentences.append(resume_data["skills"]["answer"])

    return " ".join(sentences)


# ============================================================
# FOLLOW-UP ANSWERS
# ============================================================

_SPECIFIC_PROJECT_KEYS = {
    "technologies": "specific_project_technologies",
    "features": "specific_project_features",
    "workflow": "specific_project_workflow",
}

_GENERIC_PROJECT_KEYS = {
    "mobile": "project_mobile",
    "technologies": "project_technologies",
}


def followup_answer(followup_type, previous_intent, previous_topic):
    """Returns (answer, topic) or (None, None)."""

    if previous_intent == "projects" and previous_topic in PROJECT_DETAILS:

        followups = PROJECT_FOLLOWUPS.get(previous_topic, {})
        key = _SPECIFIC_PROJECT_KEYS.get(followup_type)

        if key and followups.get(key):
            return followups[key], previous_topic

        # We don't have that level of detail for this project:
        # the project description is the most honest answer.
        if followup_type in ("features", "workflow", "details", "technologies"):
            return PROJECT_DETAILS[previous_topic], previous_topic

        return None, None

    if previous_intent == "projects":

        if followup_type == "details":
            overview = " ".join(PROJECT_DETAILS.values())
            return f"Here is an overview of Shubhank's projects. {overview}", None

        key = _GENERIC_PROJECT_KEYS.get(followup_type)
        answer = PROJECTS.get("followups", {}).get(key) if key else None
        return (answer, None) if answer else (None, None)

    followups = resume_data.get(previous_intent, {}).get("followups", {})

    key = "what_did_you_do" if followup_type == "details" else followup_type
    answer = followups.get(key)

    return (answer, previous_topic) if answer else (None, None)


# ============================================================
# SUGGESTIONS
#
# Clickable follow-up questions returned with every answer, so
# visitors always have an obvious next step.
# ============================================================

INTENT_QUESTIONS = {
    "skills": "What are his skills?",
    "experience": "Where has he worked?",
    "projects": "What projects has he built?",
    "education": "Where did he study?",
    "internships": "Tell me about his internships",
    "contact": "How can I contact him?",
    "frontend": "What are his frontend skills?",
    "backend": "Does he do backend work?",
    "mobile": "Can he build mobile apps?",
    "web_development": "Can he build websites?",
    "ai_ml": "Is he into AI and machine learning?",
    "resume": "Where can I get his resume?",
}

DEFAULT_SUGGESTIONS = [
    "What are his skills?",
    "What projects has he built?",
    "Where has he worked?",
    "How can I contact him?",
]

NEXT_SUGGESTIONS = {
    "greeting": DEFAULT_SUGGESTIONS,
    "skills": ["Does he know React?", "Can he build mobile apps?",
               "What projects has he built?"],
    "experience": ["What did he do there?", "What technologies did he use there?",
                   "Tell me about his internships"],
    "internships": ["What was his role?", "What technologies did he use there?",
                    "Where has he worked?"],
    "education": ["What are his skills?", "What projects has he built?"],
    "projects": ["Tell me about HealthStream", "Which ones are mobile apps?",
                 "What technologies did he use?"],
    "frontend": ["Does he know Vue?", "Can he build websites?"],
    "backend": ["Does he know PostgreSQL?", "What projects has he built?"],
    "mobile": ["Tell me about HealthStream", "Does he know React Native?"],
    "web_development": ["What are his frontend skills?", "How can I contact him?"],
    "ai_ml": ["What are his skills?", "What projects has he built?"],
    "resume": ["How can I contact him?", "What are his skills?"],
    "contact": ["Where can I get his resume?", "What are his skills?"],
}

PROJECT_SUGGESTIONS = [
    "What features does it have?",
    "What technologies were used?",
    "How does it work?",
]


def suggestions_for(intent, topic=None):
    if intent == "projects" and topic in PROJECT_DETAILS:
        followups = PROJECT_FOLLOWUPS.get(topic, {})
        keys = ["specific_project_features", "specific_project_technologies",
                "specific_project_workflow"]
        return [q for q, k in zip(PROJECT_SUGGESTIONS, keys) if k in followups] \
            or ["What other projects has he built?"]
    return NEXT_SUGGESTIONS.get(intent, DEFAULT_SUGGESTIONS)


# ============================================================
# DECISION ENGINE
# ============================================================

def _result(answer, intent, reason, confidence=None, topic=None,
            answered=True, suggestions=None, **extra):
    return {
        "answer": answer,
        "intent": str(intent),
        "confidence": confidence,
        "reason": reason,
        "topic": topic,
        # False when the bot could not answer: these are the
        # questions review.py shows you so the bot can learn them.
        "answered": answered,
        "suggestions": (
            suggestions if suggestions is not None
            else suggestions_for(str(intent), topic)
        ),
        **extra,
    }


# When the bot is unsure (below the accept threshold but not clearly
# off-topic), it asks "did you mean ...?" instead of guessing.
CLARIFY_MIN_SCORE = 0.28


def _decide_single(question, conversation):

    context = conversation.get_context()

    previous_intent = context.get("last_intent")
    previous_topic = context.get("last_topic")

    # --------------------------------------------------------
    # 1. SPECIFIC PROJECT
    # --------------------------------------------------------

    project = detect_project(question)

    if project and project in PROJECT_DETAILS:

        normalized = normalize_question(question)
        followup_type = detect_followup(normalized, "projects", {})
        answer, _ = followup_answer(followup_type, "projects", project)
        answer = answer or PROJECT_DETAILS[project]

        conversation.update(question, "projects", answer, project)

        return _result(
            answer, "projects", f"Project identified: {project}", 1.0,
            topic=project,
        )

    # --------------------------------------------------------
    # 2. SPECIFIC TECHNOLOGIES
    # --------------------------------------------------------

    technologies = detect_technologies(question)

    if technologies:

        answer = tech_answer(technologies)
        conversation.update(question, "skills", answer, None)

        return _result(
            answer, "skills",
            f"Technology lookup: {', '.join(technologies)}", 1.0,
            technologies=technologies,
        )

    # --------------------------------------------------------
    # 3. FOLLOW-UP ON PREVIOUS ANSWER
    # --------------------------------------------------------

    normalized = normalize_question(question)
    keywords = keyword_scores(normalized)

    followup_type = detect_followup(normalized, previous_intent, keywords)

    if followup_type:

        answer, topic = followup_answer(
            followup_type, previous_intent, previous_topic
        )

        if answer:
            conversation.update(question, previous_intent, answer, topic)

            return _result(
                answer, previous_intent,
                f"Follow-up ({followup_type}) on previous {previous_intent} answer",
                1.0, topic=topic,
            )

    # --------------------------------------------------------
    # 4. HYBRID INTENT RANKING
    # --------------------------------------------------------

    intent, confidence, details = predict_intent(question)
    confidence = round(min(confidence, 1.0), 3)

    if intent != "unknown":

        answer_data = resume_data.get(intent)
        answer = (
            answer_data["answer"] if answer_data
            else "I don't have information about that yet."
        )

        conversation.update(question, intent, answer, None)

        return _result(
            answer, intent, "Hybrid intent ranking", confidence,
            details=details,
        )

    # --------------------------------------------------------
    # 5. FACT SEARCH - no intent fits, look for a specific fact
    # --------------------------------------------------------

    fact = search_facts(question)

    if fact:

        conversation.update(question, fact["intent"], fact["answer"], fact["topic"])

        return _result(
            fact["answer"], fact["intent"],
            f"Fact search (score {fact['score']:.2f})",
            round(fact["score"], 3), topic=fact["topic"],
            details=details,
        )

    # --------------------------------------------------------
    # 6. NOT SURE -> ASK, OR OUT OF SCOPE
    # --------------------------------------------------------

    candidates = [
        r["intent"] for r in details.get("ranking", [])
        if r["intent"] in INTENT_QUESTIONS and r["score"] >= CLARIFY_MIN_SCORE
    ][:2]

    conversation.update(question, "unknown", UNKNOWN_ANSWER, None)

    if candidates:
        options = [INTENT_QUESTIONS[c] for c in candidates]
        return _result(
            "I'm not completely sure what you mean. Did you mean one of these?",
            "unknown", "Low confidence - asking to clarify", confidence,
            answered=False, suggestions=options, details=details,
        )

    return _result(
        UNKNOWN_ANSWER, "unknown", "Out of scope / low confidence",
        confidence, answered=False, suggestions=DEFAULT_SUGGESTIONS,
        details=details,
    )


# ============================================================
# MULTI-QUESTION SPLITTING
#
# "what are his skills and where did he study" -> two answers.
# Split points are "?", ";", ",", "and", "also" - but a piece only
# stands alone if it is clearly a question of its own; otherwise it is
# glued back ("does he know react and vue" stays one question).
# ============================================================

_SPLIT_RE = re.compile(r"\?|;|,|\band also\b|\balso\b|\band\b|\bplus\b")
_QUESTION_START = re.compile(
    r"^(what|where|which|who|when|how|why|do|does|did|is|are|was|"
    r"can|could|has|have|tell|show|list|give)\b"
)


def _standalone(segment):

    normalized = normalize_question(segment)
    words = normalized.split()

    if not words:
        return False

    if detect_project(segment):
        return True

    weights = keyword_scores(normalized).values()
    strongest = max(weights, default=0.0)

    if strongest >= 1.0:
        return True

    if len(words) <= 3 and strongest >= 0.5:
        return True

    # normalized text has contractions expanded ("whats" -> "what are")
    return bool(_QUESTION_START.match(normalized)) and len(words) >= 3


def split_question(question):

    # keep "lost and found" / "lost & found" in one piece
    protected = re.sub(r"(?i)lost\s*(?:and|&)\s*found", "lostandfound", question)

    pieces = [p.strip() for p in _SPLIT_RE.split(protected) if p and p.strip()]

    parts = []

    for piece in pieces:
        if parts and _standalone(piece) and _standalone(parts[-1]):
            parts.append(piece)
        elif parts:
            parts[-1] = f"{parts[-1]} and {piece}"
        else:
            parts.append(piece)

    return parts


def decide(question, conversation):

    question = (question or "").strip()

    if not question:
        return _result(
            UNKNOWN_ANSWER, "unknown", "Empty question", 0.0,
            answered=False, suggestions=DEFAULT_SUGGESTIONS,
        )

    parts = split_question(question)

    if len(parts) < 2:
        return _decide_single(question, conversation)

    saved = conversation.get_context()
    results = []
    seen = set()

    for part in parts:
        result = _decide_single(part, conversation)
        if result["answered"] and result["answer"] not in seen:
            seen.add(result["answer"])
            results.append(result)

    # "hey, where did he study" -> just answer the question
    if any(r["intent"] != "greeting" for r in results):
        results = [r for r in results if r["intent"] != "greeting"]

    if len(results) == 1:
        return results[0]

    if len(results) < 2:
        # Splitting didn't help: restore context, answer as a whole.
        conversation.update(
            saved["last_question"], saved["last_intent"],
            saved["last_answer"], saved["last_topic"],
        )
        return _decide_single(question, conversation)

    first, last = results[0], results[-1]

    return _result(
        "\n\n".join(r["answer"] for r in results),
        first["intent"],
        "Multiple questions: " + " | ".join(r["reason"] for r in results),
        min(r["confidence"] or 0 for r in results),
        topic=last.get("topic"),
        suggestions=last["suggestions"],
        parts=[r["intent"] for r in results],
    )


# ============================================================
# LOCAL TEST CHAT
#
#   python decision.py
# ============================================================

if __name__ == "__main__":

    conversation = ConversationContext()

    print("=" * 60)
    print("SHUBHANK AI - RESUME ASSISTANT  (type 'exit' to stop)")
    print("=" * 60)

    while True:

        question = input("\nYou: ").strip()

        if question.lower() in ("exit", "quit"):
            break

        if not question:
            continue

        result = decide(question, conversation)

        print(f"\nAI: {result['answer']}")
        print(
            f"\n[intent={result['intent']} "
            f"confidence={result['confidence']} "
            f"reason={result['reason']}]"
        )

        details = result.get("details")
        if details:
            print(f"[normalized: {details['normalized']}]")
            for r in details["ranking"]:
                print(
                    f"   {r['intent']:<16} score={r['score']:.2f} "
                    f"p={r['probability']:.2f} sim={r['similarity']:.2f} "
                    f"kw={r['keyword']:.1f}"
                )
