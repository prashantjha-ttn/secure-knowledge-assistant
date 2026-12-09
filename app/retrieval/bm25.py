"""Okapi BM25 over a small authorized candidate set."""

import math
import re
from collections import Counter

_TOKEN = re.compile(r"[a-z0-9]+")
_K1 = 1.5
_B = 0.75


def bm25_scores(query: str, documents: list[str]) -> list[float]:
    """Return a BM25 score for each document against the query."""
    if not documents:
        return []
    query_tokens = _tokenize(query)
    if not query_tokens:
        return [0.0] * len(documents)
    tokenized = [_tokenize(document) for document in documents]
    document_frequencies = Counter()
    for tokens in tokenized:
        document_frequencies.update(set(tokens))
    average_length = sum(len(tokens) for tokens in tokenized) / len(tokenized)
    document_count = len(tokenized)
    scores: list[float] = []
    for tokens in tokenized:
        counts = Counter(tokens)
        length = len(tokens) or 1
        score = 0.0
        for term in query_tokens:
            frequency = counts.get(term, 0)
            if frequency == 0:
                continue
            document_frequency = document_frequencies[term]
            idf = math.log(
                1 + (document_count - document_frequency + 0.5) / (document_frequency + 0.5)
            )
            denominator = frequency + _K1 * (1 - _B + _B * length / average_length)
            score += idf * (frequency * (_K1 + 1)) / denominator
        scores.append(score)
    return scores


def _tokenize(text: str) -> list[str]:
    return _TOKEN.findall(text.lower())
