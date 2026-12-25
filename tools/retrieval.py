"""Knowledge retrieval (RAG): a small BM25 search over the markdown files in knowledge/."""

import math
import re
from collections import Counter
from pathlib import Path

KNOWLEDGE = Path(__file__).resolve().parent.parent / "knowledge"
STOP = set("a an the and or of to in on for is are be it this that with as at by from can i my do does how what should where when which you your we our if not no there any".split())
STRONG_SCORE = 3.5   # a confident match on its own
WEAK_SCORE = 1.5     # accepted only when at least half the query terms match
MAX_CHARS = 600


SYNONYMS = {"bitten": "bite", "biting": "bite", "attack": "bite", "attacks": "bite", "attacked": "bite", "dangerous": "bite", "danger": "bite", "eaten": "eat", "eating": "eat"}


def tokens(text):
    words = [SYNONYMS.get(w, w) for w in re.findall(r"[a-z0-9]+", text.lower())]
    return [w[:-1] if len(w) > 3 and w.endswith("s") else w for w in words if w not in STOP]


def load_passages():
    """Split each file into passages, one per '## ' section, and keep a source label."""
    passages = []
    for path in sorted(KNOWLEDGE.glob("*.md")):
        title, heading, body = path.stem, "Overview", []
        def flush():
            text = " ".join(body).strip()
            if text:
                passages.append({"source": f"{title} > {heading}", "text": text})
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.startswith("# "):
                title = line[2:].strip()
            elif line.startswith("## "):
                flush()
                heading, body = line[3:].strip(), []
            elif line.strip():
                body.append(line.strip())
        flush()
    return passages


PASSAGES = load_passages()
# Index the heading too, so a query like "burning garbage" finds the section about it.
DOCS = [Counter(tokens(p["source"] + " " + p["text"])) for p in PASSAGES]
AVG_LEN = sum(sum(d.values()) for d in DOCS) / max(len(DOCS), 1)
DF = Counter(term for d in DOCS for term in d)


def search(query, k=3):
    """Return up to k relevant passages, or [] when nothing matches well."""
    terms = set(tokens(query))
    scored = []
    for passage, doc in zip(PASSAGES, DOCS):
        length = sum(doc.values())
        score, hits = 0.0, 0
        for term in terms:
            if term in doc:
                hits += 1
                idf = math.log(1 + (len(DOCS) - DF[term] + 0.5) / (DF[term] + 0.5))
                tf = doc[term]
                score += idf * tf * 2.2 / (tf + 1.2 * (0.25 + 0.75 * length / AVG_LEN))
        if score >= STRONG_SCORE or (terms and hits / len(terms) >= 0.5 and score >= WEAK_SCORE):
            scored.append((score, passage))
    scored.sort(key=lambda pair: -pair[0])
    return [
        {"source": p["source"], "text": p["text"][:MAX_CHARS]}
        for _, p in scored[:k]
    ]
