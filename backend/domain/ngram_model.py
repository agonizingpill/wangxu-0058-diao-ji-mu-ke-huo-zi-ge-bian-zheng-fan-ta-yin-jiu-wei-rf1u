"""Classify frame edge direction with character n-grams and ink balance."""
from hashlib import sha256
import json
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from core.errors import DomainError
from domain.trace_samples import Direction


def infer(conn,form):
    rows=conn.execute("SELECT * FROM reading_exemplars ORDER BY code").fetchall()
    if any(sum(row["orientation"]==direction for row in rows)<8 for direction in Direction):
        raise DomainError(409,"Eight witness examples per rubbing side are required")
    chars=TfidfVectorizer(analyzer="char",ngram_range=(2,4),lowercase=False,sublinear_tf=True)
    X=chars.fit_transform([item["glyph_trace"] for item in rows]).toarray()
    validated=np.column_stack((X,[item["ink_balance"] for item in rows]))
    model=LogisticRegression(C=2,random_state=5817).fit(validated,[item["orientation"] for item in rows])
    target=chars.transform([form["glyph_trace"]]).toarray()
    probabilities=model.predict_proba(np.column_stack((target,[form["ink_balance"]])))[0]
    return {str(label):float(prob) for label,prob in zip(model.classes_,probabilities,strict=True)},len(rows),len(chars.vocabulary_),sha256(json.dumps(rows,sort_keys=True).encode()).hexdigest()
