"""Simple Continuous Bag-of-Words (CBOW) example using five sentences."""

import math
import random
import re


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

window_size = 2
training_pairs = []
for document in documents:
    for center_index in range(window_size, len(document) - window_size):
        context = (
            document[center_index - window_size:center_index]
            + document[center_index + 1:center_index + window_size + 1]
        )
        training_pairs.append(
            ([word_to_index[word] for word in context],
             word_to_index[document[center_index]])
        )

random.seed(42)
embedding_size = 8
learning_rate = 0.05
embeddings = [
    [random.uniform(-0.5, 0.5) for _ in range(embedding_size)]
    for _ in vocabulary
]
output_weights = [
    [random.uniform(-0.5, 0.5) for _ in vocabulary]
    for _ in range(embedding_size)
]


def softmax(values):
    """Convert scores into a probability distribution."""
    maximum = max(values)
    exponentials = [math.exp(value - maximum) for value in values]
    total = sum(exponentials)
    return [value / total for value in exponentials]


for _ in range(1000):
    for context_indices, target_index in training_pairs:
        hidden = [
            sum(embeddings[index][dimension] for index in context_indices)
            / len(context_indices)
            for dimension in range(embedding_size)
        ]
        scores = [
            sum(hidden[dimension] * output_weights[dimension][word_index]
                for dimension in range(embedding_size))
            for word_index in range(len(vocabulary))
        ]
        probabilities = softmax(scores)
        score_errors = probabilities[:]
        score_errors[target_index] -= 1

        hidden_errors = [
            sum(
                output_weights[dimension][word_index] * score_errors[word_index]
                for word_index in range(len(vocabulary))
            )
            for dimension in range(embedding_size)
        ]

        for dimension in range(embedding_size):
            for word_index in range(len(vocabulary)):
                output_weights[dimension][word_index] -= (
                    learning_rate * hidden[dimension] * score_errors[word_index]
                )

        for context_index in context_indices:
            for dimension in range(embedding_size):
                embeddings[context_index][dimension] -= (
                    learning_rate
                    * hidden_errors[dimension]
                    / len(context_indices)
                )


print("CBOW predictions:")
for context_indices, target_index in training_pairs[:5]:
    context_words = [vocabulary[index] for index in context_indices]
    hidden = [
        sum(embeddings[index][dimension] for index in context_indices)
        / len(context_indices)
        for dimension in range(embedding_size)
    ]
    scores = [
        sum(hidden[dimension] * output_weights[dimension][word_index]
            for dimension in range(embedding_size))
        for word_index in range(len(vocabulary))
    ]
    predicted_index = max(range(len(vocabulary)), key=lambda index: scores[index])
    print(
        f"context={context_words} "
        f"target={vocabulary[target_index]} "
        f"predicted={vocabulary[predicted_index]}"
    )
