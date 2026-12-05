import pytest

from paperlens.modes import router
from paperlens.modes.router import classify_intent, find_mentioned


# Test helper: a list of papers like the router gets it
def make_docs(*names):
    docs = []

    for number in range(len(names)):
        docs.append({"doc_id": "doc_" + str(number), "filename": names[number]})

    return docs


@pytest.fixture(autouse=True)
def no_llm(monkeypatch):
    # The simple rules must work without Gemini, so any call to Gemini fails the test
    def fail(prompt):
        raise AssertionError("Gemini must not be called for this message")

    monkeypatch.setattr(router, "generate_text", fail)


@pytest.mark.parametrize(
    "message, expected",
    [
        ("Summarize paper1", "summarize"),
        ("summarise this paper", "summarize"),
        ("Extract the limitations", "extract"),
        ("Compare paper1 and paper2", "compare"),
        ("please compare my papers", "compare"),
    ],
)
def test_simple_rules_choose_the_mode(message, expected):
    assert classify_intent(message) == expected


def test_a_paper_is_found_by_its_name_with_or_without_pdf():
    docs = make_docs("attention.pdf", "bert.pdf")

    assert find_mentioned("Summarize attention.pdf", docs) == [docs[0]]
    assert find_mentioned("summarize BERT please", docs) == [docs[1]]
    assert find_mentioned("summarize it", docs) == []


def test_a_short_name_inside_a_longer_name_is_not_a_second_match():
    docs = make_docs("paper1.pdf", "paper10.pdf")

    assert find_mentioned("Summarize paper10", docs) == [docs[1]]
    assert find_mentioned("Summarize paper1", docs) == [docs[0]]
    assert find_mentioned("Summarize paper10.pdf", docs) == [docs[1]]


def test_two_named_papers_are_both_found():
    docs = make_docs("paper1.pdf", "paper2.pdf", "paper3.pdf")

    assert find_mentioned("Compare paper1 and paper3", docs) == [docs[0], docs[2]]
