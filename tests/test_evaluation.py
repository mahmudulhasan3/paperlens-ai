from evaluation.common import first_relevant_rank, is_relevant, parse_json_object
from evaluation.report import average, percent, retrieval_rows

ITEM = {
    "id": "q1",
    "answerable": True,
    "document": "a.pdf",
    "page_start": 4,
    "page_end": 5,
}


# Test helper: a search result that points to a file and to pages
def hit(filename, page_start, page_end):
    return {
        "metadata": {
            "filename": filename,
            "page_start": page_start,
            "page_end": page_end,
        }
    }


def test_a_chunk_is_right_when_it_touches_the_evidence_pages_of_the_same_paper():
    assert is_relevant(ITEM, "a.pdf", 5, 6) is True
    assert is_relevant(ITEM, "a.pdf", 3, 4) is True
    assert is_relevant(ITEM, "a.pdf", 6, 7) is False
    assert is_relevant(ITEM, "a.pdf", 1, 3) is False
    assert is_relevant(ITEM, "b.pdf", 4, 5) is False


def test_a_question_without_an_answer_has_no_right_chunk():
    item = {
        "id": "oos1",
        "answerable": False,
        "document": "",
        "page_start": 0,
        "page_end": 0,
    }

    assert is_relevant(item, "a.pdf", 1, 2) is False


def test_rank_of_the_first_right_chunk():
    hits = [hit("b.pdf", 4, 5), hit("a.pdf", 1, 2), hit("a.pdf", 5, 5)]

    assert first_relevant_rank(ITEM, hits) == 3
    assert first_relevant_rank(ITEM, hits[:2]) == 0
    assert first_relevant_rank(ITEM, []) == 0


def test_json_is_read_from_a_reply_with_extra_words():
    assert parse_json_object(
        'Sure!\n```json\n{"verdict": "correct", "reason": "ok"}\n```'
    ) == {"verdict": "correct", "reason": "ok"}
    assert parse_json_object("no json here") is None
    assert parse_json_object("{broken") is None
    assert parse_json_object("[1, 2]") is None


def test_percent_and_average_handle_empty_lists():
    assert percent(1, 4) == "25% (1/4)"
    assert percent(0, 0) == "n/a"
    assert average([1, 2, 3]) == "2.0"
    assert average([]) == "n/a"


def test_retrieval_table_counts_hits_and_mrr():
    items = [
        {"dense_rank": 1, "hybrid_rank": 1},
        {"dense_rank": 0, "hybrid_rank": 2},
        {"dense_rank": 6, "hybrid_rank": 5},
        {"dense_rank": 2, "hybrid_rank": 0},
    ]
    dense, hybrid = retrieval_rows(items)

    assert dense == "| Dense search only (baseline) | 25% (1/4) | 50% (2/4) | 0.417 |"
    assert hybrid == "| Hybrid search (PaperLens-AI) | 25% (1/4) | 75% (3/4) | 0.425 |"
