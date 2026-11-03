"""Simple TF-IDF example using five sentences."""

import math
import re
from collections import Counter


sentences = [
    "The cat sleeps on the mat.",
    "The dog plays in the park.",
    "A bird sings in the tree.",
    "The cat watches the bird.",
    "The dog sleeps by the tree.",
]

documents = [
    re.findall(r"\b\w+\b", sentence.lower())
    for sentence in sentences
]
document_count = len(documents)
document_frequencies = Counter(
    word for document in documents for word in set(document)
)
vocabulary = sorted(document_frequencies)

print("TF-IDF scores:")
for index, document in enumerate(documents, start=1):
    term_frequencies = Counter(document)
    document_length = len(document)
    scores = {}

    for word in vocabulary:
        term_frequency = term_frequencies[word] / document_length
        inverse_document_frequency = math.log(
            document_count / document_frequencies[word]
        )
        scores[word] = term_frequency * inverse_document_frequency

    print(f"\nSentence {index}: {sentences[index - 1]}")
    for word, score in scores.items():
        if score > 0:
            print(f"{word}: {score:.4f}")
