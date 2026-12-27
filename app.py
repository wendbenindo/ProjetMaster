"""Application Streamlit : moteur de recherche CultureTourisme IR.

Lancement local :
    streamlit run app.py
"""

from __future__ import annotations

import base64
import json
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from index import InvertedIndex  # noqa: E402
from search import SearchEngine  # noqa: E402

DATA = ROOT / "data"
CORPUS_FILE = DATA / "corpus.json"
INDEX_FILE = DATA / "index.pkl"
EVAL_FILE = DATA / "evaluation.json"
BACKGROUND_FILE = ROOT / "assets" / "culture_background.jpg"

EXAMPLES = [
    ("mosquée bobo-dioulasso", "Monuments & architecture", "landmark"),
    ("festival cinéma Ouagadougou FESPACO", "Festivals & événements", "film"),
    ("parc national faune Burkina Faso", "Parcs & réserves", "nature"),
    ("patrimoine UNESCO Sénégal Gorée", "Patrimoine ouest-africain", "heritage"),
]

# Icônes vectorielles (SVG) : aucun emoji dans l'interface.
SVG_PATHS = {
    "search": '<circle cx="11" cy="11" r="7"/><path d="m20 20-3.6-3.6"/>',
    "landmark": '<path d="M3 21h18M5 21V10l7-5 7 5v11M9 21v-6h6v6"/>',
    "film": '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M7 4v16M17 4v16M3 9h4M3 15h4M17 9h4M17 15h4"/>',
    "nature": '<path d="M12 21v-8m0 0c-4 0-7-2.5-7-6 0-2 1.5-3.5 3.5-3.5.5 0 1 .1 1.5.3C10 2 11 2 12 2s2 0 2 1.8c.5-.2 1-.3 1.5-.3 2 0 3.5 1.5 3.5 3.5 0 3.5-3 6-7 6Z"/>',
    "heritage": '<path d="M12 2 3 6v2h18V6l-9-4ZM5 10v8m4-8v8m6-8v8m4-8v8M3 21h18"/>',
    "document": '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8l-6-6Zm0 0v6h6M8 13h8M8 17h6"/>',
    "globe": '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3a15 15 0 0 1 0 18M12 3a15 15 0 0 0 0 18"/>',
}


def icon(name: str, size: int = 18, color: str = "currentColor") -> str:
    return (
        f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" '
        f'stroke="{color}" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" '
        f'aria-hidden="true">{SVG_PATHS[name]}</svg>'
    )


@st.cache_data(show_spinner=False)
def background_data_uri() -> str:
    if not BACKGROUND_FILE.exists():
        return ""
    return "data:image/jpeg;base64," + base64.b64encode(BACKGROUND_FILE.read_bytes()).decode("ascii")


@st.cache_resource(show_spinner=False)
def load_engine() -> tuple[SearchEngine, list[dict], dict]:
    if not INDEX_FILE.exists() or not CORPUS_FILE.exists():
        raise FileNotFoundError(
            "Index ou corpus manquant. Lancez d'abord : python src/collect.py && python -m src.index"
        )
    idx = InvertedIndex.load(INDEX_FILE)
    corpus = json.loads(CORPUS_FILE.read_text(encoding="utf-8"))
    eval_data = json.loads(EVAL_FILE.read_text(encoding="utf-8")) if EVAL_FILE.exists() else {}
    return SearchEngine(idx), corpus, eval_data


def ensure_index() -> tuple[SearchEngine, list[dict], dict]:
    """Construit l'index à la volée si besoin (utile au 1er déploiement Cloud)."""
    if not INDEX_FILE.exists() and CORPUS_FILE.exists():
        corpus = json.loads(CORPUS_FILE.read_text(encoding="utf-8"))
        idx = InvertedIndex().build(corpus)
        idx.save(INDEX_FILE)
    return load_engine()


def inject_css() -> None:
    bg = background_data_uri()
    bg_css = (
        f'background-image: linear-gradient(180deg, rgba(244,246,244,.70) 0%, '
        f'rgba(244,246,244,.88) 55%, rgba(244,246,244,.94) 100%), url("{bg}");'
        if bg else "background: #f4f6f4;"
    )
    st.markdown(
        f"""
        <style>
        /* --- Base + image de fond culturelle --- */
        .stApp {{ {bg_css}
                 background-size: cover; background-position: center top;
                 background-attachment: fixed; color: #1c2b27 !important;
                 color-scheme: light !important;
                 font-family: "Segoe UI", -apple-system, BlinkMacSystemFont, "Helvetica Neue", sans-serif; }}
        /* Sécurité : le thème clair est impose meme si le navigateur est en mode sombre */
        .stApp * {{ color-scheme: light !important; }}
        [data-testid="stAppViewContainer"], [data-testid="stHeader"], [data-testid="stSidebar"],
        [data-testid="stMarkdownContainer"], [data-testid="stCaptionContainer"],
        [data-testid="stExpander"], [data-testid="stExpanderDetails"],
        [data-testid="stRadio"], [data-testid="stSlider"], [data-testid="stMetric"],
        [data-testid="stDataFrame"], [data-testid="stVerticalBlockBorderWrapper"] {{
            color: #1c2b27 !important;
        }}
        [data-testid="stAppViewContainer"], [data-testid="stSidebar"] {{
            background-color: transparent !important;
        }}
        [data-testid="stExpanderDetails"], [data-testid="stAlert"], [data-testid="stInfo"],
        [data-testid="stWarning"], [data-testid="stSuccess"] {{
            background-color: rgba(234, 242, 237, .96) !important;
            color: #1c2b27 !important;
            border: 1px solid #d9e4dd !important;
        }}
        [data-testid="stExpander"] summary, [data-testid="stExpander"] button {{
            color: #1c2b27 !important;
        }}
        [data-baseweb="select"] > div, [data-baseweb="input"], [data-baseweb="popover"],
        [data-baseweb="menu"], [role="listbox"], [role="option"], [role="menu"],
        [data-testid="stTooltipContent"], [data-testid="stMainMenuPopover"],
        [data-testid="stSelectbox"] [data-baseweb="select"] > div,
        input, select, textarea {{
            background-color: #ffffff !important; color: #1c2b27 !important;
            border-color: #b9cec2 !important;
        }}
        [data-testid="stTextInput"] input {{ background: rgba(255, 255, 255, .97) !important; }}
        a, a:visited {{ color: #14493a; }}
        hr {{ border-color: #d9e4dd !important; }}
        ::selection {{ background: #cfe6d8; color: #123d31; }}
        .block-container {{ padding-top: 1.1rem; padding-bottom: 3rem; max-width: 1060px; }}
        #MainMenu, footer, [data-testid="stDeployButton"] {{ visibility: hidden; }}
        [data-testid="stHeader"] {{ background: transparent !important; }}

        /* --- Navigation --- */
        .stTabs [data-baseweb="tab-list"] {{
            gap: .3rem; border-bottom: 1px solid rgba(220,228,222,.9); background: transparent;
        }}
        .stTabs [data-baseweb="tab"] {{
            padding: .5rem 1.1rem; border-radius: 10px 10px 0 0;
            color: #4f625a; font-weight: 600; font-size: .9rem;
        }}
        .stTabs [aria-selected="true"] {{
            color: #123d31 !important; border-bottom: 2px solid #123d31;
            background: rgba(234,242,237,.92);
        }}

        /* --- En-tête --- */
        .hero {{
            background: linear-gradient(115deg, rgba(16,56,44,.93), rgba(28,92,72,.86));
            color: #fff; padding: 1.05rem 1.45rem; border-radius: 14px;
            margin-bottom: 1.15rem; backdrop-filter: blur(4px);
            box-shadow: 0 8px 22px rgba(16, 56, 44, .18);
        }}
        .hero-top {{ display: flex; align-items: center; justify-content: space-between;
                     gap: 1rem; flex-wrap: wrap; }}
        .hero-title {{ display: flex; align-items: center; gap: .55rem; }}
        .hero h1 {{ margin: 0; font-size: 1.42rem; letter-spacing: -.02em; font-weight: 700; }}
        .hero .badge {{ font-size: .72rem; font-weight: 600; letter-spacing: .05em;
                        background: rgba(255,255,255,.14); border: 1px solid rgba(255,255,255,.24);
                        padding: .25rem .7rem; border-radius: 999px; }}
        .hero p {{ margin: .3rem 0 0 0; font-size: .88rem; opacity: .92; }}

        /* --- Barre de recherche façon Edge --- */
        .search-label {{ display: flex; align-items: center; gap: .45rem;
                         font-size: .86rem; font-weight: 700; color: #123d31;
                         margin: .1rem 0 .45rem .1rem; }}
        [data-testid="stTextInput"] input {{
            height: 54px !important; font-size: 1.02rem !important;
            border: 1.5px solid #b9cec2 !important;
            border-right: none !important; border-radius: 12px 0 0 12px !important;
            padding-left: .95rem !important; background: rgba(255,255,255,.97) !important;
            box-shadow: 0 3px 12px rgba(20, 73, 58, .07) !important;
        }}
        [data-testid="stTextInput"] input:focus {{
            border-color: #14493a !important;
            box-shadow: 0 0 0 3px rgba(28, 92, 72, .14) !important;
        }}
        [data-testid="stTextInputIcon"], [data-testid="stTextInputIcon"] [data-testid="stIconMaterial"] {{
            color: #14493a !important; font-size: 20px !important;
        }}
        .stButton[data-testid="stButton"] button[kind="primary"] {{
            height: 54px !important; min-width: 58px !important;
            border-radius: 0 12px 12px 0 !important;
            background: #14493a !important; border: 1.5px solid #14493a !important;
            box-shadow: 0 3px 12px rgba(20, 73, 58, .14) !important;
        }}
        .stButton[data-testid="stButton"] button[kind="primary"] [data-testid="stMarkdownContainer"] p {{
            font-size: 0 !important;
        }}
        .stButton[data-testid="stButton"] button[kind="primary"] [data-testid="stIconMaterial"] {{
            font-size: 22px !important; color: #ffffff !important;
        }}
        .stButton[data-testid="stButton"] button[kind="primary"]:hover {{
            background: #1c5c48 !important; border-color: #1c5c48 !important;
        }}
        @media (max-width: 640px) {{
            [data-testid="stTextInput"] input {{ border-radius: 12px !important; border-right: 1.5px solid #b9cec2 !important; }}
            .stButton[data-testid="stButton"] button[kind="primary"] {{
                border-radius: 12px !important; margin-top: .4rem !important;
            }}
        }}
        .search-hint {{ color: #5c6f67; font-size: .78rem; margin: .35rem 0 .7rem .15rem; }}

        /* --- Cartes d'exemples --- */
        .section-label {{ font-size: .94rem; font-weight: 700; color: #1c2b27;
                          margin: .45rem 0 .7rem .1rem; }}
        .example-card {{
            background: rgba(255,255,255,.94); border: 1px solid #d9e4dd; border-radius: 12px;
            padding: .8rem .95rem; margin-bottom: .45rem;
            box-shadow: 0 2px 8px rgba(20, 73, 58, .05);
        }}
        .example-head {{ display: flex; align-items: center; gap: .55rem; margin-bottom: .2rem; }}
        .example-icon {{ display: inline-flex; align-items: center; justify-content: center;
                         width: 1.8rem; height: 1.8rem; border-radius: 8px;
                         background: #e8f3ec; color: #14493a; flex-shrink: 0; }}
        .example-query {{ font-family: Consolas, "Courier New", monospace;
                          font-size: .85rem; font-weight: 600; color: #123d31; }}
        .example-desc {{ font-size: .76rem; color: #6b7b74; margin-left: 2.35rem; }}

        /* --- Bandeau statistiques --- */
        .stats-bar {{ display: flex; flex-wrap: wrap; gap: .55rem;
                      margin-top: 1.25rem; padding-top: 1rem; border-top: 1px solid #d9e4dd; }}
        .stat {{ background: rgba(255,255,255,.92); border: 1px solid #d9e4dd; border-radius: 10px;
                 padding: .5rem .8rem; flex: 1 1 130px; }}
        .stat b {{ display: block; font-size: 1.1rem; color: #14493a; }}
        .stat span {{ font-size: .74rem; color: #6b7b74; }}

        /* --- Barre de résultats --- */
        .results-bar {{
            background: rgba(255,255,255,.95); border: 1px solid #d9e4dd; border-radius: 11px;
            padding: .65rem .95rem; margin-bottom: .85rem; font-size: .88rem;
            display: flex; justify-content: space-between; align-items: center; gap: 1rem;
        }}
        .results-bar b {{ color: #14493a; }}
        .results-bar em {{ color: #3e514a; font-style: normal; font-weight: 600; }}
        .small {{ color: #6b7b74; font-size: .82rem; }}

        /* --- Cartes de résultats --- */
        [data-testid="stVerticalBlockBorderWrapper"] {{
            background: rgba(255,255,255,.97) !important;
            border: 1px solid #d9e4dd !important; border-radius: 13px !important;
            margin-bottom: .65rem; box-shadow: 0 2px 8px rgba(20, 73, 58, .05);
        }}
        [data-testid="stVerticalBlockBorderWrapper"] [data-testid="stButton"] button {{
            border: 1px solid #cfe0d6; border-radius: 8px; background: #f2f8f4;
            color: #14493a; font-size: .82rem; font-weight: 600;
            padding: .3rem .75rem; margin-top: .35rem;
        }}
        [data-testid="stVerticalBlockBorderWrapper"] [data-testid="stButton"] button:hover {{
            background: #1c5c48; color: #fff; border-color: #1c5c48;
        }}
        .rank-row {{ display: flex; align-items: center; gap: .7rem; margin-bottom: .45rem; }}
        .rank {{ display: inline-flex; align-items: center; justify-content: center;
                 min-width: 1.55rem; height: 1.55rem; border-radius: 50%;
                 background: #14493a; color: #fff; font-size: .76rem; font-weight: 700; }}
        .res-title {{ font-size: 1.03rem; font-weight: 700; color: #14493a;
                      text-decoration: none; line-height: 1.35; }}
        .res-title:hover {{ text-decoration: underline; }}
        .pill {{ display: inline-block; background: #edf5f0; color: #14493a;
                 border: 1px solid #d5e6dc; border-radius: 999px;
                 padding: .08rem .55rem; font-size: .73rem; margin: 0 .3rem .45rem 0; }}
        .pill-score {{ background: #fdf5e6; color: #8a5a12; border-color: #f0dfbd; }}
        .snippet {{ color: #36443f; line-height: 1.58; font-size: .91rem; }}
        mark {{ background: #ffe08a; padding: 0 .15rem; border-radius: 3px; }}

        /* --- Lecteur de document --- */
        .doc-head {{ border-left: 4px solid #c9933a; padding-left: .8rem; margin-bottom: .5rem; }}
        .doc-head h2 {{ margin: 0; font-size: 1.22rem; color: #14493a; }}
        .credit {{ color: #657870; font-size: .74rem; margin-top: 1.5rem; }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def get_options(corpus: list[dict]) -> dict:
    """Filtres et réglages, repliés sous la recherche."""
    with st.expander("Filtres et réglages (pays, type, modèle, nombre de résultats)", expanded=False):
        countries = sorted({d["country"] for d in corpus})
        types = sorted({d["type"] for d in corpus})
        c1, c2, c3, c4 = st.columns(4)
        country = c1.selectbox("Pays / zone", ["Tous"] + countries, index=0)
        doc_type = c2.selectbox("Type de site", ["Tous"] + types, index=0)
        ranking = c3.radio("Modèle", ["BM25", "TF-IDF"], horizontal=True)
        top_k = c4.slider("Résultats affichés", 5, 20, 10)
        st.caption(
            "Syntaxe avancée : termes (OU implicite) · \"expression exacte\" · "
            "terme1 AND terme2 · -exclusion"
        )
    return {
        "country": None if country == "Tous" else country,
        "doc_type": None if doc_type == "Tous" else doc_type,
        "ranking": "bm25" if ranking == "BM25" else "tfidf",
        "top_k": top_k,
    }


def render_document(engine: SearchEngine, doc_id: str) -> None:
    """Affiche le texte complet d'un document dans l'application."""
    doc = engine.index.docs.get(doc_id)
    if not doc:
        st.session_state.pop("selected_doc", None)
        return
    with st.container(border=True):
        head_l, head_r = st.columns([7, 1])
        head_l.markdown(f'<div class="doc-head"><h2>{doc["title"]}</h2></div>', unsafe_allow_html=True)
        if head_r.button("Fermer", icon=":material/close:", use_container_width=True):
            st.session_state.pop("selected_doc", None)
            st.rerun()
        st.markdown(
            f"<span class='pill'>{doc['country']}</span>"
            f"<span class='pill'>{doc['type']}</span>"
            f"<span class='pill'>{doc['id']}</span>"
            f"<span class='pill'>{len(doc['text'].split())} mots</span>",
            unsafe_allow_html=True,
        )
        st.markdown(f"**Source :** [{doc['url']}]({doc['url']})")
        st.divider()
        st.markdown(doc["text"])
    st.write("")


def render_results(engine: SearchEngine, results, elapsed_ms: float, query: str) -> None:
    selected = st.session_state.get("selected_doc")
    if selected:
        render_document(engine, selected)

    st.markdown(
        f"<div class='results-bar'><span><b>{len(results)}</b> résultat(s) pour <em>{query}</em>"
        f" · {elapsed_ms:.0f} ms</span><span class='small'>classés par pertinence décroissante</span></div>",
        unsafe_allow_html=True,
    )
    if not results:
        st.info("Aucun document pertinent trouvé. Essayez d'autres mots-clés ou retirez un filtre.")
        return
    for i, r in enumerate(results, 1):
        with st.container(border=True):
            st.markdown(
                f'<div class="rank-row"><span class="rank">{i}</span>'
                f'<a class="res-title" href="{r.url}" target="_blank">{r.title}</a></div>'
                f"<span class='pill'>{r.country}</span>"
                f"<span class='pill'>{r.doc_type}</span>"
                f"<span class='pill pill-score'>score {r.score:.3f}</span>"
                f"<span class='pill'>{r.doc_id}</span>"
                f'<div class="snippet">{r.snippet_html}</div>',
                unsafe_allow_html=True,
            )
            if st.button("Lire le document", icon=":material/description:", key=f"read_{r.doc_id}"):
                st.session_state["selected_doc"] = r.doc_id
                st.rerun()


def page_search(engine: SearchEngine, corpus: list[dict]) -> None:
    stats = engine.index.stats()
    st.markdown(
        f"""
        <div class="hero">
          <div class="hero-top">
            <div class="hero-title">{icon("globe", 26, "#ffffff")}<h1>CultureTourisme IR</h1></div>
            <span class="badge">BURKINA FASO · AFRIQUE DE L'OUEST</span>
          </div>
          <p>Sites touristiques et patrimoine culturel — moteur à index inversé et classement BM25</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Barre de recherche : saisie automatique (live) + bouton icone de recherche
    st.markdown(f'<div class="search-label">{icon("search", 17, "#14493a")} Votre recherche</div>', unsafe_allow_html=True)
    s_input, s_button = st.columns([11, 1], gap="small", vertical_alignment="bottom")
    with s_input:
        query = st.text_input(
            "Rechercher",
            value=st.session_state.get("query", ""),
            placeholder="Ex. : mosquée bobo-dioulasso, FESPACO, parcs nationaux au Burkina Faso…",
            label_visibility="collapsed",
            type="search",
            live="250ms",
        )
    with s_button:
        st.button(
            "Rechercher", icon=":material/search:", type="primary",
            use_container_width=True, help="Lancer la recherche",
        )
    st.markdown(
        '<div class="search-hint">Les résultats se mettent à jour automatiquement pendant la saisie, '
        'ou en cliquant sur l’icône de recherche</div>',
        unsafe_allow_html=True,
    )

    opts = get_options(corpus)

    if not query.strip():
        st.session_state.pop("selected_doc", None)
        st.markdown('<div class="section-label">Essayez une recherche</div>', unsafe_allow_html=True)
        cols = st.columns(2)
        for i, (ex, desc, ico) in enumerate(EXAMPLES):
            with cols[i % 2]:
                st.markdown(
                    f'<div class="example-card"><div class="example-head">'
                    f'<span class="example-icon">{icon(ico, 17)}</span>'
                    f'<span class="example-query">{ex}</span></div>'
                    f'<div class="example-desc">{desc}</div></div>',
                    unsafe_allow_html=True,
                )
                if st.button(f"Lancer : {ex}", key=f"ex_{i}", use_container_width=True):
                    st.session_state["query"] = ex
                    st.rerun()
        st.markdown(
            f"""
            <div class="stats-bar">
              <div class="stat"><b>{stats['nb_documents']}</b><span>documents indexés</span></div>
              <div class="stat"><b>11</b><span>pays / zones</span></div>
              <div class="stat"><b>{stats['vocabulaire']:,}</b><span>termes au vocabulaire</span></div>
              <div class="stat"><b>{stats['total_tokens']:,}</b><span>tokens indexés</span></div>
              <div class="stat"><b>BM25</b><span>classement principal</span></div>
            </div>
            """.replace(",", " "),
            unsafe_allow_html=True,
        )
        return

    if st.session_state.get("last_query") != query:
        st.session_state.pop("selected_doc", None)
        st.session_state["last_query"] = query

    results, elapsed_ms = engine.search(
        query,
        top_k=opts["top_k"],
        country=opts["country"],
        doc_type=opts["doc_type"],
        ranking=opts["ranking"],
    )
    render_results(engine, results, elapsed_ms, query)
    if st.button("Nouvelle recherche", icon=":material/arrow_back:", key="clear_query"):
        st.session_state["query"] = ""
        st.session_state.pop("selected_doc", None)
        st.rerun()


def page_evaluation(engine: SearchEngine, eval_data: dict) -> None:
    st.header("Évaluation du moteur")
    st.write(
        "L'évaluation compare deux modèles de ranking sur le même corpus et le même index inversé : "
        "**BM25** (modèle principal) et **TF-IDF** (baseline). "
        "Les requêtes et jugements de pertinence (qrels) sont définis manuellement."
    )
    stats = engine.index.stats()
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Documents", stats["nb_documents"])
    c2.metric("Vocabulaire", f"{stats['vocabulaire']:,}".replace(",", " "))
    c3.metric("Tokens", f"{stats['total_tokens']:,}".replace(",", " "))
    c4.metric("Indexation", f"{stats['temps_indexation_s']} s")

    if not eval_data:
        st.warning("Aucune évaluation trouvée. Lancez : python src/evaluate.py")
        return

    bm25 = eval_data["bm25"]
    tfidf = eval_data["tfidf"]
    summary = pd.DataFrame([
        {
            "Modèle": "BM25 (k1=1.5, b=0.75)",
            "P@5": bm25["P@5"], "P@10": bm25["P@10"], "Rappel": bm25["Recall"],
            "F1": bm25["F1"], "MAP": bm25["MAP"], "nDCG@10": bm25["nDCG@10"],
            "Temps moyen (ms)": bm25["temps_moyen_ms"],
        },
        {
            "Modèle": "TF-IDF (baseline)",
            "P@5": tfidf["P@5"], "P@10": tfidf["P@10"], "Rappel": tfidf["Recall"],
            "F1": tfidf["F1"], "MAP": tfidf["MAP"], "nDCG@10": tfidf["nDCG@10"],
            "Temps moyen (ms)": tfidf["temps_moyen_ms"],
        },
    ])
    st.subheader("Résultats globaux (30 requêtes)")
    st.dataframe(summary, use_container_width=True, hide_index=True)

    chart_df = summary.set_index("Modèle")[["P@5", "Rappel", "F1", "MAP", "nDCG@10"]]
    st.bar_chart(chart_df)

    st.subheader("Détail par requête (BM25)")
    detail = pd.DataFrame([
        {
            "Requête": r["query"], "P@5": r["p_at_5"], "Rappel": r["recall"],
            "F1": r["f1"], "AP": r["ap"], "nDCG@10": r["ndcg_at_10"],
            "Temps (ms)": r["time_ms"], "Pertinents trouvés": f"{r['relevant_found']}/{r['relevant_total']}",
        }
        for r in bm25["detail"]
    ])
    st.dataframe(detail, use_container_width=True, hide_index=True)

    st.subheader("Méthodologie")
    st.markdown(
        """
- **Collection** : 300 pages Wikipédia (fr) collectées via l'API MediaWiki sur le thème *sites touristiques et patrimoine culturel* (Burkina Faso + Afrique de l'Ouest), avec métadonnées (pays, type).
- **Prétraitement** : normalisation Unicode, minuscules, suppression des accents, tokenisation, stopwords français, stemming léger (suffixes).
- **Indexation** : index inversé maison `terme → {doc_id: [positions]}` + statistiques (`df`, `tf`, longueur de document). Le titre est pondéré (indexé deux fois).
- **Recherche** : modèle probabiliste **BM25** (`k1=1.5`, `b=0.75`) ; baseline **TF-IDF** ; support des opérateurs `AND`, `NOT/-`, et des expressions `"..."`.
- **Métriques** : Précision@5/@10, Rappel, F1, **MAP** (Mean Average Precision), **nDCG@10** (gain cumulatif actualisé), temps de réponse moyen.
- **Protocole** : 30 requêtes thématiques avec jugements de pertinence (qrels) construits manuellement sur le corpus.
        """
    )


def page_about(corpus: list[dict]) -> None:
    st.header("À propos du projet")
    st.markdown(
        """
**CultureTourisme IR** est un moteur de recherche d'information vertical réalisé dans le cadre du cours
*Recherche d'Information* (Master SIR, UJKZ, 2026 – Dr Kiswendsida Kisito Kaboré).

### Architecture
1. **Collecte** (`src/collect.py`) — constitution du corpus via l'API MediaWiki (catégories, recherche plein texte, pages graines) ; filtrage thématique/géographique ; métadonnées *pays* et *type*.
2. **Prétraitement** (`src/preprocess.py`) — normalisation FR, stopwords, stemming léger.
3. **Indexation** (`src/index.py`) — index inversé maison (postings + positions), `df/idf`, longueur moyenne.
4. **Recherche** (`src/search.py`) — BM25 (principal) + TF-IDF (baseline), requêtes booléennes/phrases, extraits surlignés.
5. **Évaluation** (`src/evaluate.py`) — P@k, Rappel, F1, MAP, nDCG@10, temps de réponse.
6. **Interface** (`app.py`) — application Streamlit (recherche en direct, filtres, lecture intégrale, évaluation).

### Limites et perspectives
- Corpus monolingue (français) issu de Wikipédia : couverture incomplète de certains sites locaux.
- Stemming léger (règles) : peut être amélioré par une lemmatisation (spaCy) ou un stemmer Snowball.
- Jugements de pertinence réalisés manuellement sur un échantillon de requêtes (subjectivité).
- Perspectives : expansion de requêtes (synonymes), recherche multilingue, crawling web élargi, suggestions automatiques.
        """
    )
    st.subheader("Aperçu du corpus")
    df = pd.DataFrame([
        {"ID": d["id"], "Titre": d["title"], "Pays": d["country"], "Type": d["type"], "Mots": len(d["text"].split())}
        for d in corpus
    ])
    st.dataframe(df, use_container_width=True, hide_index=True)
    st.download_button(
        "Télécharger le corpus (JSON)",
        data=json.dumps(corpus, ensure_ascii=False, indent=2),
        file_name="corpus_culturetourisme.json",
        mime="application/json",
    )
    st.markdown(
        '<div class="credit">Image de fond : Mosquée de Dioulasso-bâ (Bobo-Dioulasso, Burkina Faso) — '
        'EKokou, CC BY-SA 4.0, Wikimedia Commons.</div>',
        unsafe_allow_html=True,
    )


def main() -> None:
    st.set_page_config(page_title="CultureTourisme IR", page_icon=":material/museum:", layout="wide")
    inject_css()
    engine, corpus, eval_data = ensure_index()

    tabs = st.tabs(["Recherche", "Évaluation", "À propos"])
    with tabs[0]:
        page_search(engine, corpus)
    with tabs[1]:
        page_evaluation(engine, eval_data)
    with tabs[2]:
        page_about(corpus)


if __name__ == "__main__":
    main()
