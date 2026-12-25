"""FinFacts tools. Each returns a small, JSON-compatible dict."""

import csv
import re
from pathlib import Path

from tools.retrieval import search

DATA = Path(__file__).resolve().parent.parent / "data"
STATUS_ORDER = ["least concern", "near threatened", "vulnerable", "endangered", "critically endangered"]
DISCLAIMER = "Sizes, lifespans and conservation status are approximate and change; check iucnredlist.org."


def _rows():
    with open(DATA / "sharks.csv", newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def _norm(text):
    return re.sub(r"[^a-z0-9 ]", " ", text.lower()).strip()


def _match(name):
    """Find the best species row for a name or alias, or None."""
    wanted = _norm(name)
    best, best_score = None, 0
    for row in _rows():
        names = [_norm(row["name"])] + [_norm(a) for a in row["aliases"].split(";") if a.strip()]
        score = 0
        for n in names:
            if wanted == n:
                score = max(score, 100)
            elif n and (n in wanted or wanted in n):
                score = max(score, 50 + len(n))
            elif set(n.split()) & set(wanted.split()) - {"shark"}:
                score = max(score, 10)
        if score > best_score:
            best, best_score = row, score
    return best if best_score >= 10 else None


def _brief(row):
    return {"name": row["name"], "max_length_m": float(row["max_length_m"]), "diet_type": row["diet_type"],
            "iucn_status": row["iucn_status"], "habitat": row["habitat"]}


# ---- search_knowledge (RAG) ----------------------------------------------------
def search_knowledge(query):
    passages = search(query)
    if not passages:
        return {"status": "no_match", "passages": [], "detail": "No relevant passage in the knowledge base."}
    return {"status": "ok", "passages": passages}


# ---- Tool 1: species profile ---------------------------------------------------
def get_shark_species(name):
    row = _match(name)
    if row is None:
        return {"status": "not_found", "detail": "Species is not in the dataset.",
                "available": [r["name"] for r in _rows()]}
    return {"status": "ok", "name": row["name"], "max_length_m": float(row["max_length_m"]),
            "diet_type": row["diet_type"], "diet": row["diet"], "habitat": row["habitat"],
            "iucn_status": row["iucn_status"], "lifespan_years": float(row["lifespan_years"]),
            "found_in_philippines": row["philippines"], "risk_to_humans": row["human_risk"],
            "fun_fact": row["fun_fact"], "disclaimer": DISCLAIMER}


# ---- Tool 2: filter species ----------------------------------------------------
def find_sharks(diet_type="", status="", habitat="", min_length_m=0.0, philippines_only=False):
    rows = _rows()
    if diet_type:
        rows = [r for r in rows if _norm(diet_type) in _norm(r["diet_type"])]
    if status:
        rows = [r for r in rows if _norm(status) == _norm(r["iucn_status"])]
    if habitat:
        rows = [r for r in rows if _norm(habitat) in _norm(r["habitat"])]
    if min_length_m:
        rows = [r for r in rows if float(r["max_length_m"]) >= min_length_m]
    if philippines_only:
        rows = [r for r in rows if r["philippines"] in ("yes", "reported")]
    if not rows:
        return {"status": "no_match", "detail": "No species in the dataset match those filters."}
    return {"status": "ok", "count": len(rows), "sharks": [_brief(r) for r in rows[:8]], "disclaimer": DISCLAIMER}


# ---- Tool 3: compare two species -----------------------------------------------
def compare_sharks(shark_a, shark_b):
    a, b = _match(shark_a), _match(shark_b)
    missing = [n for n, r in ((shark_a, a), (shark_b, b)) if r is None]
    if missing:
        return {"status": "not_found", "missing": missing, "available": [r["name"] for r in _rows()]}
    la, lb = float(a["max_length_m"]), float(b["max_length_m"])
    def side(r):
        return {"name": r["name"], "max_length_m": float(r["max_length_m"]), "diet_type": r["diet_type"],
                "diet": r["diet"], "iucn_status": r["iucn_status"], "lifespan_years": float(r["lifespan_years"]),
                "habitat": r["habitat"]}
    longer = a if la >= lb else b
    return {"status": "ok", "a": side(a), "b": side(b), "longer": longer["name"],
            "length_ratio": round(max(la, lb) / min(la, lb), 1), "disclaimer": DISCLAIMER}


# ---- Tool 4: size in humans ----------------------------------------------------
def size_in_humans(shark, human_height_m=1.7):
    row = _match(shark)
    if row is None:
        return {"status": "not_found", "available": [r["name"] for r in _rows()]}
    length = float(row["max_length_m"])
    return {"status": "ok", "name": row["name"], "max_length_m": length, "human_height_m": human_height_m,
            "humans_end_to_end": round(length / human_height_m, 1),
            "note": "Uses the maximum recorded length; typical adults are usually smaller."}
