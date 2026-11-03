"""Simple Bag-of-Words example using five sentences."""

from collections import Counter
import re


sentences = [
    "The cat sleeps on the mat.",
    "The dog plays in the park.",
    "A bird sings in the tree.",
    "The cat watches the bird.",
    "The dog sleeps by the tree.",
]

words = [
    word
    for sentence in sentences
    for word in re.findall(r"\b\w+\b", sentence.lower())
]
bag_of_words = Counter(words)

print("Sentences:")
for sentence in sentences:
    print(sentence)

print("\nBag of Words:")
for word, count in sorted(bag_of_words.items()):
    print(f"{word}: {count}")
