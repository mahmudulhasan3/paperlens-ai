from paperlens.ingestion.chunker import group_by_section, make_chunks
from paperlens.ingestion.cleaner import fix_hyphenation_in_lines
from paperlens.ingestion.section_detector import (
    detect_sections_by_style,
    find_body_size,
    find_repeated_lines,
    is_heading_line,
)


# Test helper: numbered fake lines of one section, every line has ten words
def make_lines(section, page, first_number, word_count):
    lines = []

    for start in range(0, word_count, 10):
        words = []
        for number in range(start, min(start + 10, word_count)):
            words.append("w" + str(first_number + number))
        lines.append({"page": page, "section": section, "text": " ".join(words)})

    return lines


# Test helper: one line of a PDF with its font size and boldness
def style_line(text, size=10.0, bold=False, page=1):
    return {"page": page, "text": text, "size": size, "bold": bold}


def test_chunks_overlap_and_stay_inside_their_section():
    lines = make_lines("Introduction", 1, 0, 450) + make_lines("Methods", 2, 1000, 250)
    chunks = make_chunks(group_by_section(lines), chunk_size=200, overlap=40)

    assert [len(c["text"].split()) for c in chunks] == [200, 200, 130, 200, 90]
    assert [c["section"] for c in chunks] == ["Introduction"] * 3 + ["Methods"] * 2
    assert chunks[1]["text"].split()[:40] == chunks[0]["text"].split()[160:200]
    assert chunks[3]["page_start"] == 2


def test_very_short_section_is_joined_to_the_section_before():
    lines = (
        make_lines("A", 1, 0, 100)
        + make_lines("Tiny heading", 1, 500, 10)
        + make_lines("C", 2, 900, 100)
    )
    chunks = make_chunks(group_by_section(lines))

    assert [c["section"] for c in chunks] == ["A", "C"]


def test_hyphenated_word_is_joined_inside_a_section():
    lines = [
        {"page": 1, "section": "S", "text": "information retrie-"},
        {"page": 1, "section": "S", "text": "val works"},
    ]
    result = fix_hyphenation_in_lines(lines)

    assert len(result) == 1
    assert result[0]["text"] == "information retrieval works"


def test_hyphenated_word_is_not_joined_across_sections():
    lines = [
        {"page": 1, "section": "S", "text": "a heading-"},
        {"page": 1, "section": "T", "text": "Next heading"},
    ]
    result = fix_hyphenation_in_lines(lines)

    assert len(result) == 2
    assert result[0]["text"] == "a heading-"


def test_body_size_is_the_size_with_the_most_characters():
    lines = [
        style_line("a long paragraph of normal text " * 5, 10.0),
        style_line("Big title", 18.0),
    ]

    assert find_body_size(lines) == 10.0


def test_running_headers_are_found_but_single_words_are_not():
    lines = []
    for page in [1, 2, 3, 4]:
        lines.append(style_line("Journal of Testing 2026", page=page))
        lines.append(style_line("0", page=page))
    lines.append(style_line("Only on two pages", page=1))
    lines.append(style_line("Only on two pages", page=2))

    repeated = find_repeated_lines(lines)

    assert "Journal of Testing 2026" in repeated
    assert "0" not in repeated
    assert "Only on two pages" not in repeated


def test_headings_are_found_by_size_or_boldness():
    assert is_heading_line(style_line("Introduction", 14.0), 10.0) is True
    assert is_heading_line(style_line("Setup", 10.0, bold=True), 10.0) is True
    assert (
        is_heading_line(style_line("A normal line of body text", 10.0), 10.0) is False
    )


def test_things_that_are_not_headings():
    long_line = " ".join(["word"] * 13)

    assert is_heading_line(style_line(long_line, 14.0), 10.0) is False
    assert (
        is_heading_line(style_line("A sentence that ends here.", 14.0), 10.0) is False
    )
    assert (
        is_heading_line(style_line("Figure 3: Results of the test", 14.0), 10.0)
        is False
    )
    assert (
        is_heading_line(style_line("Table 2: Numbers", 10.0, bold=True), 10.0) is False
    )
    assert is_heading_line(style_line("400", 14.0), 10.0) is False
    assert is_heading_line(style_line("lowercase start", 14.0), 10.0) is False


def test_lines_get_the_section_of_the_heading_before_them():
    lines = [
        style_line("Some title text in the front part of the paper"),
        style_line("Introduction", 14.0),
        style_line("This is the first body line of the introduction part"),
        style_line("Methods", 14.0),
        style_line("This is the first body line of the methods part"),
    ]
    labeled = detect_sections_by_style(lines)

    assert [item["section"] for item in labeled] == [
        "Front Matter",
        "Introduction",
        "Introduction",
        "Methods",
        "Methods",
    ]


def test_a_heading_on_two_lines_becomes_one_section_name():
    lines = [
        style_line("A body line that is long enough to be the normal text"),
        style_line("Post-Rationalization A Study of", 14.0),
        style_line("Unfaithful Behavior", 14.0),
        style_line("Another body line that is long enough to be the normal text"),
    ]
    labeled = detect_sections_by_style(lines)

    assert (
        labeled[-1]["section"] == "Post-Rationalization A Study of Unfaithful Behavior"
    )


def test_running_header_does_not_become_a_section():
    lines = []
    for page in [1, 2, 3]:
        lines.append(style_line("Running Header Of Paper", 14.0, bold=True, page=page))
        lines.append(
            style_line("Body text of page number " + str(page) + " is written here")
        )
    labeled = detect_sections_by_style(lines)

    for item in labeled:
        assert item["section"] == "Front Matter"
        assert item["text"] != "Running Header Of Paper"
