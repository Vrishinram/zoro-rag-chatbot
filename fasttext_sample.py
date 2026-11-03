"""Simple FastText-style example using five sentences."""

import hashlib
import re
from collections import Counter


sentences = [
    "The cat sleeps on the mat.",
    "The dog plays in the park.",
    "A bird sings in the tree.",
    "The cat watches the bird.",
    "The dog sleeps by the tree.",
]


def character_ngrams(word, minimum=3, maximum=4):
    """Return character n-grams for a word."""
    word = f"<{word}>"
    return [
        word[index:index + size]
        for size in range(minimum, maximum + 1)
        for index in range(len(word) - size + 1)
    ]


def subword_vector(subwords, dimensions=8):
    """Create a deterministic vector from character n-gram hashes."""
    vector = [0.0] * dimensions
    for subword in subwords:
        digest = hashlib.sha256(subword.encode()).digest()
        for index in range(dimensions):
            vector[index] += (digest[index] / 255.0) * 2 - 1
    return [round(value / len(subwords), 4) for value in vector]


words = sorted(
    {
        word
        for sentence in sentences
        for word in re.findall(r"\b\w+\b", sentence.lower())
    }
)

print("FastText word vectors:")
for word in words:
    subwords = character_ngrams(word)
    vector = subword_vector(subwords)
    print(f"{word}: {vector}")

print("\nWord frequencies:")
frequencies = Counter(
    word
    for sentence in sentences
    for word in re.findall(r"\b\w+\b", sentence.lower())
)
for word, count in sorted(frequencies.items()):
    print(f"{word}: {count}")
