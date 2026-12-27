# Déploiement pas à pas -- CultureTourisme IR

Objectif : obtenir une **URL publique fonctionnelle** à envoyer au professeur avec `docs/rapport.pdf`.
Aucun compte payant n'est nécessaire : **GitHub (gratuit) + Streamlit Community Cloud (gratuit)**.

> **Déploiement effectué :**
> - Dépôt : https://github.com/wendbenindo/ProjetMaster
> - Application : https://projetmaster-pzat377zbtn2aymxbabwdg.streamlit.app/

---

## Étape 0 : Vérifier le dossier à publier

Depuis la racine du projet :

```powershell
Get-ChildItem -Recurse -File | Where-Object { $_.FullName -notlike '*__pycache__*' } | Select-Object FullName, Length
```

Fichiers **indispensables** présents :
- `app.py` (point d'entrée)
- `requirements.txt` (`streamlit>=1.69`, `pandas>=2.0`, `requests>=2.31`)
- `src/` (`collect.py`, `preprocess.py`, `index.py`, `search.py`, `evaluate.py`)
- `data/corpus.json`, `data/index.pkl`, `data/evaluation.json`, `data/corpus_stats.json`
- `assets/culture_background.jpg` (fond culturel)
- `docs/rapport.tex`, `docs/rapport.pdf`, `docs/figures/*.png`

Le fichier `data/_wiki_cache.json` (8 Mo) et les fichiers auxiliaires LaTeX sont exclus par `.gitignore` :
ils ne sont pas nécessaires au fonctionnement du moteur en ligne. Poids total à pousser : **environ 9 Mo**.

---

## Étape 1 : Créer le dépôt sur GitHub

1. Va sur <https://github.com/new> (connecte-toi à ton compte).
2. **Repository name** : `culturetourisme-ir`
3. Choisis **Public** (indispensable pour Streamlit Cloud gratuit).
4. **Ne coche pas** « Add a README file », ni `.gitignore`, ni licence (le projet en contient déjà une).
5. Clique sur **Create repository**.
6. Copie l'URL HTTPS affichée, de la forme :
   `https://github.com/<TON_PSEUDO>/culturetourisme-ir.git`

---

## Étape 2 : Pousser le projet depuis Windows

Ouvre **PowerShell** dans le dossier du projet puis exécute, en remplaçant `<TON_PSEUDO>` :

```powershell
cd "C:\Personal\MASTER PROGRAM\Master2\Recherche Information DR KISITO\ProjetMaster"

git init
git add .
git commit -m "CultureTourisme IR: moteur BM25, interface Streamlit et rapport LaTeX"
git branch -M main
git remote add origin https://github.com/<TON_PSEUDO>/culturetourisme-ir.git
git push -u origin main
```

Si GitHub te demande une authentification :
- utilise **GitHub Personal Access Token** comme mot de passe,
  ou installe GitHub Desktop / `gh auth login`,
  ou connecte-toi avec le bouton « Sign in with browser » si proposé.

Vérification : rafraîchis la page GitHub, tu dois voir `app.py`, `src/`, `data/`, `assets/`, `docs/`, `requirements.txt`.

---

## Étape 3 : Créer l'application sur Streamlit Community Cloud

1. Va sur <https://share.streamlit.io/>.
2. Clique sur **Sign in** → **Continue with GitHub** → autorise l'accès.
3. Clique sur **New app**.
4. Remplis le formulaire :
   - **Repository** : `<TON_PSEUDO>/culturetourisme-ir`
   - **Branch** : `main`
   - **Main file path** : `app.py`
5. (Optionnel) **Advanced settings** :
   - Python version : `3.11` ou `3.12`
   - `requirements.txt` est détecté automatiquement à la racine.
6. Clique sur **Deploy**.

La compilation prend 1 à 3 minutes. Tu obtiens une URL de la forme :

```
https://culturetourisme-ir-<TON_PSEUDO>.streamlit.app
```

---

## Étape 4 : Tester l'URL publique

Ouvre l'URL et vérifie :
- l'accueil s'affiche avec le champ de recherche et le fond culturel ;
- taper `FESPACO` affiche les résultats **automatiquement** sans Entrée ;
- cliquer sur l'icône loupe relance la recherche ;
- le bouton **Lire le document** ouvre le texte complet ;
- les onglets **Évaluation** et **À propos** fonctionnent.

Requêtes de contrôle rapide :

| Requête | Résultat attendu |
|---|---|
| `mosquée bobo-dioulasso` | *Mosquée de Dioulasso-bâ* en 1er |
| `quelles sont les sites touristiques au Burkina Faso ?` | Top 10 sur le tourisme burkinabè |
| `festival AND cinéma` | Documents contenant les deux mots |
| `parc national -Burkina` | Parcs hors Burkina Faso |
| `"grande mosquée"` | Expression exacte |

---

## Étape 5 : Envoi au professeur

Envoie un mail à **kisito@ujkz.bf** contenant :
1. le **rapport** `docs/rapport.pdf` en pièce jointe ;
2. **l'URL publique** du moteur ;
3. une courte phrase de présentation (domaine, modèle BM25, 300 documents, évaluation).

---

## Dépannage

| Problème | Solution |
|---|---|
| `FileNotFoundError: Index ou corpus manquant` | Vérifie que `data/corpus.json` est bien poussé ; `app.py` reconstruit `index.pkl` automatiquement s'il est absent. |
| `ModuleNotFoundError: No module named 'src'` | Impossible normalement : `app.py` insère le dossier racine dans `sys.path`. Vérifie que `src/` est poussé. |
| Erreur `live` inattendu sur `st.text_input` | La version de Streamlit est trop ancienne : `requirements.txt` doit contenir `streamlit>=1.69`. |
| Le fond culturel ne s'affiche pas | Vérifie la présence de `assets/culture_background.jpg` dans le dépôt. |
| Application en veille après inactivité | Streamlit Cloud gratuit met en veille ; le premier accès réveille l'app en quelques secondes (prévoir un test avant la soutenance). |
| Push refusé (repo créé avec un README) | Lance `git pull --rebase origin main` puis `git push -u origin main`. |
