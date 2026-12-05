import pytest

from paperlens.generation.answer import renumber_citations
from paperlens.generation.language import detect_language, looks_like_banglish


# Test helper: fake source chunks with the details that the citations need
def make_sources(count):
    sources = []

    for number in range(1, count + 1):
        sources.append(
            {
                "text": "source " + str(number),
                "metadata": {
                    "filename": "paper.pdf",
                    "section": "S" + str(number),
                    "page_start": number,
                    "page_end": number,
                },
            }
        )

    return sources


def test_citations_are_numbered_in_order_of_first_use():
    result = renumber_citations("A [2][5]. B [3]. C [6][2].", make_sources(6))

    assert result["text"] == "A [1][2]. B [3]. C [4][1]."
    assert [c["number"] for c in result["citations"]] == [1, 2, 3, 4]
    assert [c["section"] for c in result["citations"]] == ["S2", "S5", "S3", "S6"]


def test_unknown_source_numbers_are_dropped():
    result = renumber_citations("Fact [9] and fact [1, 2].", make_sources(3))

    assert "[9]" not in result["text"]
    assert result["text"].count("[") == 2
    assert len(result["citations"]) == 2


def test_text_without_citations_stays_the_same():
    result = renumber_citations("No sources here.", make_sources(3))

    assert result["text"] == "No sources here."
    assert result["citations"] == []


def test_brackets_that_are_not_citations_stay_in_the_text():
    result = renumber_citations("The array [x] and the list [1].", make_sources(2))

    assert "[x]" in result["text"]
    assert "[1]" in result["text"]


@pytest.mark.parametrize(
    "text, expected",
    [
        ("What is citation faithfulness?", "english"),
        ("Summarize paper1", "english"),
        ("Compare my papers", "english"),
        ("Why does the model hallucinate and how can we fix it?", "english"),
        ("ei paper ta ki niye likha?", "bangla"),
        ("paper ta summarize koro", "bangla"),
        ("limitations ki ki ache?", "bangla"),
        ("RAG ki?", "bangla"),
        ("সাইটেশন ফেইথফুলনেস কী?", "bangla"),
    ],
)
def test_language_detection(text, expected):
    assert detect_language(text) == expected


def test_an_empty_text_is_not_banglish():
    assert looks_like_banglish("") is False
    assert looks_like_banglish("12345 !!!") is False
