"""
Beginner-friendly examples of common text-tokenization techniques.

Before running this script, install NLTK if necessary:
    python -m pip install nltk
"""

import re

import nltk
from nltk.corpus import stopwords
from nltk.stem import PorterStemmer, WordNetLemmatizer
from nltk.tokenize import sent_tokenize, word_tokenize


# Download the NLTK data used by this script.
nltk.download("punkt")
nltk.download("punkt_tab")
nltk.download("stopwords")
nltk.download("wordnet")
nltk.download("omw-1.4")

def word_tokenization(text, language="english"):
    """Split text into words and punctuation for English or any Unicode script."""
    if language == "english":
        return word_tokenize(text)

    # This Unicode pattern works with letters and numbers from any script.
    return re.findall(r"\w+|[^\w\s]", text, flags=re.UNICODE)


def sentence_tokenization(text, language="english"):
    """Split text into sentences using NLTK's English rules or generic Unicode rules."""
    if language == "english":
        return sent_tokenize(text)

    sentences = re.split(r"(?<=[.!?。！？])\s+", text.strip())
    return [sentence for sentence in sentences if sentence]


def whitespace_tokenization(text):
    """Split text wherever Python finds whitespace, such as spaces or new lines."""
    return text.split()


def alphanumeric_tokenization(text):
    """Find Unicode letters and numbers while excluding punctuation."""
    return re.findall(r"[^\W_]+", text, flags=re.UNICODE)


def lowercase_text(text):
    """Convert all letters to lowercase so words have a consistent form."""
    return text.lower()


def clean_special_characters(text):
    """Remove punctuation while keeping letters, numbers, and spaces from any script."""
    return re.sub(r"[^\w\s]", "", text, flags=re.UNICODE)


def remove_stopwords(tokens, language="english"):
    """Remove English stopwords; keep tokens for languages without a stopword list."""
    if language != "english":
        return tokens

    english_stopwords = set(stopwords.words("english"))
    return [token for token in tokens if token not in english_stopwords]


def stem_tokens(tokens, language="english"):
    """Reduce English words to shorter roots; return other scripts unchanged."""
    if language != "english":
        return tokens

    stemmer = PorterStemmer()
    return [stemmer.stem(token) for token in tokens]


def lemmatize_tokens(tokens, language="english"):
    """Lemmatize English words; return other scripts unchanged."""
    if language != "english":
        return tokens

    lemmatizer = WordNetLemmatizer()
    return [lemmatizer.lemmatize(token) for token in tokens]


def preprocess_text(text, language="english"):
    """Run the complete NLP preprocessing pipeline on one piece of input text."""
    lowercase = lowercase_text(text)
    cleaned = clean_special_characters(lowercase)
    tokens = word_tokenization(cleaned, language)
    without_stopwords = remove_stopwords(tokens, language)

    return {
        "lowercase": lowercase,
        "cleaned": cleaned,
        "tokens": tokens,
        "without_stopwords": without_stopwords,
        "stemmed": stem_tokens(without_stopwords, language),
        "lemmatized": lemmatize_tokens(without_stopwords, language),
    }


def print_tokens(header, tokens):
    """Print a tokenization result with a heading, count, and formatted list."""
    print(f"\n{header}")
    print("-" * len(header))
    print(f"Item count: {len(tokens)}")
    print("Items:")
    print("[")
    for number, token in enumerate(tokens, start=1):
        print(f"    {number:>2}. {token!r}")
    print("]")


def display_preprocessing_results(text, language):
    """Display every tokenization and preprocessing stage for the supplied text."""
    results = preprocess_text(text, language)

    print("\n" + "=" * 60)
    print("NLP TEXT PREPROCESSING RESULTS")
    print("=" * 60)
    print("\nRaw text:")
    print(text)

    print("\n1. Lowercased text:")
    print(results["lowercase"])
    print("\n2. Special characters removed:")
    print(results["cleaned"])

    # Show the four tokenization methods for the current real-time input.
    print_tokens("3. Word Tokenization (NLTK)", word_tokenization(text, language))
    print_tokens(
        "4. Sentence Tokenization",
        sentence_tokenization(text, language),
    )
    print_tokens(
        "5. Whitespace Tokenization (str.split())",
        whitespace_tokenization(text),
    )
    print_tokens(
        "6. Alphanumeric Tokenization (re.findall)",
        alphanumeric_tokenization(text),
    )

    print_tokens(f"7. Stopword removal ({language})", results["without_stopwords"])
    print_tokens("8. Stemmed data", results["stemmed"])
    print_tokens("9. Lemmatized data", results["lemmatized"])
    if language != "english":
        print(
            "\nNote: universal mode has no language-specific stopword, stemming, or "
            "lemmatization model. Those stages return the tokens unchanged."
        )


def main():
    """Read text continuously and preprocess each line immediately."""
    print("REAL-TIME UNIVERSAL NLP TEXT PREPROCESSING")
    print("Enter any language name, such as English, Tamil, Hindi, or Japanese.")
    print("English uses NLTK's English models; all other languages use Unicode processing.")
    print("Type a sentence or paragraph and press Enter.")
    print("Type 'quit' or 'exit' to stop the program.")

    language = input("\nLanguage name: ").strip().lower() or "other"

    while True:
        try:
            user_text = input("\nEnter text: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nExiting text preprocessing.")
            break

        if user_text.lower() in {"quit", "exit"}:
            print("Exiting text preprocessing.")
            break

        if not user_text:
            print("Please enter some text.")
            continue

        display_preprocessing_results(user_text, language)


if __name__ == "__main__":
    main()
