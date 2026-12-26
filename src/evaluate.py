"""Évaluation du moteur : P@k, Rappel, F1, MAP, nDCG@10, temps de réponse.

Usage :
    python src/evaluate.py
"""

from __future__ import annotations

import json
import math
import statistics
import sys
import time
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

from index import InvertedIndex
from search import SearchEngine

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"

# Jeu de 30 requêtes + qrels (titres de documents pertinents).
# Les titres correspondent aux documents réellement présents dans data/corpus.json.
EVAL_SET: list[dict[str, Any]] = [
    {"q": "mosquée bobo-dioulasso", "relevant": ["Mosquée de Dioulasso-bâ"]},
    {"q": "festival cinéma ouagadougou", "relevant": ["Festival panafricain du cinéma et de la télévision de Ouagadougou", "Festival panafricain du cinéma de Ouagadougou 1972", "Festival panafricain du cinéma de Ouagadougou 1973", "Festival panafricain du cinéma de Ouagadougou 1976", "Festival panafricain du cinéma de Ouagadougou 1979"]},
    {"q": "FESPACO", "relevant": ["Festival panafricain du cinéma et de la télévision de Ouagadougou", "Festival panafricain du cinéma de Ouagadougou 1972", "Festival panafricain du cinéma de Ouagadougou 1973"]},
    {"q": "parc national faune Burkina Faso", "relevant": ["Parc national des Deux Balés", "Réserve totale de faune d'Arly", "Aires protégées du Burkina Faso", "Parc national d'Arly"]},
    {"q": "patrimoine UNESCO Sénégal Gorée", "relevant": ["Île de Gorée", "Musée historique du Sénégal à Gorée", "Histoire de l'île de Gorée", "Maison des Esclaves"]},
    {"q": "Tombouctou patrimoine Mali", "relevant": ["Tombouctou", "Mausolées de Tombouctou", "Tombeau des Askia"]},
    {"q": "musée culture Ouagadougou", "relevant": ["Musée national du Burkina Faso", "Musée de la Musique (Ouagadougou)", "Musée des civilisations noires"]},
    {"q": "site archéologique falaise Bandiagara Djenné", "relevant": ["Falaise de Bandiagara", "Djenné-Djeno", "Villes anciennes de Djenné"]},
    {"q": "palais royal tradition Burkina", "relevant": ["Ancien palais royal de Larlé", "Palais royal de Tiébélé", "Cour royale de Tiébélé"]},
    {"q": "festival musique Burkina Faso", "relevant": ["Festival de la musique live de Gounghin", "Festival de Musique Afrobeat International", "Jazz à Ouaga", "Semaine nationale de la culture"]},
    {"q": "Djenné mosquée Mali", "relevant": ["Villes anciennes de Djenné", "Grande mosquée de Djenné", "Djenné"]},
    {"q": "cathédrale Ouagadougou", "relevant": ["Cathédrale de l'Immaculée-Conception de Ouagadougou"]},
    {"q": "parc national W Niger", "relevant": ["Parc national du W du Niger", "Arly-Singou"]},
    {"q": "festival théâtre marionnettes Ouagadougou", "relevant": ["Festival international de théâtre et de marionnettes de Ouagadougou"]},
    {"q": "Saint-Louis Sénégal patrimoine", "relevant": ["Saint-Louis (Sénégal)", "Île de Saint-Louis"]},
    {"q": "artisanat culture tradition Afrique Ouest", "relevant": ["Salon international de l'artisanat de Ouagadougou", "Semaine nationale de la culture", "Culture du Burkina Faso"]},
    {"q": "SIAO salon artisanat Ouagadougou", "relevant": ["SIAO"]},
    {"q": "baobab sacré Burkina Faso", "relevant": ["Baobab sacré de Toumousseni"]},
    {"q": "mémorial monument héros Burkina", "relevant": ["Monument des Martyrs", "Monument aux Héros nationaux", "Mémorial Thomas-Sankara"]},
    {"q": "tourisme nature Bénin parc Pendjari", "relevant": ["Parc national de la Pendjari"]},
    {"q": "masques traditions culturelles", "relevant": ["Festival des masques et marionnettes de Markala", "Festival Dilembu au Gulmu"]},
    {"q": "Laongo sculpture granite", "relevant": ["Laongo-Yanga"]},
    {"q": "lac rose Sénégal tourisme", "relevant": ["Lac Rose"]},
    {"q": "île Gorée esclavage Sénégal", "relevant": ["Île de Gorée", "Maison des Esclaves", "Musée historique du Sénégal à Gorée"]},
    {"q": "festival jazz musique Ouaga", "relevant": ["Jazz à Ouaga", "Festival de Musique Afrobeat International"]},
    {"q": "Aires protégées Burkina Faso nature", "relevant": ["Aires protégées du Burkina Faso", "Parc national des Deux Balés", "Réserve totale de faune d'Arly"]},
    {"q": "musée ethnographie Bobo-Dioulasso", "relevant": ["Musée communal Sogossira Sanon"]},
    {"q": "patrimoine culturel immatériel tradition", "relevant": ["Espace culturel du yaaral et du degal", "Bolon", "Culture du Sénégal", "Culture du Burkina Faso"]},
    {"q": "ruines Loropéni patrimoine", "relevant": ["Ruines de Loropéni", "Loropéni"]},
    {"q": "Abomey musée Bénin patrimoine", "relevant": ["Musée historique d'Abomey"]},
]


def normalize_title(t: str) -> str:
    return " ".join(t.lower().split())


def dcg_at_k(relevances: list[int], k: int) -> float:
    return sum((2**rel - 1) / math.log2(i + 2) for i, rel in enumerate(relevances[:k]))


def ndcg_at_k(ranked_rels: list[int], ideal_rels: list[int], k: int) -> float:
    denom = dcg_at_k(sorted(ideal_rels, reverse=True), k)
    if denom == 0:
        return 0.0
    return dcg_at_k(ranked_rels, k) / denom


def evaluate_model(engine: SearchEngine, ranking: str = "bm25", k: int = 10) -> dict[str, Any]:
    rows = []
    times = []
    for item in EVAL_SET:
        q = item["q"]
        relevant = {normalize_title(t) for t in item["relevant"]}
        results, ms = engine.search(q, top_k=k, ranking=ranking)
        times.append(ms)
        ranked_titles = [normalize_title(r.title) for r in results]
        # binaire 0/1 pour P/R/F1/MAP, binaire aussi pour nDCG (jeu simple)
        rels = [1 if t in relevant else 0 for t in ranked_titles]
        tp = sum(rels)
        p_at_5 = sum(rels[:5]) / 5.0
        p_at_k = tp / k
        recall = tp / len(relevant) if relevant else 0.0
        f1 = (2 * p_at_5 * recall / (p_at_5 + recall)) if (p_at_5 + recall) else 0.0
        # AP
        ap = 0.0
        hits = 0
        for i, rel in enumerate(rels, 1):
            if rel:
                hits += 1
                ap += hits / i
        ap = ap / len(relevant) if relevant else 0.0
        ndcg = ndcg_at_k(rels, [1] * len(relevant), k)
        rows.append({
            "query": q,
            "p_at_5": round(p_at_5, 3),
            "p_at_10": round(p_at_k, 3),
            "recall": round(recall, 3),
            "f1": round(f1, 3),
            "ap": round(ap, 3),
            "ndcg_at_10": round(ndcg, 3),
            "time_ms": round(ms, 2),
            "top_titles": [r.title for r in results[:5]],
            "relevant_found": tp,
            "relevant_total": len(relevant),
        })
    def avg(key: str) -> float:
        return round(statistics.mean(r[key] for r in rows), 4)
    return {
        "ranking": ranking,
        "nb_requetes": len(rows),
        "P@5": avg("p_at_5"),
        "P@10": avg("p_at_10"),
        "Recall": avg("recall"),
        "F1": avg("f1"),
        "MAP": avg("ap"),
        "nDCG@10": avg("ndcg_at_10"),
        "temps_moyen_ms": avg("time_ms"),
        "temps_median_ms": round(statistics.median(r["time_ms"] for r in rows), 2),
        "detail": rows,
    }


def main() -> None:
    docs = json.loads((DATA / "corpus.json").read_text(encoding="utf-8"))
    idx = InvertedIndex.load(DATA / "index.pkl")
    engine = SearchEngine(idx)

    print("=== Évaluation CultureTourisme IR ===")
    print(f"Corpus: {len(docs)} docs | index: {idx.N} docs, vocab={len(idx.postings)}")
    res_bm25 = evaluate_model(engine, ranking="bm25", k=10)
    res_tfidf = evaluate_model(engine, ranking="tfidf", k=10)

    summary = {"corpus": len(docs), "bm25": {k: v for k, v in res_bm25.items() if k != "detail"},
               "tfidf": {k: v for k, v in res_tfidf.items() if k != "detail"}}
    print(json.dumps(summary, ensure_ascii=False, indent=2))

    out = {"bm25": res_bm25, "tfidf": res_tfidf}
    (DATA / "evaluation.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\nDétail sauvegardé dans data/evaluation.json")

    # Affichage compact par requête (BM25)
    print("\n--- Détail par requête (BM25) ---")
    for r in res_bm25["detail"]:
        print(f"  P@5={r['p_at_5']:.2f} R={r['recall']:.2f} nDCG={r['ndcg_at_10']:.2f} | {r['query']}")


if __name__ == "__main__":
    main()
