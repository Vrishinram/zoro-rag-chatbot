"""Simple Skip-gram example using five words."""

import math
import random


words = ["the", "cat", "sleeps", "on", "mat"]
word_to_index = {word: index for index, word in enumerate(words)}
window_size = 1

training_pairs = []
for center_index, center_word in enumerate(words):
    start = max(0, center_index - window_size)
    end = min(len(words), center_index + window_size + 1)
    for context_index in range(start, end):
        if context_index != center_index:
            training_pairs.append(
                (word_to_index[center_word], word_to_index[words[context_index]])
            )

random.seed(42)
embedding_size = 8
learning_rate = 0.05
embeddings = [
    [random.uniform(-0.5, 0.5) for _ in range(embedding_size)]
    for _ in words
]
output_weights = [
    [random.uniform(-0.5, 0.5) for _ in words]
    for _ in range(embedding_size)
]


def softmax(values):
    """Convert scores into a probability distribution."""
    maximum = max(values)
    exponentials = [math.exp(value - maximum) for value in values]
    total = sum(exponentials)
    return [value / total for value in exponentials]


for _ in range(1000):
    for center_index, target_index in training_pairs:
        hidden = embeddings[center_index]
        scores = [
            sum(hidden[dimension] * output_weights[dimension][word_index]
                for dimension in range(embedding_size))
            for word_index in range(len(words))
        ]
        probabilities = softmax(scores)
        score_errors = probabilities[:]
        score_errors[target_index] -= 1

        hidden_errors = [
            sum(
                output_weights[dimension][word_index] * score_errors[word_index]
                for word_index in range(len(words))
            )
            for dimension in range(embedding_size)
        ]

        for dimension in range(embedding_size):
            for word_index in range(len(words)):
                output_weights[dimension][word_index] -= (
                    learning_rate * hidden[dimension] * score_errors[word_index]
                )

        for dimension in range(embedding_size):
            embeddings[center_index][dimension] -= (
                learning_rate * hidden_errors[dimension]
            )


print("Skip-gram predictions:")
for center_index, target_index in training_pairs:
    hidden = embeddings[center_index]
    scores = [
        sum(hidden[dimension] * output_weights[dimension][word_index]
            for dimension in range(embedding_size))
        for word_index in range(len(words))
    ]
    predicted_index = max(range(len(words)), key=lambda index: scores[index])
    print(
        f"center={words[center_index]} "
        f"target={words[target_index]} "
        f"predicted={words[predicted_index]}"
    )
