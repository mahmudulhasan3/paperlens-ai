from paperlens.verification.claim_extractor import parse_claims
from paperlens.verification.verifier import parse_verdicts


def test_claims_are_read_from_json_with_code_fences():
    reply = 'Here you go:\n```json\n[{"claim": "The model uses a CNN.", "cited": [1, 2]}]\n```'

    assert parse_claims(reply) == [{"claim": "The model uses a CNN.", "cited": [1, 2]}]


def test_broken_or_empty_claim_replies_give_no_claims():
    assert parse_claims("I cannot do this") == []
    assert parse_claims("[{broken json") == []
    assert parse_claims('[{"claim": "  ", "cited": []}, "text", 5]') == []


def test_only_whole_numbers_are_kept_as_citations():
    reply = '[{"claim": "A fact.", "cited": [1, "two", 3.5, 4]}]'

    assert parse_claims(reply)[0]["cited"] == [1, 4]


def test_supported_claim_keeps_its_evidence_and_valid_citations():
    claims = [{"claim": "A.", "cited": [1, 3]}]
    reply = '[{"id": 1, "status": "supported", "supporting": [1, 2]}]'

    verdict = parse_verdicts(reply, claims, [[1, 2, 3]])[0]

    assert verdict["status"] == "supported"
    assert verdict["supporting"] == [1, 2]
    assert verdict["valid_citations"] == [1]
    assert verdict["invalid_citations"] == [3]


def test_a_claim_without_evidence_is_not_supported():
    claims = [{"claim": "A.", "cited": [1]}]
    reply = '[{"id": 1, "status": "supported", "supporting": []}]'

    assert parse_verdicts(reply, claims, [[1]])[0]["status"] == "unsupported"


def test_evidence_that_was_never_offered_is_ignored():
    claims = [{"claim": "A.", "cited": []}]
    reply = '[{"id": 1, "status": "partially_supported", "supporting": [9]}]'

    verdict = parse_verdicts(reply, claims, [[1, 2]])[0]

    assert verdict["supporting"] == []
    assert verdict["status"] == "unsupported"


def test_unclear_replies_and_missing_claims_are_not_supported():
    claims = [{"claim": "A.", "cited": []}, {"claim": "B.", "cited": []}]
    candidates = [[1], [1]]

    for reply in [
        "not json at all",
        '[{"id": 1, "status": "maybe", "supporting": [1]}]',
    ]:
        verdicts = parse_verdicts(reply, claims, candidates)
        assert [v["status"] for v in verdicts] == ["unsupported", "unsupported"]
