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
# DECISION ENGINE
# ============================================================

def _result(answer, intent, reason, confidence=None, **extra):
    return {
        "answer": answer,
        "intent": str(intent),
        "confidence": confidence,
        "reason": reason,
        **extra,
    }


def decide(question, conversation):

    question = (question or "").strip()
    context = conversation.get_context()

    previous_intent = context.get("last_intent")
    previous_topic = context.get("last_topic")

    if not question:
        return _result(UNKNOWN_ANSWER, "unknown", "Empty question", 0.0)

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

    if intent == "unknown":
        answer = UNKNOWN_ANSWER
        reason = "Out of scope / low confidence"
    else:
        answer_data = resume_data.get(intent)
        answer = (
            answer_data["answer"] if answer_data
            else "I don't have information about that yet."
        )
        reason = "Hybrid intent ranking"

    conversation.update(question, intent, answer, None)

    return _result(
        # combined score can exceed 1 when a keyword also matched
        answer, intent, reason, round(min(confidence, 1.0), 3),
        details=details,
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
