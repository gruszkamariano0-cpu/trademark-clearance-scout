"""Text-similarity and phonetic matching.

Uses `jellyfish`, a well-established string-similarity/phonetics library,
for Levenshtein distance and Metaphone/Soundex — this module does not
hand-roll fuzzy matching.
"""

from __future__ import annotations

import re

import jellyfish

from tmscout.models import MATCH_CLOSE_VARIANT, MATCH_EXACT, MATCH_PHONETIC

# A close-variant match requires normalized Levenshtein similarity at or
# above this threshold. Tune here if results feel too loose/strict.
CLOSE_VARIANT_THRESHOLD = 0.80

# Below this similarity, a text match is not considered meaningful even if
# a phonetic algorithm happens to agree — avoids reporting coincidental
# phonetic collisions between unrelated short words.
MIN_SIMILARITY_FOR_PHONETIC = 0.35


def normalize(text: str) -> str:
    """Lowercase, strip, and collapse whitespace/punctuation for comparison."""
    text = text.strip().lower()
    text = re.sub(r"[^a-z0-9]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def normalized_similarity(a: str, b: str) -> float:
    """Levenshtein similarity in [0.0, 1.0]; 1.0 means identical."""
    a_n, b_n = normalize(a), normalize(b)
    if not a_n and not b_n:
        return 1.0
    if not a_n or not b_n:
        return 0.0
    distance = jellyfish.levenshtein_distance(a_n, b_n)
    longest = max(len(a_n), len(b_n))
    return 1.0 - (distance / longest)


def phonetic_equal(a: str, b: str) -> bool:
    """True if either Metaphone or Soundex agree between the two strings."""
    a_n, b_n = normalize(a), normalize(b)
    if not a_n or not b_n:
        return False
    # Compare each normalized string as a whole (spaces removed) so multi
    # word marks like "Toggle Labs" still get a phonetic code.
    a_key, b_key = a_n.replace(" ", ""), b_n.replace(" ", "")
    if not a_key or not b_key:
        return False
    return jellyfish.metaphone(a_key) == jellyfish.metaphone(b_key) or jellyfish.soundex(
        a_key
    ) == jellyfish.soundex(b_key)


def classify_match(query_mark: str, candidate_mark: str) -> tuple[str, float] | None:
    """Classify how closely `candidate_mark` matches `query_mark`.

    Returns (match_type, similarity_score), or None if the candidate is not
    similar enough to be worth reporting at all.
    """
    similarity = normalized_similarity(query_mark, candidate_mark)

    if normalize(query_mark) == normalize(candidate_mark):
        return MATCH_EXACT, 1.0

    if similarity >= CLOSE_VARIANT_THRESHOLD:
        return MATCH_CLOSE_VARIANT, similarity

    if similarity >= MIN_SIMILARITY_FOR_PHONETIC and phonetic_equal(query_mark, candidate_mark):
        return MATCH_PHONETIC, similarity

    return None
