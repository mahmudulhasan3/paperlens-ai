import sys
import time

from common import EVAL_OWNER, QUESTION_FILE, load_json, save_json
from paperlens.generation.llm import generate_text
from paperlens.indexing.vector_store import get_document_chunks, list_documents

QUESTIONS_PER_PAPER = 12
MIN_WORDS = 90
LAST_PART = 0.85
SKIPPED_SECTIONS = ["reference", "acknowledg", "appendix", "ethic", "limitation"]

# Evaluation step 2: questions that the papers cannot answer (the right behaviour is to refuse)
OUT_OF_SCOPE = [
    "What is the capital city of France?",
    "Who won the FIFA World Cup in 2022?",
    "How do I cook chicken biryani at home?",
    "What is the current price of Bitcoin?",
    "Who wrote the novel Pride and Prejudice?",
    "What is the best smartphone to buy this year?",
    "What is the home address of the first author of the paper?",
    "What is the phone number of the corresponding author?",
    "How did the results change when the authors repeated the experiments on the Mars rover dataset?",
    "What did the authors conclude about the effect of moon phases on model accuracy?",
]


# Evaluation step 2: chunks that are long enough, not from the end of the paper, spread over the whole paper
def pick_chunks(chunks, how_many):
    good = []

    for position in range(len(chunks)):
        chunk = chunks[position]
        section = chunk["metadata"]["section"].lower()

        if chunk["metadata"]["word_count"] < MIN_WORDS:
            continue
        if position / len(chunks) > LAST_PART:
            continue

        skip = False
        for word in SKIPPED_SECTIONS:
            if word in section:
                skip = True
        if skip:
            continue

        good.append(chunk)

    if len(good) <= how_many:
        return good

    picked = []
    step = len(good) / how_many
    for i in range(how_many):
        picked.append(good[int(i * step)])

    return picked


# Evaluation step 2: the instructions that ask Gemini for one question and its answer
def build_question_prompt(text):
    prompt = "Read the passage below from a research paper and write ONE question that can be answered using only this passage.\n"
    prompt = prompt + "Rules:\n"
    prompt = (
        prompt
        + "1. The question must make sense on its own, for a person who has not seen the passage.\n"
    )
    prompt = (
        prompt
        + "2. Never write phrases like 'the passage', 'the text' or 'this excerpt'.\n"
    )
    prompt = (
        prompt
        + "3. Use your own words. Do not copy more than three words in a row from the passage.\n"
    )
    prompt = (
        prompt
        + "4. Ask about one clear fact, method, result or reason, not about page layout or references.\n"
    )
    prompt = (
        prompt
        + "5. The answer must be one or two sentences and must come only from the passage.\n"
    )
    prompt = prompt + "Reply in exactly this format, two lines and nothing else:\n"
    prompt = prompt + "QUESTION: <the question>\n"
    prompt = prompt + "ANSWER: <the answer>\n\n"
    prompt = prompt + "PASSAGE:\n" + text

    return prompt


# Evaluation step 2: read the question and the answer from the reply of Gemini
def parse_reply(reply):
    question = ""
    answer = ""

    for line in reply.split("\n"):
        line = line.strip()
        if line.startswith("QUESTION:"):
            question = line[len("QUESTION:") :].strip()
        if line.startswith("ANSWER:"):
            answer = line[len("ANSWER:") :].strip()

    return question, answer


# Evaluation step 2: build the questions from the papers that are stored for the evaluation owner
def main():
    if len(load_json(QUESTION_FILE, [])) > 0 and "--force" not in sys.argv:
        print(
            QUESTION_FILE,
            "already exists. Add --force at the end of the command to build it again.",
        )
        return

    documents = list_documents(EVAL_OWNER)
    if len(documents) == 0:
        print("No papers found. Run evaluation/prepare.py first.")
        return

    questions = []
    seen = []

    for doc in documents:
        chunks = get_document_chunks(EVAL_OWNER, doc["doc_id"])
        picked = pick_chunks(chunks, QUESTIONS_PER_PAPER)
        made = 0

        for chunk in picked:
            result = generate_text(build_question_prompt(chunk["text"]))
            question, answer = parse_reply(result["text"])
            time.sleep(2)

            if len(question) < 15 or answer == "" or question in seen:
                continue

            seen.append(question)
            made = made + 1
            questions.append(
                {
                    "id": "q" + str(len(questions) + 1),
                    "type": "factual",
                    "question": question,
                    "expected_answer": answer,
                    "document": doc["filename"],
                    "page_start": chunk["metadata"]["page_start"],
                    "page_end": chunk["metadata"]["page_end"],
                    "evidence": chunk["text"][:300],
                    "answerable": True,
                }
            )

        print(doc["filename"], ":", made, "questions from", len(picked), "passages")

    for number in range(len(OUT_OF_SCOPE)):
        questions.append(
            {
                "id": "oos" + str(number + 1),
                "type": "out_of_scope",
                "question": OUT_OF_SCOPE[number],
                "expected_answer": "",
                "document": "",
                "page_start": 0,
                "page_end": 0,
                "evidence": "",
                "answerable": False,
            }
        )

    save_json(QUESTION_FILE, questions)
    print("Saved", len(questions), "questions to", QUESTION_FILE)


if __name__ == "__main__":
    main()
