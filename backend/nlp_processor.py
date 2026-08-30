"""
nlp_processor.py
-----------------
Text cleaning, normalization and preprocessing utilities shared by the
resume parsing and job-description handling pipeline.

Pipeline implemented here:
    raw text -> lowercase -> remove noise (urls/emails/special chars)
             -> tokenize -> remove stopwords -> lemmatize -> clean tokens

Also provides TF-IDF vectorization + cosine similarity, which is the
statistical NLP technique used to measure semantic/textual closeness
between a resume and a job description.
"""

import re
import nltk
from nltk.corpus import stopwords
from nltk.stem import WordNetLemmatizer
from nltk.tokenize import word_tokenize
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

# ---------------------------------------------------------------------------
# Ensure required NLTK corpora are available. Downloaded once, then cached.
# ---------------------------------------------------------------------------
_REQUIRED_NLTK_DATA = [
    ("tokenizers/punkt", "punkt"),
    ("tokenizers/punkt_tab", "punkt_tab"),
    ("corpora/stopwords", "stopwords"),
    ("corpora/wordnet", "wordnet"),
    ("corpora/omw-1.4", "omw-1.4"),
]

for path, package in _REQUIRED_NLTK_DATA:
    try:
        nltk.data.find(path)
    except Exception:
        try:
            nltk.download(package, quiet=True)
        except Exception:
            # Network may be restricted in some environments; degrade gracefully.
            pass

try:
    STOPWORDS = set(stopwords.words("english"))
except Exception:
    # Minimal fallback stopword list if NLTK data truly unavailable
    STOPWORDS = {
        "the", "a", "an", "and", "or", "is", "are", "was", "were", "in",
        "on", "at", "to", "for", "of", "with", "by", "this", "that", "it",
        "as", "be", "have", "has", "had", "will", "would", "can", "could"
    }

_lemmatizer = WordNetLemmatizer()

URL_PATTERN = re.compile(r"http\S+|www\.\S+")
EMAIL_PATTERN = re.compile(r"\S+@\S+")
PHONE_PATTERN = re.compile(r"\+?\d[\d\-\s()]{7,}\d")
NON_ALPHA_PATTERN = re.compile(r"[^a-zA-Z0-9+.# \n]")
MULTISPACE_PATTERN = re.compile(r"\s+")


def clean_text(raw_text):
    """
    Step 1-2 of the pipeline: lowercase + remove noise.
    Keeps characters like '+', '.', '#' since they appear in real
    skill names (C++, Node.js, C#).
    """
    text = raw_text.lower()
    text = URL_PATTERN.sub(" ", text)
    text = EMAIL_PATTERN.sub(" ", text)
    text = PHONE_PATTERN.sub(" ", text)
    text = NON_ALPHA_PATTERN.sub(" ", text)
    text = MULTISPACE_PATTERN.sub(" ", text).strip()
    return text


def tokenize_and_lemmatize(cleaned_text):
    """
    Step 3-5 of the pipeline: tokenize, remove stopwords, lemmatize.
    Returns a list of clean tokens.
    """
    try:
        tokens = word_tokenize(cleaned_text)
    except Exception:
        tokens = cleaned_text.split()

    processed = []
    for tok in tokens:
        if tok in STOPWORDS or len(tok) <= 1:
            continue
        try:
            lemma = _lemmatizer.lemmatize(tok)
        except Exception:
            lemma = tok
        processed.append(lemma)
    return processed


def preprocess(raw_text):
    """
    Full preprocessing pipeline used before vectorization.
    Returns a single cleaned, lemmatized string (bag-of-words form).
    """
    cleaned = clean_text(raw_text)
    tokens = tokenize_and_lemmatize(cleaned)
    return " ".join(tokens)


def compute_text_similarity(resume_text, jd_text):
    """
    Computes TF-IDF based cosine similarity between a resume and a
    job description. This captures overall textual/semantic closeness,
    not just exact skill keyword overlap.

    Returns:
        float: similarity score between 0 and 100 (rounded to 2 decimals)
    """
    resume_clean = preprocess(resume_text)
    jd_clean = preprocess(jd_text)

    if not resume_clean.strip() or not jd_clean.strip():
        return 0.0

    vectorizer = TfidfVectorizer()
    try:
        tfidf_matrix = vectorizer.fit_transform([jd_clean, resume_clean])
    except ValueError:
        # Happens if vocabulary is empty after cleaning (e.g. only stopwords)
        return 0.0

    similarity = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])[0][0]
    score = round(float(similarity) * 100, 2)
    return max(0.0, min(100.0, score))
