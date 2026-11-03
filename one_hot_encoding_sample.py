"""Simple one-hot encoding example."""


def one_hot_encode(values):
    """Return a vocabulary and one-hot vector for each value."""
    vocabulary = sorted(set(values))
    encoded = {
        value: [int(value == vocabulary_item) for vocabulary_item in vocabulary]
        for value in vocabulary
    }
    return vocabulary, encoded


sentences = [
    "The cat sleeps on the mat.",
    "The dog plays in the park.",
    "A bird sings in the tree.",
    "The cat watches the bird.",
    "The dog sleeps by the tree.",
]

word_bank = [
    "cat",
    "dog",
    "bird",
    "tree",
    "park",
    "mat",
    "sleeps",
    "plays",
    "sings",
    "watches",
]

vocabulary, encoded_values = one_hot_encode(word_bank)

print("Sentences:")
for sentence in sentences:
    print(sentence)
print("\nWord bank:", word_bank)
print("Vocabulary:", vocabulary)
for value, vector in encoded_values.items():
    print(f"{value}: {vector}")
