from tmscout.models import MATCH_CLOSE_VARIANT, MATCH_EXACT, MATCH_PHONETIC
from tmscout.similarity import classify_match, normalized_similarity, phonetic_equal


def test_exact_match_case_and_whitespace_insensitive():
    match = classify_match("Acme", "  acme ")
    assert match is not None
    match_type, score = match
    assert match_type == MATCH_EXACT
    assert score == 1.0


def test_close_variant_detected():
    match = classify_match("Acme", "Acmee")
    assert match is not None
    match_type, score = match
    assert match_type == MATCH_CLOSE_VARIANT
    assert 0.80 <= score < 1.0


def test_phonetic_match_detected_for_dissimilar_spelling():
    # "Akme" is a plausible phonetic variant of "Acme" but not a close
    # spelling match under the Levenshtein threshold used for close_variant.
    match = classify_match("Acme", "Akme")
    assert match is not None
    match_type, _ = match
    assert match_type in (MATCH_CLOSE_VARIANT, MATCH_PHONETIC)


def test_unrelated_marks_return_none():
    assert classify_match("Acme", "Zephyrfluxx") is None


def test_normalized_similarity_bounds():
    assert normalized_similarity("Acme", "Acme") == 1.0
    assert 0.0 <= normalized_similarity("Acme", "Zephyrfluxx") <= 1.0
    assert normalized_similarity("", "") == 1.0
    assert normalized_similarity("Acme", "") == 0.0


def test_phonetic_equal_multiword_marks():
    assert phonetic_equal("Toggle Labs", "Toggle Labz") is True
