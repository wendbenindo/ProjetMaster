"""Préprocessing français "maison" pour le moteur CultureTourisme IR.

Étapes :
  1. Normalisation Unicode (NFKD), mise en minuscules, suppression des accents
  2. Découpage en tokens alphanumériques (apostrophes / tirets → séparateurs)
  3. Suppression des mots vides français (stopwords)
  4. Stemming léger par règles suffixales (sans dépendance externe)
"""

from __future__ import annotations

import re
import unicodedata

STOPWORDS_FR: frozenset[str] = frozenset("""
a ai aient ait alors apres aussi au aucun aucune aux avant avec avoir
autre autres
bien bon
c ca car ce cela celle celles celui cependant ces cet cette ceux
chaque ci comme comment
d dans de deja des depuis deux donc dont du
elle elles en encore entre environ es est et etaient etait etant ete
etes etre eu eue eues eus eux
fait faire faits font
grand grande
haut hors
i ici il ils
j je
l la le les leur leurs lui
ma mais me meme memes mes moins moi mon mot mots
n ne ni nom notamment notre nous nouveau nouvelle
on ont ou ouest
par parce parfois parmi pas pendant peut plus plusieurs plupart pour pourquoi
pres presque puis
qu quand que quel quelle quelles quels qui quoi
s sa sans se selon ses seulement si situe situee six son sont sous souvent sur
t ta te tel telle temps tes toi ton toujours tous tout toute toutes tres trop
un une
va vers via voient voir vont votre vos vous
y
annee annees avril aout decembre fevrier janvier juillet juin mai mars novembre octobre septembre
article articles categorie categories lien liens page pages portail reference references voir
dont nomme nommee pays region ville
""".split())

# Suffixes traités du plus long au plus court, avec longueur minimale du radical
STEM_SUFFIXES: list[tuple[str, int]] = [
    ("ations", 5), ("ation", 4), ("ements", 5), ("ement", 4),
    ("ateurs", 5), ("ateur", 4), ("atrices", 5), ("atrice", 4),
    ("euses", 4), ("euse", 4), ("eurs", 4), ("eur", 4),
    ("ités", 4), ("ité", 4), ("iques", 4), ("ique", 4),
    ("ismes", 4), ("isme", 4), ("istes", 4), ("iste", 4),
    ("ables", 4), ("able", 4), ("ibles", 4), ("ible", 4),
    ("eurs", 4), ("eaux", 3), ("aux", 3),
    ("ments", 4), ("ment", 4),
    ("ances", 4), ("ence", 4), ("ences", 4), ("ance", 4),
    ("esses", 4), ("esse", 4), ("ours", 4),
    ("ions", 4), ("ies", 3), ("es", 3), ("s", 3), ("x", 3),
]

TOKEN_RE = re.compile(r"[a-z0-9]+", re.UNICODE)


def normalize(text: str, strip_accents: bool = True) -> str:
    """Minuscule, NFKD et (optionnellement) suppression des diacritiques."""
    text = text.lower().replace("œ", "oe").replace("æ", "ae")
    if strip_accents:
        text = unicodedata.normalize("NFKD", text)
        text = "".join(c for c in text if not unicodedata.combining(c))
    return text


def stem(word: str) -> str:
    """Stemming suffixal léger pour le français (règles maison)."""
    if len(word) <= 4:
        return word
    for suffix, min_stem in STEM_SUFFIXES:
        if word.endswith(suffix) and len(word) - len(suffix) >= min_stem:
            rad = word[: -len(suffix)]
            # Évite les collisions grossières : 'ment' de 'parlement', 'aire', etc.
            if suffix in ("ment", "ments") and rad.endswith(("parle", "gouverne", "departe")):
                return word
            return rad
    return word


# Mots vides ajoutés après stemming (formes stemmées de bruit Wikipédia/français courant)
POST_STEM_STOPWORDS: frozenset[str] = frozenset("""
not refer extern voir egal egalement ainsi appel appel appelation
situ trouvr trouver comprendr comprendr
""".split())


def tokenize(
    text: str,
    stem_tokens: bool = True,
    strip_accents: bool = True,
    remove_stopwords: bool = True,
) -> list[str]:
    """Retourne la liste des tokens normalisés d'un texte."""
    norm = normalize(text, strip_accents=strip_accents)
    tokens = TOKEN_RE.findall(norm)
    if remove_stopwords:
        tokens = [t for t in tokens if t not in STOPWORDS_FR and len(t) > 1]
    else:
        tokens = [t for t in tokens if len(t) > 1]
    if stem_tokens:
        tokens = [stem(t) for t in tokens]
        if remove_stopwords:
            tokens = [t for t in tokens if t not in POST_STEM_STOPWORDS and len(t) > 2]
    return tokens


def tokenize_with_offsets(text: str) -> list[tuple[str, int, int]]:
    """Tokens normalisés (non stemmés) avec positions caractères dans le texte original.

    Utile pour construire les extraits surlignés (snippets) sans perdre l'orthographe.
    """
    out: list[tuple[str, int, int]] = []
    for m in re.finditer(r"[^\W_]+", text, re.UNICODE):
        raw = m.group()
        norm = normalize(raw, strip_accents=True)
        if norm in STOPWORDS_FR or len(norm) <= 1:
            continue
        out.append((norm, m.start(), m.end()))
    return out
