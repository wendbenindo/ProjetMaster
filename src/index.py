"""Index inversé maison (term -> doc_id -> positions) avec statistiques BM25.

Persistance via pickle pour un chargement instantané par l'application Streamlit.
"""

from __future__ import annotations

import math
import pickle
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from preprocess import tokenize

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
INDEX_FILE = DATA / "index.pkl"


class InvertedIndex:
    """Index inversé avec fréquences et positions des termes."""

    def __init__(self, k1: float = 1.5, b: float = 0.75) -> None:
        self.k1 = k1
        self.b = b
        self.docs: dict[str, dict[str, Any]] = {}          # doc_id -> métadonnées + texte
        self.postings: dict[str, dict[str, list[int]]] = {}  # terme -> {doc_id: positions}
        self.doc_len: dict[str, int] = {}                    # doc_id -> nb de tokens indexés
        self.avgdl: float = 0.0
        self.N: int = 0
        self.stemming: bool = True
        self.strip_accents: bool = True
        self.build_time: float = 0.0

    def build(
        self,
        documents: list[dict[str, Any]],
        stem: bool = True,
        strip_accents: bool = True,
    ) -> "InvertedIndex":
        t0 = time.perf_counter()
        self.docs = {}
        self.postings = defaultdict(dict)
        self.doc_len = {}
        self.stemming = stem
        self.strip_accents = strip_accents

        for doc in documents:
            did = doc["id"]
            self.docs[did] = doc
            # Le titre est indexé en double pour refléter son importance (champ title boost)
            tokens_title = tokenize(doc.get("title", ""), stem_tokens=stem,
                                    strip_accents=strip_accents)
            tokens_body = tokenize(doc.get("text", ""), stem_tokens=stem,
                                   strip_accents=strip_accents)
            tokens = tokens_title + tokens_title + tokens_body
            self.doc_len[did] = len(tokens)
            positions: dict[str, list[int]] = defaultdict(list)
            for pos, term in enumerate(tokens):
                positions[term].append(pos)
            for term, pos_list in positions.items():
                self.postings[term][did] = pos_list

        self.postings = dict(self.postings)
        self.N = len(self.docs)
        self.avgdl = (sum(self.doc_len.values()) / self.N) if self.N else 0.0
        self.build_time = time.perf_counter() - t0
        return self

    def df(self, term: str) -> int:
        return len(self.postings.get(term, {}))

    def tf(self, term: str, doc_id: str) -> int:
        return len(self.postings.get(term, {}).get(doc_id, []))

    def idf(self, term: str) -> float:
        """IDF de Robertson-Sparck Jones (toujours > 0), utilisé par BM25."""
        n = self.df(term)
        return math.log(1.0 + (self.N - n + 0.5) / (n + 0.5))

    def doc_frequency(self, term: str) -> float:
        return self.df(term) / self.N if self.N else 0.0

    def bm25_weight(self, term: str, doc_id: str) -> float:
        """Contribution BM25 d'un terme pour un document."""
        tf = self.tf(term, doc_id)
        if tf == 0:
            return 0.0
        dl = self.doc_len[doc_id]
        denom = tf + self.k1 * (1.0 - self.b + self.b * dl / (self.avgdl or 1.0))
        return self.idf(term) * (tf * (self.k1 + 1.0)) / denom

    def tfidf_weight(self, term: str, doc_id: str) -> float:
        """Contribution TF-IDF classique (baseline de comparaison)."""
        tf = self.tf(term, doc_id)
        if tf == 0:
            return 0.0
        return (1.0 + math.log(tf)) * math.log(1.0 + self.N / (self.df(term) + 0.5))

    def candidates(self, terms: list[str]) -> set[str]:
        """Union des documents contenant au moins un des termes."""
        out: set[str] = set()
        for t in terms:
            out.update(self.postings.get(t, {}).keys())
        return out

    def contains_phrase(self, phrase_terms: list[str], doc_id: str) -> bool:
        """Vérifie une séquence contiguë de termes dans un document."""
        if not phrase_terms:
            return True
        first = self.postings.get(phrase_terms[0], {}).get(doc_id)
        if not first:
            return False
        for start in first:
            if all(start + offset in self.postings.get(term, {}).get(doc_id, [])
                   for offset, term in enumerate(phrase_terms[1:], 1)):
                return True
        return False

    def stats(self) -> dict[str, Any]:
        return {
            "nb_documents": self.N,
            "vocabulaire": len(self.postings),
            "total_tokens": sum(self.doc_len.values()),
            "longueur_moyenne": round(self.avgdl, 2),
            "postings": sum(len(p) for p in self.postings.values()),
            "temps_indexation_s": round(self.build_time, 3),
            "k1": self.k1,
            "b": self.b,
            "stemming": self.stemming,
            "termes_plus_frequents": [
                t for t, _ in sorted(
                    ((t, self.df(t)) for t in self.postings),
                    key=lambda x: -x[1]
                )[:12]
            ],
        }

    def save(self, path: Path = INDEX_FILE) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("wb") as f:
            pickle.dump(self, f, protocol=pickle.HIGHEST_PROTOCOL)

    @classmethod
    def load(cls, path: Path = INDEX_FILE) -> "InvertedIndex":
        with path.open("rb") as f:
            return pickle.load(f)
