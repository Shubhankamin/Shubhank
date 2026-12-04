"""
Review what visitors asked and teach the bot.

    python review.py              # summary + questions that need attention
    python review.py --label      # teach the bot, one question at a time
    python review.py --days 7     # only look at the last 7 days

In --label mode, each question the bot failed on (couldn't answer or
got a thumbs-down) is shown with the bot's answer. Type the number of
the right topic and the question is added to data/intents.json as a
new training example. When you finish, the model is retrained and
evaluated automatically.

If a question needs information the resume data doesn't have yet
(e.g. "where is he based?"), add the fact to data/resume_data.json
instead - fact search picks it up without retraining.
"""

import argparse
import json
import subprocess
import sys

import storage


INTENTS_FILE = "data/intents.json"


def fetch(cur, days, only_pending):

    where = ["question <> ''", "created_at > now() - make_interval(days => %s)"]

    if only_pending:
        where.append("reviewed = FALSE")
        where.append("(answered = FALSE OR feedback = -1)")

    cur.execute(
        f"""
        SELECT id, created_at, question, answer, intent, reason, answered, feedback
        FROM chatbot_messages
        WHERE {' AND '.join(where)}
        ORDER BY created_at DESC
        """,
        (days,),
    )
    return cur.fetchall()


def summary(cur, days):

    cur.execute(
        """
        SELECT count(*),
               count(*) FILTER (WHERE answered),
               count(*) FILTER (WHERE feedback = 1),
               count(*) FILTER (WHERE feedback = -1),
               count(DISTINCT session_id)
        FROM chatbot_messages
        WHERE question <> '' AND created_at > now() - make_interval(days => %s)
        """,
        (days,),
    )
    total, answered, up, down, sessions = cur.fetchone()

    print("=" * 60)
    print(f"LAST {days} DAYS")
    print("=" * 60)
    print(f"Conversations : {sessions}")
    print(f"Questions     : {total}")
    if total:
        print(f"Answered      : {answered} ({answered / total:.0%})")
    print(f"Feedback      : {up} helpful / {down} not helpful")

    cur.execute(
        """
        SELECT intent, count(*) FROM chatbot_messages
        WHERE question <> '' AND created_at > now() - make_interval(days => %s)
        GROUP BY intent ORDER BY count(*) DESC
        """,
        (days,),
    )
    rows = cur.fetchall()
    if rows:
        print("\nMost asked topics:")
        for intent, count in rows:
            print(f"  {count:>4}  {intent}")


def show_pending(rows):

    print(f"\nNEEDS ATTENTION ({len(rows)})")
    print("-" * 60)

    # group identical questions so repeated ones stand out
    counts = {}
    for row in rows:
        key = row[2].strip().lower()
        counts.setdefault(key, [0, row])
        counts[key][0] += 1

    for key, (count, row) in sorted(counts.items(), key=lambda kv: -kv[1][0]):
        flag = "thumbs-down" if row[7] == -1 else "unanswered"
        print(f"  {count:>3}x  [{flag}] {row[2]}")

    if rows:
        print("\nRun  python review.py --label  to teach the bot these.")


def label(conn, cur, rows):

    with open(INTENTS_FILE, encoding="utf-8") as f:
        data = json.load(f)

    tags = [i["tag"] for i in data["intents"]]
    by_tag = {i["tag"]: i for i in data["intents"]}

    print("\nTopics:")
    for n, tag in enumerate(tags, 1):
        print(f"  {n:>2}. {tag}")
    print("\n  number = teach   s = skip   x = ignore (junk / needs new resume info)"
          "   q = quit\n")

    added = 0
    seen = set()

    for row in rows:

        message_id, _, question, answer, intent, _, _, feedback = row

        key = question.strip().lower()
        if key in seen:
            mark_reviewed(cur, message_id)
            continue
        seen.add(key)

        print("-" * 60)
        print(f"Q: {question}")
        print(f"Bot ({intent}{', thumbs-down' if feedback == -1 else ''}): "
              f"{(answer or '')[:160]}")

        choice = input("Topic> ").strip().lower()

        if choice == "q":
            break
        if choice == "s" or choice == "":
            continue
        if choice == "x":
            mark_reviewed(cur, message_id)
            continue

        if not choice.isdigit() or not 1 <= int(choice) <= len(tags):
            print("  (not a valid choice, skipped)")
            continue

        tag = tags[int(choice) - 1]
        patterns = by_tag[tag]["patterns"]

        if question not in patterns:
            patterns.append(question)
            added += 1
            print(f"  + added to '{tag}'")

        mark_reviewed(cur, message_id)

    conn.commit()

    if added:
        with open(INTENTS_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
            f.write("\n")

        print(f"\n{added} new example(s) saved. Retraining...\n")
        subprocess.run([sys.executable, "train.py"], check=True)
        subprocess.run([sys.executable, "evaluate.py"], check=True)
        print("\nDone. Commit data/intents.json and model/intent_model.pkl "
              "and push to deploy what the bot learned.")
    else:
        print("\nNothing new to train on.")


def mark_reviewed(cur, message_id):
    cur.execute(
        "UPDATE chatbot_messages SET reviewed = TRUE WHERE id = %s",
        (message_id,),
    )


def main():

    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--label", action="store_true", help="teach the bot interactively")
    parser.add_argument("--days", type=int, default=30, help="how far back to look")
    args = parser.parse_args()

    if not storage.DATABASE_URL:
        sys.exit("DATABASE_URL is not set (put it in ai-model/.env).")
    if storage.psycopg2 is None:
        sys.exit("psycopg2 is not installed: pip install -r requirements.txt")

    conn = storage.connect()
    storage._ensure_table(conn)
    cur = conn.cursor()

    pending = fetch(cur, args.days, only_pending=True)

    if args.label:
        label(conn, cur, pending)
    else:
        summary(cur, args.days)
        show_pending(pending)

    conn.close()


if __name__ == "__main__":
    main()
