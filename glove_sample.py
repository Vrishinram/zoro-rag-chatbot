"""Simple GloVe example using five sentences."""

import math
import random
import re
from collections import defaultdict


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
vocabulary = sorted({word for document in documents for word in document})
word_to_index = {word: index for index, word in enumerate(vocabulary)}

cooccurrences = defaultdict(float)
window_size = 2
for document in documents:
    for center_index, center_word in enumerate(document):
        start = max(0, center_index - window_size)
        end = min(len(document), center_index + window_size + 1)
        for context_index in range(start, end):
            if context_index != center_index:
                context_word = document[context_index]
                distance = abs(center_index - context_index)
                cooccurrences[
                    (word_to_index[center_word], word_to_index[context_word])
                ] += 1 / distance

random.seed(42)
embedding_size = 10
learning_rate = 0.05
word_vectors = [
    [random.uniform(-0.5, 0.5) for _ in range(embedding_size)]
    for _ in vocabulary
]
context_vectors = [
    [random.uniform(-0.5, 0.5) for _ in range(embedding_size)]
    for _ in vocabulary
]
word_biases = [0.0] * len(vocabulary)
context_biases = [0.0] * len(vocabulary)

for _ in range(2000):
    for (word_index, context_index), count in cooccurrences.items():
        target = math.log(count)
        prediction = (
            sum(
                word_vectors[word_index][dimension]
                * context_vectors[context_index][dimension]
                for dimension in range(embedding_size)
            )
            + word_biases[word_index]
            + context_biases[context_index]
        )
        error = prediction - target

        word_vector = word_vectors[word_index][:]
        context_vector = context_vectors[context_index][:]
        for dimension in range(embedding_size):
            word_vectors[word_index][dimension] -= (
                learning_rate * error * context_vector[dimension]
            )
            context_vectors[context_index][dimension] -= (
                learning_rate * error * word_vector[dimension]
            )
        word_biases[word_index] -= learning_rate * error
        context_biases[context_index] -= learning_rate * error


print("GloVe word vectors:")
for word, vector in zip(vocabulary, word_vectors):
    formatted_vector = [round(value, 4) for value in vector]
    print(f"{word}: {formatted_vector}")
