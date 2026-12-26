"""Collecte et constitution du corpus CultureTourisme IR.

Sources : API MediaWiki (fr.wikipedia.org), avec filtrage thématique et
enrichissement en métadonnées (pays, type de site) pour l'indexation et
les filtres du moteur.

Usage :
    python src/collect.py
    python src/collect.py --max-docs 350
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
from collections import Counter, deque
from pathlib import Path
from typing import Any

import requests

try:
    sys.stdout.reconfigure(encoding="utf-8")
except AttributeError:
    pass

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
CACHE_FILE = DATA / "_wiki_cache.json"
CORPUS_FILE = DATA / "corpus.json"
STATS_FILE = DATA / "corpus_stats.json"

API = "https://fr.wikipedia.org/w/api.php"
HEADERS = {
    "User-Agent": "IRMasterProject/1.0 (projet Master SIR UJKZ; contact: kisito@ujkz.bf)"
}
SESSION = requests.Session()
SESSION.headers.update(HEADERS)

# Requêtes de recherche plein texte (découverte large)
SEARCH_QUERIES = [
    '"patrimoine culturel" "Burkina Faso"',
    '"site touristique" "Burkina Faso"',
    '"monument" "Burkina Faso"',
    'musée "Burkina Faso"',
    'festival "Burkina Faso"',
    '"parc national" "Burkina Faso"',
    '"patrimoine mondial" "Afrique de l\'Ouest"',
    '"patrimoine" "Mali" UNESCO',
    '"patrimoine" "Sénégal" UNESCO',
    '"site touristique" Sénégal',
    '"site touristique" Mali',
    '"site touristique" "Côte d\'Ivoire"',
    '"patrimoine culturel" "Afrique de l\'Ouest"',
    '"patrimoine" "Niger" UNESCO',
    '"patrimoine" "Bénin" UNESCO',
    '"patrimoine" "Togo" UNESCO',
    '"patrimoine" "Guinée" UNESCO',
    '"FESPACO"',
    'incategory:"Festival au Burkina Faso"',
    'incategory:"Musée au Burkina Faso"',
    'incategory:"Parc national au Burkina Faso"',
    'incategory:"Tourisme au Burkina Faso"',
]

# Catégories + expansion d'un niveau de sous-catégories
SEED_CATEGORIES = [
    "Patrimoine au Burkina Faso",
    "Musée au Burkina Faso",
    "Festival au Burkina Faso",
    "Parc national au Burkina Faso",
    "Site touristique au Burkina Faso",
    "Tourisme au Burkina Faso",
    "Monument historique au Burkina Faso",
    "Patrimoine mondial au Mali",
    "Patrimoine mondial au Sénégal",
    "Patrimoine mondial au Bénin",
    "Patrimoine mondial au Niger",
    "Patrimoine mondial en Côte d'Ivoire",
    "Tourisme au Sénégal",
    "Tourisme au Mali",
    "Aire protégée en Afrique de l'Ouest",
]

# Pages incontournables pour garantir la couverture du domaine
SEED_TITLES = [
    "Festival panafricain du cinéma et de la télévision de Ouagadougou",
    "Grande Mosquée de Dioulasso-bâ",
    "Musée national du Burkina Faso",
    "Musée de Manéga",
    "Palais de Tilaka",
    "Parc national du W du Niger",
    "Parc national d'Arly",
    "Parc national de la Pendjari",
    "Réserve nationale de Nazinga",
    "Laongo",
    "Pics de Sindou",
    "Aires protégées du Burkina Faso",
    "Mosquée de Larabanga",
    "Tombouctou",
    "Djenné",
    "Grande Mosquée de Djenné",
    "Saint-Louis (Sénégal)",
    "Île de Gorée",
    "Lac Rose",
    "Cercles mégalithiques de Sénégambie",
    "Parc national du Niokolo-Koba",
    "Parc national des Îles de Saloum",
    "Palais royaux d'Abomey",
    "Festival international de théâtre et de marionnettes de Ouagadougou",
    "Semaine nationale de la culture",
    "Salon international de l'artisanat de Ouagadougou",
    "Musée des civilisations noires",
    "Cathédrale de l'Immaculée-Conception de Ouagadougou",
    "Palais de la nation (Burkina Faso)",
    "Place de la Nation (Ouagadougou)",
    "Monument des Martyrs (Ouagadougou)",
    "Mémorial du 15 octobre 1987",
    "Marché central de Ouagadougou",
    "Maison des Esclaves",
    "Ruines de Loropéni",
    "Jazz à Ouaga",
    "Fête de la musique au Burkina Faso",
    "Forêt classée du Kou",
    "Marché de Sankariaré",
    "Musée de la Musique (Ouagadougou)",
    "Cascades de Karfiguéla",
    "Dômes de Fabédougou",
    "Réserve totale de faune d'Arly",
    "Parc national des Deux Balés",
    "Île de Saint-Louis",
    "Musée historique du Sénégal à Gorée",
    "Musée communal Sogossira Sanon",
    "Site de sculpture sur granite de Laongo",
]

# Titres à inclure en priorité si présents dans le cache (cœur du domaine)
FORCE_INCLUDE = {
    "Mosquée de Dioulasso-bâ", "Grande Mosquée de Bobo-Dioulasso",
    "Maison des Esclaves", "Île de Gorée", "Lac Rose", "Tombouctou", "Djenné",
    "Grande mosquée de Djenné", "Villes anciennes de Djenné",
    "Saint-Louis (Sénégal)", "Cathédrale de l'Immaculée-Conception de Ouagadougou",
    "Musée national du Burkina Faso", "Musée de Manéga", "Musée de la Musique (Ouagadougou)",
    "Festival panafricain du cinéma et de la télévision de Ouagadougou",
    "Festival international de théâtre et de marionnettes de Ouagadougou",
    "Parc national du W du Niger", "Parc national de la Pendjari",
    "Réserve totale de faune d'Arly", "Parc national des Deux Balés",
    "Aires protégées du Burkina Faso", "Baobab sacré de Toumousseni",
    "Loropéni", "Mémorial Thomas-Sankara", "Monument des Martyrs",
    "Monument aux Héros nationaux", "Laongo-Yanga",
    "Parc national du Niokolo-Koba", "Île de Saint-Louis",
    "Musée historique du Sénégal à Gorée", "Histoire de l'île de Gorée",
}

COUNTRY_KEYWORDS: dict[str, list[str]] = {
    "Burkina Faso": [
        "burkina faso", "burkinabè", "burkinabe", "ouagadougou", "bobo-dioulasso",
        "fada n'gourma", "koudougou", "ouahigouya", "banfora", "gaoua", "kaya",
        "dédougou", "dori", "tenkodogo", "ziniaré", "manga", "solenso", "solonzo",
        "haute-volta", "voltaïque", "cascade", "sindou", "laongo", "nazinga",
        "tilaka", "manéga",
    ],
    "Mali": [
        "mali", "malien", "bamako", "tombouctou", "djenné", "ségou", "mopti",
        "sikasso", "kayes", "gao", "kidal", "san (mali)", "fespaco",
    ],
    "Sénégal": [
        "sénégal", "senegal", "sénégalais", "dakar", "saint-louis", "gorée",
        "thiès", "kaolack", "ziguinchor", "touba", "lac rose", "saloum",
        "casamance", "sénégambie",
    ],
    "Côte d'Ivoire": [
        "côte d'ivoire", "cote d'ivoire", "ivoirien", "abidjan", "yamoussoukro",
        "bouaké", "korhogo", "man (côte d'ivoire)", "san-pédro", "grand-bassam",
    ],
    "Niger": [
        "niger", "nigérien", "niamey", "zinder", "maradi", "agadez", "tahoua",
        "diffa", "w du Niger",
    ],
    "Bénin": [
        "bénin", "benin", "béninois", "cotonou", "porto-novo", "abomey",
        "ouidah", "ganvié", "parakou", "natitingou", "dahomey",
    ],
    "Togo": ["togo", "togolais", "lomé", "kara (togo)", "sokodé", "atakpamé"],
    "Guinée": ["guinée", "guinee", "guinéen", "conakry", "kindia", "labé", "kankan"],
    "Ghana": ["ghana", "ghanéen", "accra", "kumasi", "cape coast", "elmina"],
    "Gambie": ["gambie", "banjul", "serekunda"],
    "Mauritanie": ["mauritanie", "nouakchott", "ouadane", "chinguetti", "tichitt"],
    "Cap-Vert": ["cap-vert", "praia", "mindelo"],
    "Sierra Leone": ["sierra leone", "freetown"],
    "Liberia": ["liberia", "monrovia"],
    "Afrique de l'Ouest": ["afrique de l'ouest", "afrique occidentale", "sénégambie", "sahel"],
}

THEME_KEYWORDS = [
    "patrimoine", "touristique", "tourisme", "monument", "musée", "museo",
    "festival", "parc national", "réserve", "mosquée", "cathédrale", "église",
    "palais", "fort", "citadelle", "tombeau", "site historique", "site archéologique",
    "site classé", "inscrit au patrimoine", "unesco", "architecture", "culturel",
    "culturelle", "cultures", "biens culturels", "arts", "artisanat", "danse",
    "musique", "griot", "mégalithe", "pyramide", "mausolée", "marché", "médina",
    "kasbah", "baobab", "lac", "chutes", "grotte", "plage", "île", "réserve naturelle",
    "exposition", "biennale", "carrefour", "mémorial", "statue", "place",
]

EXCLUDE_TITLE_PREFIXES = (
    "liste de", "liste du", "liste des", "liste d'", "catégorie:",
    "discussion:", "wikipédia:", "portail:", "modèle:", "fichier:",
)

# Indicateurs forts d'un "site / objet culturel ou touristique", exigés dans
# le titre ou le chapeau de l'article (évite les biographies, films, années…)
SITE_KEYWORDS = [
    "monument", "site", "mosquée", "cathédrale", "église", "palais", "fort",
    "citadelle", "tombeau", "mausolée", "mégalithe", "musée", "parc national",
    "réserve", "aire protégée", "festival", "biennale", "salon", "patrimoine",
    "unesco", "classé", "inscrit", "touristique", "tourisme", "médina",
    "quartier", "place", "statue", "mémorial", "baobab", "grotte", "chutes",
    "lac", "île", "tombouctou", "djenné", "gorée", "saint-louis", "architecture",
    "soudanaise", "culturel", "culturelle", "arts", "artisanat", "danse",
]

EXCLUDE_TITLE_PATTERNS = [
    re.compile(r"^\d{3,4}\s+(au|en)\s+"),   # « 1991 au cinéma »
    re.compile(r"\((film|roman|album|chanson|peinture|série|documentaire)\)", re.I),
    re.compile(r"^(Prise|Bataille|Siège|Trai[tt]é|Guerre|Massacre|Conquête)\s+(de|du|des|d')\s+", re.I),
]


def api_get(params: dict[str, Any], tries: int = 5) -> dict[str, Any]:
    """Appel API avec reprises exponentielle sur erreurs réseau / 429 / 5xx."""
    for i in range(tries):
        try:
            r = SESSION.get(API, params={**params, "format": "json"}, timeout=30)
            if r.status_code == 429 or r.status_code >= 500:
                raise RuntimeError(f"HTTP {r.status_code}")
            r.raise_for_status()
            return r.json()
        except Exception as exc:  # noqa: BLE001
            if i == tries - 1:
                print(f"  [warn] échec API ({params.get('action')}): {exc}")
                return {}
            time.sleep(1.2 * (i + 1))
    return {}


def load_cache() -> dict[str, Any]:
    if CACHE_FILE.exists():
        return json.loads(CACHE_FILE.read_text(encoding="utf-8"))
    return {"pages": {}, "seen_links": []}


def save_cache(cache: dict[str, Any]) -> None:
    DATA.mkdir(parents=True, exist_ok=True)
    CACHE_FILE.write_text(json.dumps(cache, ensure_ascii=False), encoding="utf-8")


def discover_titles() -> list[str]:
    """Récolte des titres candidats par recherche, catégories et expansion de liens."""
    titles: set[str] = set(SEED_TITLES)
    print("[1/3] Découverte par recherche plein texte...")
    for q in SEARCH_QUERIES:
        d = api_get({
            "action": "query", "list": "search",
            "srsearch": q, "srlimit": "50", "srnamespace": "0",
        })
        for h in d.get("query", {}).get("search", []):
            titles.add(h["title"])
        time.sleep(0.12)

    print("[2/3] Découverte par catégories...")
    queue = deque(SEED_CATEGORIES)
    done_cats: set[str] = set()
    while queue and len(done_cats) < 60:
        cat = queue.popleft()
        if cat in done_cats:
            continue
        done_cats.add(cat)
        d = api_get({
            "action": "query", "list": "categorymembers",
            "cmtitle": "Catégorie:" + cat, "cmlimit": "500",
        })
        for m in d.get("query", {}).get("categorymembers", []):
            if m["ns"] == 0:
                titles.add(m["title"])
            elif m["ns"] == 14 and len(done_cats) + len(queue) < 60:
                sub = m["title"].replace("Catégorie:", "", 1)
                if not any(x in sub.lower() for x in ("wikipédia", "maintenir", "homonymie", "date de", "article")):
                    queue.append(sub)
        time.sleep(0.1)

    print(f"  → {len(titles)} titres candidats (avant expansion de liens)")
    return sorted(titles)


def fetch_pages(titles: list[str], cache: dict[str, Any]) -> None:
    """Récupère les extraits plein texte + catégories, avec cache incrémental.

    Une page par requête : l'API MediaWiki limite la taille des extraits par
    réponse (excontinue), ce qui rend le batching de extracts non fiable.
    """
    todo = [t for t in titles
            if t not in cache["pages"] or (not cache["pages"][t].get("missing")
                                           and not cache["pages"][t].get("text"))]
    print(f"[3/3] Récupération de {len(todo)} pages (cache: {len(cache['pages'])})...")
    for i, title in enumerate(todo, 1):
        d = api_get({
            "action": "query",
            "titles": title,
            "prop": "extracts|categories",
            "explaintext": "1",
            "exsectionformat": "plain",
            "exlimit": "1",
            "cllimit": "max",
            "redirects": "1",
        })
        for p in d.get("query", {}).get("pages", {}).values():
            if "missing" in p:
                cache["pages"][title] = {"missing": True}
                continue
            cache["pages"][p["title"]] = {
                "title": p.get("title", ""),
                "text": p.get("extract", ""),
                "categories": [c["title"].replace("Catégorie:", "", 1)
                               for c in p.get("categories", [])],
                "url": "https://fr.wikipedia.org/wiki/" + p["title"].replace(" ", "_"),
            }
        if i % 25 == 0 or i == len(todo):
            print(f"  {i}/{len(todo)} pages")
            save_cache(cache)
        time.sleep(0.05)
    save_cache(cache)


def classify(text: str, title: str) -> tuple[str, str]:
    """Retourne (pays, type) à partir du texte et du titre."""
    low = (title + " " + text[:3000]).lower()
    countries = [c for c, kws in COUNTRY_KEYWORDS.items()
                 if any(re.search(r"(?<![a-zà-ÿ])" + re.escape(k) + r"(?![a-zà-ÿ])", low)
                        for k in kws)]
    # Priorité aux pays explicitement cités dans le titre
    title_low = title.lower()
    for c, kws in COUNTRY_KEYWORDS.items():
        if any(k in title_low for k in kws) and c in countries:
            countries.remove(c)
            countries.insert(0, c)
    country = countries[0] if countries else "Afrique de l'Ouest"

    type_rules = [
        ("Festival & événement", ["festival", "biennale", "salon", "fespaco", "siao", "masa", "carrefour"]),
        ("Parc & nature", ["parc national", "parc naturel", "parc archéologique", "réserve", "aire protégée", "forêt classée", "lac", "chutes", "grotte", "baobab", "massif", "delta", "îles"]),
        ("Monument & site historique", ["monument", "mosquée", "cathédrale", "palais", "fort", "citadelle", "tombeau", "mausolée", "site archéologique", "site historique", "mégalithe", "mémorial", "statue", "place"]),
        ("Musée & culture", ["musée", "galerie", "exposition", "centre culturel", "artisanat", "griot", "balafon", "tissage", "batik"]),
        ("Ville & quartier historique", ["médina", "quartier", "cité", "village", "commune"]),
        ("Patrimoine culturel", ["patrimoine", "tradition", "cuisine", "architecture", "culture"]),
    ]
    title_low = title.lower()
    lead = (title + " " + text[:700]).lower()
    low_all = (title + " " + text).lower()
    # 1) Le titre est le signal le plus fiable
    for label, kws in type_rules:
        if any(k in title_low for k in kws):
            return country, label
    # 2) À défaut, le corps du document avec des mots-clés plus stricts
    body_rules = [
        ("Festival & événement", ["festival", "biennale", "fespaco"]),
        ("Parc & nature", ["parc national", "aire protégée", "réserve naturelle"]),
        ("Monument & site historique", ["monument historique", "site classé", "inscrit au patrimoine", "mosquée", "palais", "tombeau", "mémorial"]),
        ("Musée & culture", ["musée", "centre culturel", "exposition"]),
        ("Patrimoine culturel", ["patrimoine culturel", "patrimoine mondial", "tradition"]),
    ]
    # Les festivals ne sont retenus sur le corps que s'ils apparaissent tôt (lead)
    for label, kws in body_rules:
        hay = lead if label == "Festival & événement" else low_all
        if any(k in hay for k in kws):
            return country, label
    return country, "Patrimoine culturel"


def build_corpus(cache: dict[str, Any], max_docs: int) -> list[dict[str, Any]]:
    candidates: list[dict[str, Any]] = []
    for title, p in cache["pages"].items():
        if p.get("missing"):
            continue
        t = title.lower().strip()
        text = re.sub(r"\n{3,}", "\n\n", (p.get("text") or "").strip())
        if any(t.startswith(pref) for pref in EXCLUDE_TITLE_PREFIXES):
            continue
        if any(pat.search(title) for pat in EXCLUDE_TITLE_PATTERNS):
            continue
        if len(text) < 250:
            continue
        lead = (title + " " + text[:700]).lower()
        if not any(k in lead for k in SITE_KEYWORDS):
            continue
        if not any(k in lead for k in sum(COUNTRY_KEYWORDS.values(), [])):
            continue
        country, stype = classify(text, title)
        if len(text) > 10000:
            text = text[:10000].rsplit(" ", 1)[0] + "..."
        title_hit = any(k in t for k in SITE_KEYWORDS)
        candidates.append({
            "title": title,
            "text": text,
            "url": p.get("url", ""),
            "categories": p.get("categories", [])[:15],
            "country": country,
            "type": stype,
            "_rank": (0 if title_hit else 1, 0 if country == "Burkina Faso" else 1, t),
        })
    candidates.sort(key=lambda d: d["_rank"])

    # Priorité : documents cœur de domaine (FORCE_INCLUDE)
    selected: list[dict[str, Any]] = []
    chosen: set[str] = set()
    for d in candidates:
        if d["title"] in FORCE_INCLUDE and len(selected) < max_docs:
            selected.append(d)
            chosen.add(d["title"])

    # Sélection équilibrée : max 60 % Burkina Faso, max 28 % festivals
    n_bf = sum(1 for d in selected if d["country"] == "Burkina Faso")
    n_fest = sum(1 for d in selected if d["type"] == "Festival & événement")
    for d in candidates:
        if len(selected) >= max_docs:
            break
        if d["title"] in chosen:
            continue
        is_bf = d["country"] == "Burkina Faso"
        is_fest = d["type"] == "Festival & événement"
        if is_bf and n_bf >= int(0.60 * max_docs):
            continue
        if is_fest and n_fest >= int(0.28 * max_docs):
            continue
        selected.append(d)
        chosen.add(d["title"])
        n_bf += int(is_bf)
        n_fest += int(is_fest)
    # Complétion si les quotas ont laissé des places
    if len(selected) < max_docs:
        for d in candidates:
            if len(selected) >= max_docs:
                break
            if d["title"] not in chosen:
                selected.append(d)
                chosen.add(d["title"])
    for i, d in enumerate(selected, 1):
        d.pop("_rank", None)
        d["id"] = f"d{i:04d}"
    return selected


def main() -> None:
    parser = argparse.ArgumentParser(description="Construit le corpus CultureTourisme IR")
    parser.add_argument("--max-docs", type=int, default=350)
    parser.add_argument("--refresh", action="store_true", help="ignore le cache")
    args = parser.parse_args()

    DATA.mkdir(parents=True, exist_ok=True)
    cache = {"pages": {}, "seen_links": []} if args.refresh else load_cache()
    titles = discover_titles()
    fetch_pages(titles, cache)
    docs = build_corpus(cache, args.max_docs)

    CORPUS_FILE.write_text(json.dumps(docs, ensure_ascii=False, indent=2), encoding="utf-8")
    stats = {
        "nb_documents": len(docs),
        "total_mots": sum(len(d["text"].split()) for d in docs),
        "par_pays": dict(Counter(d["country"] for d in docs)),
        "par_type": dict(Counter(d["type"] for d in docs)),
        "pages_cache": len(cache["pages"]),
    }
    STATS_FILE.write_text(json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\n=== Corpus généré ===")
    print(json.dumps(stats, ensure_ascii=False, indent=2))
    print("Exemples :", [d["title"] for d in docs[:8]])


if __name__ == "__main__":
    main()
