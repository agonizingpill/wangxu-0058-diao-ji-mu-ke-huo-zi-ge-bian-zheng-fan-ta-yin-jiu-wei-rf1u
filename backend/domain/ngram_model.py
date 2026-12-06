"""Classify frame edge direction with character n-grams and ink balance."""
from hashlib import sha256
import json
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from core.errors import DomainError
from domain.trace_samples import Direction

MIN_EXAMPLES_PER_SIDE = 8
TRAINING_FIELDS = ("code", "plate_marker", "glyph_trace", "ink_balance", "orientation", "revision")


def training_digest(rows):
    """Fingerprint the teaching set so a saved line can be traced to its samples."""
    payload = [{field: row.get(field) for field in TRAINING_FIELDS} for row in rows]
    return sha256(json.dumps(payload, sort_keys=True, default=str).encode()).hexdigest()


def fit_classifier(rows):
    """Fit the same vocabulary and logistic model for live and blind judging."""
    chars = TfidfVectorizer(analyzer="char", ngram_range=(2, 4), lowercase=False, sublinear_tf=True)
    X = chars.fit_transform([item["glyph_trace"] for item in rows]).toarray()
    validated = np.column_stack((X, [item["ink_balance"] for item in rows]))
    model = LogisticRegression(C=2, random_state=5817).fit(validated, [item["orientation"] for item in rows])
    return chars, model


def mirrored_probabilities(chars, model, forms):
    """Return the model's mirrored-side probability for every supplied sheet."""
    target = chars.transform([form["glyph_trace"] for form in forms]).toarray()
    probabilities = model.predict_proba(
        np.column_stack((target, [form["ink_balance"] for form in forms]))
    )
    mirror_column = list(model.classes_).index(Direction.MIRRORED.value)
    return [float(row[mirror_column]) for row in probabilities]


def infer(conn, form):
    rows = conn.execute("SELECT * FROM reading_exemplars ORDER BY code").fetchall()
    if any(sum(row["orientation"] == direction.value for row in rows) < MIN_EXAMPLES_PER_SIDE for direction in Direction):
        raise DomainError(409, "Eight witness examples per rubbing side are required")
    chars, model = fit_classifier(rows)
    probabilities = mirrored_probabilities(chars, model, [form])
    mirrored = probabilities[0]
    return (
        {Direction.FORWARD.value: 1.0 - mirrored, Direction.MIRRORED.value: mirrored},
        len(rows),
        len(chars.vocabulary_),
        training_digest(rows),
    )
