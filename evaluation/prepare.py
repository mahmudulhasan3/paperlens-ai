import hashlib
import os

from paperlens.indexing.vector_store import (
    add_chunks,
    count_chunks,
    delete_owner_chunks,
)
from paperlens.ingestion.pipeline import ingest_pdf

PDF_FOLDER = "data/golden/pdfs"
EVAL_OWNER = "eval"


# Evaluation step 1 (Setup): index the evaluation papers under a special owner, always from scratch
def main():
    delete_owner_chunks(EVAL_OWNER)

    names = []
    for name in sorted(os.listdir(PDF_FOLDER)):
        if name.lower().endswith(".pdf"):
            names.append(name)

    if len(names) == 0:
        print("No PDF found in", PDF_FOLDER)
        return

    for number in range(len(names)):
        name = names[number]
        path = os.path.join(PDF_FOLDER, name)

        with open(path, "rb") as f:
            file_hash = hashlib.sha256(f.read()).hexdigest()

        chunks = ingest_pdf(
            path, "eval_" + str(number + 1), EVAL_OWNER, file_hash, name
        )
        add_chunks(chunks)

        sections = []
        for chunk in chunks:
            if chunk["section"] not in sections:
                sections.append(chunk["section"])

        print(name, "->", len(chunks), "chunks,", len(sections), "sections")

    print("Chunks stored for the evaluation owner:", count_chunks(EVAL_OWNER))


if __name__ == "__main__":
    main()
