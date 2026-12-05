import time

from common import (
    EVAL_OWNER,
    QUESTION_FILE,
    RAW_FILE,
    first_relevant_rank,
    load_json,
    save_json,
)
from paperlens.generation.answer import answer_baseline
from paperlens.generation.verified_answer import answer_verified
from paperlens.indexing.bm25_index import build_bm25_index
from paperlens.indexing.vector_store import search
from paperlens.retrieval.hybrid import hybrid_search

PAUSE_SECONDS = 3


# Evaluation step 3: keep only the file name and the pages of the citations
def short_citations(citations):
    result = []

    for citation in citations:
        result.append(
            {
                "filename": citation["filename"],
                "page_start": citation["page_start"],
                "page_end": citation["page_end"],
            }
        )

    return result


# Evaluation step 3: run the baseline (dense search + Gemini, no verification) and keep what is needed
def run_baseline(question):
    try:
        result = answer_baseline(question, EVAL_OWNER, top_k=5)
    except Exception as error:
        return {"error": str(error)[:200]}

    return {
        "answer": result["answer"],
        "abstained": result["abstained"],
        "citations": short_citations(result["citations"]),
        "tokens": result["prompt_tokens"] + result["output_tokens"],
        "latency": result["latency"],
    }


# Evaluation step 3: run PaperLens-AI (hybrid search + Gemini + claim verification) and keep what is needed
def run_paperlens(question):
    try:
        result = answer_verified(question, EVAL_OWNER, top_k=5)
    except Exception as error:
        return {"error": str(error)[:200]}

    return {
        "answer": result["answer"],
        "abstained": result["abstained"],
        "removed_claims": result["removed_claims"],
        "citations": short_citations(result["citations"]),
        "tokens": result["total_tokens"],
        "latency": result["total_latency"],
    }


# Evaluation step 3: an answer that failed with an error must be run again
def has_error(entry):
    return "error" in entry.get("baseline", {}) or "error" in entry.get("paperlens", {})


# Evaluation step 3: run every question through both systems, and save after every question (it can be continued)
def main():
    questions = load_json(QUESTION_FILE, [])
    if len(questions) == 0:
        print("No questions found. Run evaluation/make_questions.py first.")
        return

    raw = load_json(RAW_FILE, [])
    kept = []
    done = []
    for entry in raw:
        if not has_error(entry):
            kept.append(entry)
            done.append(entry["id"])
    raw = kept

    bm25_index = build_bm25_index(EVAL_OWNER)

    for number in range(len(questions)):
        item = questions[number]
        if item["id"] in done:
            continue

        entry = {
            "id": item["id"],
            "answerable": item["answerable"],
            "document": item["document"],
            "page_start": item["page_start"],
            "page_end": item["page_end"],
        }

        # Retrieval only, no LLM: where does the first right chunk appear in the first ten results?
        if item["answerable"]:
            try:
                entry["dense_rank"] = first_relevant_rank(
                    item, search(item["question"], EVAL_OWNER, top_k=10)
                )
                entry["hybrid_rank"] = first_relevant_rank(
                    item,
                    hybrid_search(item["question"], bm25_index, EVAL_OWNER, top_k=10),
                )
            except Exception as error:
                print("retrieval error:", str(error)[:100])

        entry["baseline"] = run_baseline(item["question"])
        time.sleep(PAUSE_SECONDS)
        entry["paperlens"] = run_paperlens(item["question"])
        time.sleep(PAUSE_SECONDS)

        raw.append(entry)
        save_json(RAW_FILE, raw)

        failed = ""
        if has_error(entry):
            failed = "  (an error happened, run this script again to repeat it)"
        print(str(number + 1) + "/" + str(len(questions)), item["id"], "done" + failed)

    print("Finished. Saved to", RAW_FILE)


if __name__ == "__main__":
    main()
