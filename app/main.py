"""
Moroccan Legal Chatbot - Main Streamlit App
Run with: streamlit run app/main.py

Navigation flow: Entrance → Hallway (perspective corridor) → Chat (per-desk)
Sidebar: Language, Return to Hallway, Quick Desk Switch, New Conversation, Dashboard
"""
import sys
from pathlib import Path

# Add project root to sys.path BEFORE any `from app...` imports
ROOT_DIR = str(Path(__file__).resolve().parent.parent)
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

import streamlit as st

from app.styles.theme import inject_theme_css


def _init_session_state() -> None:
    """Initialize all session state keys with defaults."""
    if "view" not in st.session_state:
        st.session_state.view = "entrance"  # entrance | hallway | chat | dashboard
    if "active_desk" not in st.session_state:
        st.session_state.active_desk = None  # moudawana | travail | doc | general | None
    if "lang" not in st.session_state:
        st.session_state.lang = "fr"  # fr | ar
    if "lois_filter" not in st.session_state:
        st.session_state.lois_filter = None  # list[str] | None
    if "pending_question" not in st.session_state:
        st.session_state.pending_question = None
    if "awaiting_reply" not in st.session_state:
        st.session_state.awaiting_reply = None
    if "chat_sidebar_hidden" not in st.session_state:
        st.session_state.chat_sidebar_hidden = False

    # Per-desk conversation history
    if "messages_by_desk" not in st.session_state:
        st.session_state.messages_by_desk = {
            "moudawana": [],
            "travail": [],
            "doc": [],
            "general": [],
        }

    # Track previous view for dashboard back button
    if "previous_view" not in st.session_state:
        st.session_state.previous_view = "hallway"

    # Track (view, active_desk, lang) for transition animation
    if "transition_key" not in st.session_state:
        st.session_state.transition_key = ("entrance", None, "fr")
    if "transition_tick" not in st.session_state:
        st.session_state.transition_tick = 0


def _maybe_update_transition_tick() -> None:
    """Increment transition_tick when view, active_desk, or lang changes."""
    current_key = (
        st.session_state.get("view", "entrance"),
        st.session_state.get("active_desk"),
        st.session_state.get("lang", "fr"),
    )
    if current_key != st.session_state.transition_key:
        st.session_state.transition_key = current_key
        st.session_state.transition_tick += 1


def _on_sidebar_lang_change() -> None:
    """Sync lang state when the user changes the sidebar language selector."""
    selected = st.session_state.get("sidebar_lang_select", "Français")
    st.session_state.lang = "ar" if selected == "العربية" else "fr"


def _render_sidebar() -> None:
    """Render the sidebar with navigation controls."""
    view = st.session_state.view
    lang = st.session_state.lang
    active_desk = st.session_state.active_desk

    desired_display = "Français" if lang == "fr" else "العربية"
    if st.session_state.get("sidebar_lang_select") != desired_display:
        st.session_state.sidebar_lang_select = desired_display

    st.sidebar.selectbox(
        "🌐 Langue / اللغة",
        options=["Français", "العربية"],
        key="sidebar_lang_select",
        on_change=_on_sidebar_lang_change,
    )

    st.sidebar.divider()

    if view == "chat":
        _render_chat_sidebar(active_desk)
    elif view == "dashboard":
        _render_dashboard_sidebar()
    else:
        st.sidebar.caption("🏛️ المحكمة الرقمية" if lang == "ar" else "🏛️ Mahkama Digitale")
        st.sidebar.caption("المساعد القانوني المغربي" if lang == "ar" else "Assistant Juridique Marocain")

    st.sidebar.divider()

    dash_label = "📊 لوحة التقييم" if lang == "ar" else "📊 Dashboard d'évaluation"
    if st.sidebar.button(dash_label, use_container_width=True, key="sidebar_dashboard_link"):
        if st.session_state.view != "dashboard":
            st.session_state.previous_view = st.session_state.view
        st.session_state.view = "dashboard"
        st.rerun()


def _render_chat_sidebar(active_desk: str | None) -> None:
    """Render sidebar controls specific to Chat view."""
    lang = st.session_state.lang
    desk_config = {
        "moudawana": ("👨‍👩‍👧‍👦", "Moudawana", "مدونة الأسرة"),
        "travail": ("🏢", "Code du Travail", "مدونة الشغل"),
        "doc": ("📋", "DOC", "قانون الالتزامات والعقود (ق.ل.ع)"),
        "general": ("🏛️", "Guichet Général", "الشباك العام"),
    }

    hide_label = "◀ إخفاء القائمة" if lang == "ar" else "◀ Masquer le panneau"
    if st.sidebar.button(hide_label, use_container_width=True, key="sidebar_hide_panel"):
        st.session_state.chat_sidebar_hidden = True
        st.rerun()

    hall_label = "🏛️ العودة إلى الرواق" if lang == "ar" else "🏛️ Retour au couloir"
    if st.sidebar.button(hall_label, use_container_width=True, key="sidebar_return_hallway"):
        st.session_state.view = "hallway"
        st.session_state.active_desk = None
        st.session_state.lois_filter = None
        st.session_state.awaiting_reply = None
        st.rerun()

    st.sidebar.markdown("**المكتب الحالي**" if lang == "ar" else "**Bureau actuel**")

    for desk_key, (icon, fr_name, ar_name) in desk_config.items():
        display_name = f"{icon} {ar_name}" if lang == "ar" else f"{icon} {fr_name}"
        is_active = desk_key == active_desk

        if st.sidebar.button(
            display_name,
            key=f"sidebar_desk_{desk_key}",
            use_container_width=True,
            type="primary" if is_active else "secondary",
        ):
            if desk_key != active_desk:
                from app.views.hallway import DESK_CONFIG
                st.session_state.active_desk = desk_key
                st.session_state.lois_filter = DESK_CONFIG[desk_key]["laws_filter"]
                st.session_state.awaiting_reply = None
                st.rerun()

    st.sidebar.divider()

    new_chat_label = "🗑️ محادثة جديدة" if lang == "ar" else "🗑️ Nouvelle conversation"
    if st.sidebar.button(new_chat_label, use_container_width=True, key="sidebar_new_chat"):
        if active_desk and active_desk in st.session_state.messages_by_desk:
            st.session_state.messages_by_desk[active_desk] = []
        st.session_state.awaiting_reply = None
        st.rerun()


def _render_dashboard_sidebar() -> None:
    """Render sidebar for Dashboard view."""
    lang = st.session_state.lang
    if lang == "ar":
        st.sidebar.caption("📊 لوحة التقييم — نظام RAG")
        st.sidebar.caption("مؤشرات أداء المساعد القانوني")
    else:
        st.sidebar.caption("📊 Tableau de bord — Évaluation RAG")
        st.sidebar.caption("Métriques de performance du système")


def _render_dashboard_back_button() -> None:
    """Render back button on dashboard view."""
    lang = st.session_state.get("lang", "fr")
    back_label = "← العودة" if lang == "ar" else "← Retour"
    prev_view = st.session_state.get("previous_view", "hallway")

    if st.button(back_label, key="dashboard_back_btn", use_container_width=False):
        st.session_state.view = prev_view
        st.rerun()


def _route_view() -> None:
    """Route to the appropriate view based on session_state.view."""
    view = st.session_state.view

    if view == "entrance":
        from app.views.hallway import render_entrance
        render_entrance()

    elif view == "hallway":
        from app.views.hallway import render_hallway
        render_hallway()

    elif view == "chat":
        from app.views.chat import render_chat
        render_chat()

    elif view == "dashboard":
        _render_dashboard_back_button()
        from app.views.dashboard import render_dashboard
        render_dashboard()

    else:
        st.session_state.view = "entrance"
        st.rerun()


def main() -> None:
    """Main entry point."""
    st.set_page_config(
        page_title="Mahkama Digitale Marocaine",
        page_icon="⚖️",
        layout="wide",
        initial_sidebar_state="expanded",
    )

    _init_session_state()
    _maybe_update_transition_tick()

    view = st.session_state.get("view", "entrance")
    # Keep sidebar mounted during chat so toggling chat_sidebar_hidden never loses Streamlit sidebar state
    hide_sidebar_completely = view in ("entrance", "hallway")
    inject_theme_css(hide_sidebar=hide_sidebar_completely, transition_tick=st.session_state.transition_tick)

    if not hide_sidebar_completely:
        _render_sidebar()

    _route_view()


if __name__ == "__main__":
    main()