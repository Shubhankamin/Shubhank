"""
Accuracy check for the resume chatbot.

Runs every question in data/eval_questions.json through the real
decision engine (the same code path /chat uses) and reports what
went wrong.

    python evaluate.py          # summary + failures
    python evaluate.py -v       # also print every passing question
"""

import json
import sys

from conversation import ConversationContext
from decision import decide


VERBOSE = "-v" in sys.argv


def check(case, result, conversation):

    problems = []

    if result["intent"] != case["intent"]:
        problems.append(
            f"intent={result['intent']!r} expected {case['intent']!r}"
        )

    if "topic" in case:
        topic = conversation.get_context().get("last_topic")
        if topic != case["topic"]:
            problems.append(f"topic={topic!r} expected {case['topic']!r}")

    if "contains" in case:
        if case["contains"].lower() not in result["answer"].lower():
            problems.append(f"answer missing {case['contains']!r}")

    return problems


def report(label, case, result, problems):

    if problems:
        print(f"  FAIL [{label}] {case['q']!r}")
        for p in problems:
            print(f"         - {p}")
        print(f"         reason: {result.get('reason')}")
    elif VERBOSE:
        print(f"  ok   [{label}] {case['q']!r} -> {result['intent']}")


def main():

    with open("data/eval_questions.json", encoding="utf-8") as f:
        data = json.load(f)

    passed = total = 0

    # Single questions: each one gets a fresh conversation.
    single_pass = 0
    for case in data["single"]:
        conversation = ConversationContext()
        result = decide(case["q"], conversation)
        problems = check(case, result, conversation)
        report("single", case, result, problems)
        single_pass += not problems

    # Multi-turn conversations: context carries between turns.
    turn_pass = turn_total = 0
    for i, convo in enumerate(data["conversations"], 1):
        conversation = ConversationContext()
        for case in convo:
            result = decide(case["q"], conversation)
            problems = check(case, result, conversation)
            report(f"conv {i}", case, result, problems)
            turn_pass += not problems
            turn_total += 1

    n_single = len(data["single"])
    passed = single_pass + turn_pass
    total = n_single + turn_total

    print()
    print(f"Single questions : {single_pass}/{n_single} "
          f"({single_pass / n_single:.1%})")
    print(f"Conversation turns: {turn_pass}/{turn_total} "
          f"({turn_pass / turn_total:.1%})")
    print(f"OVERALL          : {passed}/{total} ({passed / total:.1%})")


if __name__ == "__main__":
    main()
