# CultureTourisme IR

Moteur de recherche d'information vertical sur les **sites touristiques et le patrimoine culturel du Burkina Faso et d'Afrique de l'Ouest**.

Projet réalisé dans le cadre du cours *Recherche d'Information (IR)* — Master SIR M1S1, UJKZ (2026) — Dr Kiswendsida Kisito Kaboré.

**Moteur en ligne :** https://projetmaster-pzat377zbtn2aymxbabwdg.streamlit.app/  
**Dépôt source :** https://github.com/wendbenindo/ProjetMaster  
**Rapport :** [`docs/rapport.pdf`](docs/rapport.pdf) (source LaTeX : `docs/rapport.tex`)

## Fonctionnalités
- Collecte d'un corpus thématique (Wikipédia FR) via l'API MediaWiki
- Prétraitement français : normalisation, stopwords, stemming léger
- Index inversé **maison** (postings + positions, df/idf)
- Ranking **BM25** (principal) et **TF-IDF** (baseline)
- Requêtes : termes libres, `"expression exacte"`, `AND`, `NOT` / `-terme`
- Filtres : pays / type de site
- Accueil centré sur la **fonction principale** : barre de recherche façon Edge (icône de recherche + recherche automatique pendant la saisie), exemples cliquables, filtres repliés
- Interface sans emoji : icônes vectorielles SVG / Material Symbols uniquement, fond culturel (Mosquée de Dioulasso-bâ)
- Extraits (snippets) avec surlignage des termes + **bouton « Lire le document »** affichant le texte complet dans l'application
- Évaluation : P@5, P@10, Rappel, F1, MAP, nDCG@10, temps de réponse
- Interface web **Streamlit** (déployable en URL publique)

## Structure
```
.
├── docs/
│   ├── rapport.tex         # Rapport LaTeX (6 sections exigées + annexes)
│   ├── rapport.pdf         # Version compilée (15 pages)
│   └── figures/            # Captures de l'application insérées dans le rapport
├── app.py                  # Interface Streamlit
├── requirements.txt
├── assets/
│   └── culture_background.jpg  # Fond culturel (Mosquée de Dioulasso-bâ, EKokou, CC BY-SA 4.0)
├── data/
│   ├── corpus.json         # Corpus (documents + métadonnées)
│   ├── corpus_stats.json
│   ├── index.pkl           # Index inversé (généré)
│   └── evaluation.json     # Résultats d'évaluation
└── src/
    ├── collect.py          # Collecte du corpus (API MediaWiki)
    ├── preprocess.py       # Tokenisation / stopwords / stemming
    ├── index.py            # Index inversé + BM25/TF-IDF
    ├── search.py           # Parsing de requêtes + ranking + snippets
    └── evaluate.py         # Protocole d'évaluation (P/R/F1/MAP/nDCG)
```

## Installation
```bash
pip install -r requirements.txt
```

## Exécution locale
```bash
# 1. (Optionnel) reconstruire le corpus
python src/collect.py --max-docs 300

# 2. (Optionnel) reconstruire l'index
python -c "import json,sys; sys.path.insert(0,'src'); from index import InvertedIndex; docs=json.load(open('data/corpus.json',encoding='utf-8')); i=InvertedIndex().build(docs); i.save(); print(i.stats())"

# 3. (Optionnel) relancer l'évaluation
python src/evaluate.py

# 4. Lancer l'application
streamlit run app.py
```

## Déploiement (URL publique)
1. Pousser ce dossier sur un dépôt GitHub (inclure `data/corpus.json` et `data/index.pkl`).
2. Sur [Streamlit Community Cloud](https://share.streamlit.io/), créer une app pointant sur `app.py`.
3. L'URL publique obtenue est à remettre avec le rapport.

## Évaluation (résumé)
Sur 30 requêtes thématiques (qrels manuels), 300 documents :
- **BM25** : P@5=0.33, Rappel=0.83, F1=0.45, MAP=0.69, nDCG@10=0.79
- **TF-IDF** (baseline) : P@5=0.30, Rappel=0.82, F1=0.42, MAP=0.64, nDCG@10=0.73

## Auteurs
Projet Master SIR — UJKZ.  
Remise : rapport + URL à `kisito@ujkz.bf`.
