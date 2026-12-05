import random

from common import (
    HUMAN_FILE,
    HUMAN_SUMMARY_FILE,
    JUDGED_FILE,
    QUESTION_FILE,
    RAW_FILE,
    load_json,
    save_json,
)

SAMPLE_SIZE = 10
LETTERS = {"c": "correct", "p": "partial", "i": "incorrect", "r": "refused"}


# Human check step: choose the questions to check, answers that were not refused first, always the same ones
def choose_ids(raw, judged):
    answered = []
    refused = []

    for entry in raw:
        if not entry["answerable"]:
            continue

        verdict = judged.get(entry["id"], {}).get("paperlens", {}).get("verdict")
        if verdict in ["correct", "partial", "incorrect"]:
            answered.append(entry["id"])
        elif verdict == "refused":
            refused.append(entry["id"])

    generator = random.Random(42)
    generator.shuffle(answered)
    generator.shuffle(refused)

    return (answered + refused)[:SAMPLE_SIZE]


# Human check step: ask a question until the answer is one of the allowed answers
def ask(text, allowed):
    while True:
        value = input(text).strip().lower()
        if value in allowed:
            return value
        print("Please type one of:", ", ".join(allowed))


# Human check step: how much the judge and the human agree
def summarize(human, judged):
    checked = 0
    questions_ok = 0
    agree = 0
    agree_binary = 0

    for item_id in human:
        verdict = judged.get(item_id, {}).get("paperlens", {}).get("verdict")
        if verdict is None:
            continue

        checked = checked + 1
        if human[item_id]["question_ok"]:
            questions_ok = questions_ok + 1
        if human[item_id]["verdict"] == verdict:
            agree = agree + 1
        if (human[item_id]["verdict"] == "correct") == (verdict == "correct"):
            agree_binary = agree_binary + 1

    return {
        "checked": checked,
        "questions_ok": questions_ok,
        "agree": agree,
        "agree_binary": agree_binary,
    }


# Human check step: show the answers one by one, you give your own verdict, and the judge is compared with you
def main():
    questions = {}
    for item in load_json(QUESTION_FILE, []):
        questions[item["id"]] = item

    raw = load_json(RAW_FILE, [])
    judged = load_json(JUDGED_FILE, {})
    human = load_json(HUMAN_FILE, {})
    by_id = {}
    for entry in raw:
        by_id[entry["id"]] = entry

    ids = choose_ids(raw, judged)
    if len(ids) == 0:
        print("Nothing to check. Run evaluation/judge.py first.")
        return

    for number in range(len(ids)):
        item_id = ids[number]
        if item_id in human:
            continue

        item = questions[item_id]
        answer = by_id[item_id]["paperlens"].get("answer", "")

        print("\n" + "=" * 70)
        print(
            "Check "
            + str(number + 1)
            + " of "
            + str(len(ids))
            + "   ("
            + item["document"]
            + ", pages "
            + str(item["page_start"])
            + "-"
            + str(item["page_end"])
            + ")"
        )
        print("=" * 70)
        print("QUESTION:", item["question"])
        print("REFERENCE ANSWER:", item["expected_answer"])
        print("EVIDENCE FROM THE PAPER:", item["evidence"])
        print("-" * 70)
        print("ANSWER OF PAPERLENS-AI:", answer[:1200])
        print("-" * 70)

        first = ask(
            "Is the reference answer right, according to the evidence? (y/n, q to stop): ",
            ["y", "n", "q"],
        )
        if first == "q":
            break

        second = ask(
            "Your verdict for the answer: c = correct, p = partial, i = incorrect, r = refused (q to stop): ",
            ["c", "p", "i", "r", "q"],
        )
        if second == "q":
            break

        human[item_id] = {"question_ok": first == "y", "verdict": LETTERS[second]}
        save_json(HUMAN_FILE, human)

    summary = summarize(human, judged)
    save_json(HUMAN_SUMMARY_FILE, summary)
    print(
        "\nChecked so far:",
        summary["checked"],
        "| judge agrees with you:",
        summary["agree"],
        "| agree on correct vs not correct:",
        summary["agree_binary"],
    )
    print("Saved to", HUMAN_SUMMARY_FILE)


if __name__ == "__main__":
    main()
