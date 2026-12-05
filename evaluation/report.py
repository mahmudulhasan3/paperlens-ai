from common import (
    QUESTION_FILE,
    RAW_FILE,
    JUDGED_FILE,
    HUMAN_SUMMARY_FILE,
    REPORT_FILE,
    is_relevant,
    load_json,
)

SYSTEMS = [("baseline", "Baseline RAG"), ("paperlens", "PaperLens-AI")]


# Report helper: "62% (23/37)", or "n/a" when there is nothing to count
def percent(count, total):
    if total == 0:
        return "n/a"

    return str(round(100 * count / total)) + "% (" + str(count) + "/" + str(total) + ")"


# Report helper: an average with two decimals, or "n/a"
def average(values):
    if len(values) == 0:
        return "n/a"

    return str(round(sum(values) / len(values), 2))


# Report step 1: Hit@1, Hit@5 and MRR of the dense search and of the hybrid search (no LLM involved)
def retrieval_rows(answerable):
    rows = []

    for key, label in [
        ("dense_rank", "Dense search only (baseline)"),
        ("hybrid_rank", "Hybrid search (PaperLens-AI)"),
    ]:
        hit1 = 0
        hit5 = 0
        reciprocal = 0.0
        total = 0

        for item in answerable:
            if key not in item:
                continue

            total = total + 1
            rank = item[key]
            if rank == 1:
                hit1 = hit1 + 1
            if rank >= 1 and rank <= 5:
                hit5 = hit5 + 1
            if rank > 0:
                reciprocal = reciprocal + 1 / rank

        mrr = "n/a"
        if total > 0:
            mrr = str(round(reciprocal / total, 3))

        rows.append(
            "| "
            + label
            + " | "
            + percent(hit1, total)
            + " | "
            + percent(hit5, total)
            + " | "
            + mrr
            + " |"
        )

    return rows


# Report step 2: how many answers are correct, partly correct, wrong or refused, for questions that the papers can answer
def verdict_rows(answerable, judged):
    rows = []

    for key, label in SYSTEMS:
        counts = {
            "correct": 0,
            "partial": 0,
            "incorrect": 0,
            "refused": 0,
            "unclear": 0,
        }
        total = 0

        for item in answerable:
            verdict = judged.get(item["id"], {}).get(key, {}).get("verdict")
            if verdict is None:
                continue

            total = total + 1
            if verdict not in counts:
                verdict = "unclear"
            counts[verdict] = counts[verdict] + 1

        answered = counts["correct"] + counts["partial"] + counts["incorrect"]
        rows.append(
            "| "
            + label
            + " | "
            + percent(counts["correct"], total)
            + " | "
            + percent(counts["partial"], total)
            + " | "
            + percent(counts["incorrect"], total)
            + " | "
            + percent(counts["refused"], total)
            + " | "
            + percent(counts["incorrect"], answered)
            + " |"
        )

    return rows


# Report step 3: for questions that the papers cannot answer, the right behaviour is to refuse
def out_of_scope_rows(unanswerable, judged):
    rows = []

    for key, label in SYSTEMS:
        refused = 0
        total = 0

        for item in unanswerable:
            verdict = judged.get(item["id"], {}).get(key, {}).get("verdict")
            if verdict is None:
                continue

            total = total + 1
            if verdict == "refused":
                refused = refused + 1

        rows.append(
            "| "
            + label
            + " | "
            + percent(refused, total)
            + " | "
            + percent(total - refused, total)
            + " |"
        )

    return rows


# Report step 4: do the citations point to the right paper and pages (only for answers that are not refused)
def citation_rows(answerable, judged):
    rows = []

    for key, label in SYSTEMS:
        precisions = []
        with_right = 0
        total = 0

        for item in answerable:
            verdict = judged.get(item["id"], {}).get(key, {}).get("verdict")
            citations = item.get(key, {}).get("citations", [])
            if verdict is None or verdict == "refused" or len(citations) == 0:
                continue

            right = 0
            for citation in citations:
                if is_relevant(
                    item,
                    citation["filename"],
                    citation["page_start"],
                    citation["page_end"],
                ):
                    right = right + 1

            total = total + 1
            precisions.append(right / len(citations))
            if right > 0:
                with_right = with_right + 1

        rows.append(
            "| "
            + label
            + " | "
            + average(precisions)
            + " | "
            + percent(with_right, total)
            + " |"
        )

    return rows


# Report step 5: the cost of every system, seconds and tokens per question
def cost_rows(raw):
    rows = []

    for key, label in SYSTEMS:
        latencies = []
        tokens = []

        for item in raw:
            result = item.get(key, {})
            if "latency" in result:
                latencies.append(result["latency"])
                tokens.append(result["tokens"])

        rows.append(
            "| " + label + " | " + average(latencies) + " | " + average(tokens) + " |"
        )

    return rows


# Report step 6: what the claim verification did inside PaperLens-AI
def verification_line(raw):
    removed = []
    for item in raw:
        result = item.get("paperlens", {})
        if "removed_claims" in result and not result.get("abstained", False):
            removed.append(result["removed_claims"])

    return (
        "Average number of statements removed by the verification, per answered question: "
        + average(removed)
    )


# Report: build the whole report as text
def build_report():
    questions = load_json(QUESTION_FILE, [])
    raw = load_json(RAW_FILE, [])
    judged = load_json(JUDGED_FILE, {})
    human = load_json(HUMAN_SUMMARY_FILE, None)

    answerable = []
    unanswerable = []
    for item in raw:
        if item["answerable"]:
            answerable.append(item)
        else:
            unanswerable.append(item)

    lines = []
    lines.append("# Evaluation results")
    lines.append("")
    lines.append(
        "Questions: "
        + str(len(questions))
        + " in total, "
        + str(len(answerable))
        + " that the papers can answer and "
        + str(len(unanswerable))
        + " that they cannot. Papers: 3. Both systems use the same papers, the same database and the same Gemini model."
    )
    lines.append("")
    lines.append("## 1. Retrieval (is the right page among the first results?)")
    lines.append("")
    lines.append("| Search | Hit@1 | Hit@5 | MRR |")
    lines.append("|---|---|---|---|")
    lines = lines + retrieval_rows(answerable)
    lines.append("")
    lines.append("## 2. Answers to questions that the papers can answer")
    lines.append("")
    lines.append(
        "| System | Correct | Partly correct | Wrong | Refused | Wrong among answered |"
    )
    lines.append("|---|---|---|---|---|---|")
    lines = lines + verdict_rows(answerable, judged)
    lines.append("")
    lines.append(
        "## 3. Questions that the papers cannot answer (refusing is the right behaviour)"
    )
    lines.append("")
    lines.append("| System | Refused (good) | Answered anyway (bad) |")
    lines.append("|---|---|---|")
    lines = lines + out_of_scope_rows(unanswerable, judged)
    lines.append("")
    lines.append("## 4. Citations (right paper and right pages)")
    lines.append("")
    lines.append(
        "| System | Average precision | Answers with at least one right citation |"
    )
    lines.append("|---|---|---|")
    lines = lines + citation_rows(answerable, judged)
    lines.append("")
    lines.append("## 5. Cost per question")
    lines.append("")
    lines.append("| System | Average seconds | Average tokens |")
    lines.append("|---|---|---|")
    lines = lines + cost_rows(raw)
    lines.append("")
    lines.append(verification_line(raw))
    lines.append("")

    if human is not None:
        lines.append("## 6. Hand check of the automatic judge")
        lines.append("")
        lines.append(
            "Checked by hand: " + str(human["checked"]) + " answers of PaperLens-AI."
        )
        lines.append("")
        lines.append(
            "- Questions whose reference answer was right: "
            + percent(human["questions_ok"], human["checked"])
        )
        lines.append(
            "- Judge agrees with the human verdict: "
            + percent(human["agree"], human["checked"])
        )
        lines.append(
            "- Judge and human agree on correct vs not correct: "
            + percent(human["agree_binary"], human["checked"])
        )
        lines.append("")

    lines.append("## How to read this")
    lines.append("")
    lines.append(
        "- The questions were written by an LLM from passages of the papers and the answers were graded by an LLM. "
        "Both steps can make mistakes, and generated questions tend to share words with their passage, which can make retrieval look easier than it is."
    )
    lines.append(
        "- The numbers come from a small set of questions, so a difference of a few percent is not meaningful."
    )

    return "\n".join(lines)


if __name__ == "__main__":
    text = build_report()
    print(text)

    with open(REPORT_FILE, "w", encoding="utf-8") as f:
        f.write(text + "\n")

    print("\nSaved to", REPORT_FILE)
