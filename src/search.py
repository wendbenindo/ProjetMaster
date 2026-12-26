"""Moteur de recherche : parsing de requêtes, BM25, TF-IDF, extraits et filtres.

Syntaxe acceptée :
    musée bobo                  → OR implicite, classement BM25
    patrimoine AND UNESCO       → termes obligatoires
    festival NOT cinéma         → exclusion
    "grande mosquée"            → expression exacte (positions dans l'index)
    -guerre                     → exclusion courte
"""

from __future__ import annotations

import html
import re
import time
from dataclasses import dataclass, field
from typing import Any

from index import InvertedIndex
from preprocess import normalize, stem, tokenize, tokenize_with_offsets

PHRASE_RE = re.compile(r'"([^"]+)"')
WORD_RE = re.compile(r"[^\W_]+", re.UNICODE)


@dataclass
class ParsedQuery:
    raw: str
    required: list[str] = field(default_factory=list)
    optional: list[str] = field(default_factory=list)
    excluded: list[str] = field(default_factory=list)
    phrases: list[list[str]] = field(default_factory=list)

    @property
    def all_positive(self) -> list[str]:
        out: list[str] = []
        for t in self.required + self.optional:
            if t not in out:
                out.append(t)
        for p in self.phrases:
            for t in p:
                if t not in out:
                    out.append(t)
        return out


@dataclass
class SearchResult:
    doc_id: str
    title: str
    url: str
    country: str
    doc_type: str
    score: float
    snippet_html: str
    matched_terms: list[str]


class SearchEngine:
    def __init__(self, index: InvertedIndex) -> None:
        self.index = index

    def parse_query(self, raw: str) -> ParsedQuery:
        """Analyse une requête en termes normalisés/stemmés + contraintes."""
        q = ParsedQuery(raw=raw.strip())
        if not q.raw:
            return q

        # 1. Extraire les expressions entre guillemets
        remainder = PHRASE_RE.sub(" ", q.raw)
        for phrase in PHRASE_RE.findall(q.raw):
            toks = tokenize(phrase, stem_tokens=self.index.stemming,
                            strip_accents=self.index.strip_accents)
            if toks:
                q.phrases.append(toks)

        # 2. Détecter AND explicite et exclusions (-mot / NOT mot)
        has_and = bool(re.search(r"\bAND\b", remainder, flags=re.IGNORECASE))
        for m in re.finditer(r"(?:^|\s)-(?!\d)([\wÀ-ÿ]+)", remainder, flags=re.UNICODE):
            t_raw = normalize(m.group(1), self.index.strip_accents)
            t = stem(t_raw) if self.index.stemming else t_raw
            if len(t) > 1:
                q.excluded.append(t)
        # retirer les exclusions du texte avant extraction des termes positifs
        remainder_clean = re.sub(r"(?:^|\s)-(?!\d)[\wÀ-ÿ]+", " ", remainder, flags=re.UNICODE)
        remainder_clean = re.sub(r"\b(AND|OR|NOT)\b", " ", remainder_clean, flags=re.IGNORECASE)
        tokens = WORD_RE.findall(normalize(remainder_clean, self.index.strip_accents))
        terms: list[str] = []
        for tok in tokens:
            t = stem(tok) if self.index.stemming else tok
            if len(t) > 1 and t not in {"et", "ou", "le", "la", "les", "de", "des", "du"}:
                terms.append(t)

        # 3. Avec AND, tous les termes positifs sont obligatoires ; sinon OR implicite
        if has_and:
            q.required = list(dict.fromkeys(terms))
        else:
            q.optional = list(dict.fromkeys(terms))

        q.required = [t for t in q.required if t not in q.excluded]
        q.optional = [t for t in q.optional if t not in q.required and t not in q.excluded]
        q.excluded = list(dict.fromkeys(q.excluded))
        return q

    def _score_doc(
        self,
        doc_id: str,
        q: ParsedQuery,
        ranking: str = "bm25",
    ) -> tuple[float, list[str]]:
        weight = self.index.bm25_weight if ranking == "bm25" else self.index.tfidf_weight
        score = 0.0
        matched: list[str] = []
        for term in q.all_positive:
            w = weight(term, doc_id)
            if w > 0:
                score += w
                matched.append(term)
        # Bonus de couverture : privilégie les documents qui couvrent plusieurs termes
        pos = q.all_positive
        if pos:
            coverage = len(matched) / len(pos)
            score *= 0.5 + 0.5 * coverage
        # Expression exacte : bonus fort si la séquence est contiguë
        for phrase in q.phrases:
            if self.index.contains_phrase(phrase, doc_id):
                score += 5.0 * self.index.idf(phrase[0])
        return score, matched

    def _snippet(self, doc_id: str, q: ParsedQuery, width: int = 230) -> str:
        text = self.index.docs[doc_id].get("text", "")
        q_stems = set(q.all_positive)
        offsets = tokenize_with_offsets(text)
        hit = None
        for norm_tok, start, end in offsets:
            t = stem(norm_tok) if self.index.stemming else norm_tok
            if t in q_stems:
                hit = (start, end)
                break
        if hit is None:
            window = text[:width]
            return html.escape(window).replace("\n", " ") + ("…" if len(text) > width else "")
        start = max(0, hit[0] - 70)
        end = min(len(text), hit[1] + width - 70)
        window = text[start:end]
        prefix = "…" if start > 0 else ""
        suffix = "…" if end < len(text) else ""

        # Surlignage sûr (échappement HTML avant insertion des balises <mark>)
        parts: list[str] = []
        last = 0
        for m in WORD_RE.finditer(window):
            norm_tok = normalize(m.group(), strip_accents=True)
            t = stem(norm_tok) if self.index.stemming else norm_tok
            if t in q_stems and len(norm_tok) > 1:
                parts.append(html.escape(window[last:m.start()]))
                parts.append("<mark>" + html.escape(m.group()) + "</mark>")
                last = m.end()
        parts.append(html.escape(window[last:]))
        return prefix + "".join(parts) + suffix

    def search(
        self,
        query: str,
        top_k: int = 10,
        country: str | None = None,
        doc_type: str | None = None,
        ranking: str = "bm25",
    ) -> tuple[list[SearchResult], float]:
        """Retourne (résultats triés, temps d'exécution en ms)."""
        t0 = time.perf_counter()
        q = self.parse_query(query)
        if not q.all_positive:
            return [], (time.perf_counter() - t0) * 1000

        candidates = self.index.candidates(q.all_positive)
        results: list[SearchResult] = []
        for did in candidates:
            doc = self.index.docs[did]
            if country and doc.get("country") != country:
                continue
            if doc_type and doc.get("type") != doc_type:
                continue
            if any(self.index.tf(t, did) > 0 for t in q.excluded):
                continue
            if doc.get("country") == "Burkina Faso":
                pass  # pas de boost arbitraire : pertinence pure BM25
            score, matched = self._score_doc(did, q, ranking=ranking)
            if score <= 0:
                continue
            results.append(SearchResult(
                doc_id=did,
                title=doc["title"],
                url=doc.get("url", ""),
                country=doc.get("country", ""),
                doc_type=doc.get("type", ""),
                score=score,
                snippet_html=self._snippet(did, q),
                matched_terms=matched,
            ))
        results.sort(key=lambda r: (-r.score, r.title.lower()))
        elapsed_ms = (time.perf_counter() - t0) * 1000
        return results[:top_k], elapsed_ms
