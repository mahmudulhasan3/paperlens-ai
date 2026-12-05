import json
import os

QUESTION_FILE = "data/golden/questions.json"
RAW_FILE = "evaluation/results_raw.json"
JUDGED_FILE = "evaluation/results_judged.json"
HUMAN_FILE = "evaluation/human_check.json"
HUMAN_SUMMARY_FILE = "evaluation/human_summary.json"
REPORT_FILE = "evaluation/results.md"
EVAL_OWNER = "eval"


# Evaluation helper: read a JSON file, or return the default value when the file does not exist
def load_json(path, default):
    if not os.path.exists(path):
        return default

    with open(path, encoding="utf-8") as f:
        return json.load(f)


# Evaluation helper: write a JSON file
def save_json(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


# Evaluation helper: a chunk or citation is right if it is in the right paper and its pages touch the evidence pages
def is_relevant(item, filename, page_start, page_end):
    if not item["answerable"]:
        return False
    if filename != item["document"]:
        return False
    if page_end < item["page_start"]:
        return False
    if page_start > item["page_end"]:
        return False

    return True


# Evaluation helper: the rank (1, 2, 3, ...) of the first right chunk in a list of hits, or 0 if there is none
def first_relevant_rank(item, hits):
    for i in range(len(hits)):
        meta = hits[i]["metadata"]
        if is_relevant(item, meta["filename"], meta["page_start"], meta["page_end"]):
            return i + 1

    return 0


# Evaluation helper: read the first JSON object from a reply, even if it has extra words or code fences around it
def parse_json_object(text):
    start = text.find("{")
    end = text.rfind("}")

    if start == -1 or end == -1:
        return None

    try:
        data = json.loads(text[start:end + 1])
    except ValueError:
        return None

    if isinstance(data, dict):
        return data

    return None