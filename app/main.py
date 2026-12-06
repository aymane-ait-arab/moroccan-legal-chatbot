"""
Moroccan Legal Chatbot - Main Streamlit App
Run with: streamlit run app/main.py
"""
import sys
from pathlib import Path
import streamlit as st

# Ajoute la racine du projet et le dossier app/ au chemin Python
# pour garantir que les imports `views.*` et `src.*` fonctionnent partout.
APP_DIR = Path(__file__).resolve().parent
ROOT_DIR = APP_DIR.parent
for directory in (str(ROOT_DIR), str(APP_DIR)):
    if directory not in sys.path:
        sys.path.insert(0, directory)

st.set_page_config(
    page_title="Chatbot Juridique Marocain",
    page_icon="⚖️",
    layout="wide",
)

st.sidebar.title("⚖️ Chatbot Juridique")
st.sidebar.markdown("**Droit Marocain — RAG System**")
st.sidebar.caption("Code du Travail · Moudawana · DOC")
st.sidebar.divider()

page = st.sidebar.radio(
    "Navigation",
    ["💬 Assistant", "📊 Tableau de bord"],
)

if page == "💬 Assistant":
    from views.chat import render_chat
    render_chat()
elif page == "📊 Tableau de bord":
    from views.dashboard import render_dashboard
    render_dashboard()