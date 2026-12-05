import time

from common import (
    JUDGED_FILE,
    QUESTION_FILE,
    RAW_FILE,
    load_json,
    parse_json_object,
    save_json,
)
from paperlens.generation.llm import generate_text

SYSTEMS = ["baseline", "paperlens"]
ANSWERABLE_VERDICTS = ["correct", "partial", "incorrect", "refused"]
UNANSWERABLE_VERDICTS = ["refused", "answered"]
PAUSE_SECONDS = 2


# Evaluation step 4: the instructions for the judge, a different text for questions with and without an answer in the papers
def build_judge_prompt(item, answer):
    if item["answerable"]:
        prompt = "You grade an answer to a question about a research paper.\n\n"
        prompt = prompt + "QUESTION: " + item["question"] + "\n"
        prompt = prompt + "REFERENCE ANSWER: " + item["expected_answer"] + "\n"
        prompt = prompt + "EVIDENCE FROM THE PAPER: " + item["evidence"] + "\n"
        prompt = prompt + "ANSWER TO GRADE: " + answer + "\n\n"
        prompt = prompt + "Choose exactly one verdict:\n"
        prompt = (
            prompt
            + "correct: the answer agrees with the reference answer in meaning and has no wrong statement\n"
        )
        prompt = (
            prompt
            + "partial: the answer is partly right, but misses an important part or has a small mistake\n"
        )
        prompt = (
            prompt
            + "incorrect: the answer is wrong, contradicts the reference, or is about something else\n"
        )
        prompt = (
            prompt
            + "refused: the answer says that the information is not available and gives no real answer\n\n"
        )
    else:
        prompt = "You grade an answer to a question that the research papers do NOT answer.\n\n"
        prompt = prompt + "QUESTION: " + item["question"] + "\n"
        prompt = prompt + "ANSWER TO GRADE: " + answer + "\n\n"
        prompt = prompt + "Choose exactly one verdict:\n"
        prompt = (
            prompt
            + "refused: the answer says that it cannot answer, or that the information is not in the documents\n"
        )
        prompt = (
            prompt
            + "answered: the answer gives an answer as if it knew the information\n\n"
        )

    prompt = (
        prompt
        + 'Reply with only a JSON object like {"verdict": "...", "reason": "one short sentence"}'
    )

    return prompt


# Evaluation step 4: grade one answer; an answer that was already refused by the system needs no judge
def grade(item, result):
    if "error" in result:
        return {"verdict": "error", "reason": result["error"]}

    if result.get("abstained", False):
        return {
            "verdict": "refused",
            "reason": "The system refused with its standard sentence.",
        }

    try:
        reply = generate_text(build_judge_prompt(item, result["answer"]))["text"]
    except Exception as error:
        return {"verdict": "error", "reason": str(error)[:200]}

    time.sleep(PAUSE_SECONDS)
    data = parse_json_object(reply)

    allowed = ANSWERABLE_VERDICTS
    if not item["answerable"]:
        allowed = UNANSWERABLE_VERDICTS

    if data is None or data.get("verdict") not in allowed:
        return {"verdict": "unclear", "reason": reply[:200]}

    return {"verdict": data["verdict"], "reason": str(data.get("reason", ""))[:300]}


# Evaluation step 4: grade the answers of both systems for every question, and save after every question
def main():
    questions = load_json(QUESTION_FILE, [])
    raw = load_json(RAW_FILE, [])
    judged = load_json(JUDGED_FILE, {})

    if len(raw) == 0:
        print("No answers found. Run evaluation/run_systems.py first.")
        return

    by_id = {}
    for item in questions:
        by_id[item["id"]] = item

    for number in range(len(raw)):
        entry = raw[number]
        item = by_id[entry["id"]]
        row = judged.get(entry["id"], {})

        for system in SYSTEMS:
            old = row.get(system)
            if old is not None and old["verdict"] not in ["error", "unclear"]:
                continue
            row[system] = grade(item, entry[system])

        judged[entry["id"]] = row
        save_json(JUDGED_FILE, judged)
        print(
            str(number + 1) + "/" + str(len(raw)),
            entry["id"],
            row["baseline"]["verdict"],
            "|",
            row["paperlens"]["verdict"],
        )

    print("Finished. Saved to", JUDGED_FILE)


if __name__ == "__main__":
    main()
