from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


with open(Path(__file__).parent / "Data" / "handbook.txt", encoding="utf-8") as f:

    chunks = [
        c.strip()
        for c in f.read().split("\n\n")
        if c.strip()
    ]


vectorizer = TfidfVectorizer(stop_words="english")

chunk_vectors = vectorizer.fit_transform(chunks)


def search_handbook(query, top_k=2):

    scores = cosine_similarity(
        vectorizer.transform([query]),
        chunk_vectors
    )[0]

    best = scores.argsort()[::-1][:top_k]

    results = [
        chunks[i]
        for i in best
        if scores[i] > 0
    ]

    return results or [
        "No matching rule was found in the handbook."
    ]