"""Chat page — Interface bilingue FR/AR (branché sur le vrai RAGPipeline)."""
import time
import streamlit as st
from src.rag.pipeline import RAGPipeline

AVAILABLE_LAWS = ["Code du Travail", "Moudawana", "DOC"]

UI_TEXT = {
    "fr": {
        "title": "💬 Assistant Juridique Marocain",
        "caption": "Posez une question sur le Code du Travail, la Moudawana ou le DOC.",
        "lang_label": "Langue",
        "laws_label": "Filtrer par loi",
        "laws_empty_hint": "Aucune loi sélectionnée : la recherche couvrira les 3 codes.",
        "clear_btn": "🗑️ Nouvelle conversation",
        "examples_title": "Exemples de questions :",
        "examples": [
            "Quelle est la durée du congé annuel payé ?",
            "Quelles sont les conditions du mariage dans la Moudawana ?",
            "Est-ce que je vais gagner mon procès contre mon employeur ?",
        ],
        "input_placeholder": "Posez votre question juridique...",
        "spinner": "Recherche dans les textes de loi et génération de la réponse...",
        "guardrail_badge": "🚫 Question hors périmètre (Guardrail activé)",
        "sources_label": "📚 Sources juridiques citées",
        "score_label": "Pertinence",
        "disclaimer": (
            "⚠️ Cet assistant fournit des informations juridiques générales basées sur "
            "les textes officiels marocains. Il ne remplace pas l'avis d'un avocat."
        ),
    },
    "ar": {
        "title": "💬 المساعد القانوني المغربي",
        "caption": "اطرح سؤالك حول مدونة الشغل، مدونة الأسرة أو قانون الالتزامات والعقود.",
        "lang_label": "اللغة",
        "laws_label": "تصفية حسب القانون",
        "laws_empty_hint": "لم يتم اختيار أي قانون: سيتم البحث في جميع المدونات الثلاث.",
        "clear_btn": "🗑️ محادثة جديدة",
        "examples_title": "أمثلة لأسئلة:",
        "examples": [
            "ما هي مدة العطلة السنوية المؤدى عنها؟",
            "ما هي شروط الزواج في مدونة الأسرة؟",
            "هل سأربح قضيتي ضد مشغلي؟",
        ],
        "input_placeholder": "اكتب سؤالك القانوني هنا...",
        "spinner": "جاري البحث في النصوص القانونية وصياغة الإجابة...",
        "guardrail_badge": "🚫 سؤال خارج النطاق (تم تفعيل الحماية)",
        "sources_label": "📚 النصوص القانونية المستشهد بها",
        "score_label": "درجة التطابق",
        "disclaimer": (
            "⚠️ يقدم هذا المساعد معلومات قانونية عامة مستندة إلى النصوص الرسمية المغربية، "
            "ولا يُغني عن استشارة محامٍ مختص."
        ),
    },
}


def _apply_rtl_css(is_arabic: bool) -> None:
    """Applique l'alignement droite-à-gauche uniquement en arabe sans casser le Markdown."""
    if not is_arabic:
        return
    st.markdown(
        """
        <style>
        [data-testid="stChatMessageContent"],
        [data-testid="stExpanderDetails"] {
            direction: rtl;
            text-align: right;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


@st.cache_resource(show_spinner=False)
def _get_pipeline() -> RAGPipeline:
    """Load RAGPipeline once per server process (no spinner here to avoid cache-replay warnings)."""
    return RAGPipeline()


def _get_rag_answer(query: str, lois: list[str] | None, langue: str) -> dict:
    """
    Call the real RAGPipeline.answer() with bilingual error handling.
    Returns the same dict shape: {response, sources, guardrail_triggered}.
    """
    # 1) Initialize pipeline (with bilingual spinner, outside cache)
    try:
        spinner_msg = (
            "🔄 Chargement du moteur RAG (embedding BAAI/bge-m3)..."
            if langue == "fr"
            else "🔄 جاري تحميل محرك البحث القانوني (نموذج BAAI/bge-m3)..."
        )
        with st.spinner(spinner_msg):
            pipeline = _get_pipeline()
    except Exception as e:
        # Initialization failure: missing vectorstore, model load error, etc.
        err = (
            "❌ Impossible d'initialiser le moteur RAG.\n"
            f"Détail technique : {e}\n\n"
            "Vérifiez que `data/vectorstore/` existe et contient l'index ChromaDB."
            if langue == "fr"
            else "❌ تعذر تهيئة محرك البحث القانوني (RAG).\n"
            f"تفاصيل تقنية: {e}\n\n"
            "تأكد من وجود مجلد data/vectorstore/ وفهرس ChromaDB."
        )
        return {"response": err, "sources": [], "guardrail_triggered": False}

    # 2) Run the full RAG pipeline (broad exception catch)
    try:
        return pipeline.answer(query=query, lois=lois, langue=langue)
    except Exception as e:
        # Runtime LLM error (both Gemini & Groq failed, or any other exception)
        err = (
            "⚠️ Erreur lors de la génération de la réponse (LLM indisponible).\n"
            f"Détail : {e}\n\n"
            "Veuillez réessayer dans un instant."
            if langue == "fr"
            else "⚠️ حدث خطأ أثناء توليد الإجابة (نموذج اللغة غير متاح حالياً).\n"
            f"التفاصيل: {e}\n\n"
            "يرجى المحاولة مرة أخرى بعد قليل."
        )
        return {"response": err, "sources": [], "guardrail_triggered": False}


def _render_sources(sources: list[dict], t: dict) -> None:
    """Affiche les articles de loi cités dans un panneau dépliable."""
    if not sources:
        return

    with st.expander(f"{t['sources_label']} ({len(sources)})", expanded=False):
        for idx, src in enumerate(sources, start=1):
            loi = src.get("loi", "Loi inconnue")
            article = src.get("article", "Article N/A")
            domaine = src.get("domaine", "")
            texte = src.get("texte", "")
            score = src.get("score")

            header = f"**{idx}. {loi} — {article}**"
            if domaine:
                header += f" · *{domaine}*"
            if isinstance(score, (int, float)):
                header += f" · `{t['score_label']} : {score:.0%}`"

            st.markdown(header)
            if texte:
                st.caption(texte)
            if idx < len(sources):
                st.divider()


def _render_assistant_message(msg: dict, t: dict) -> None:
    """Affiche un message assistant avec son badge guardrail éventuel et ses sources."""
    if msg.get("guardrail_triggered"):
        st.warning(t["guardrail_badge"])
    st.markdown(msg.get("content", ""))
    _render_sources(msg.get("sources", []), t)


def render_chat() -> None:
    """Point d'entrée de la vue Chat."""
    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "pending_prompt" not in st.session_state:
        st.session_state.pending_prompt = None

    # Contrôles en haut : langue, filtre par loi, bouton réinitialisation
    col_lang, col_laws, col_reset = st.columns([1.2, 3.2, 1.3])
    with col_lang:
        lang_choice = st.selectbox("Langue / اللغة", ["Français", "العربية"])
    lang_code = "fr" if lang_choice == "Français" else "ar"
    t = UI_TEXT[lang_code]

    with col_laws:
        lois = st.multiselect(
            t["laws_label"],
            AVAILABLE_LAWS,
            default=AVAILABLE_LAWS,
        )
    with col_reset:
        st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
        if st.button(t["clear_btn"], use_container_width=True):
            st.session_state.messages = []
            st.session_state.pending_prompt = None
            st.rerun()

    _apply_rtl_css(lang_code == "ar")

    st.title(t["title"])
    st.caption(t["caption"])

    if not lois:
        st.caption(t["laws_empty_hint"])

    st.divider()

    # Questions d'exemple visibles uniquement quand la conversation est vide
    if not st.session_state.messages and not st.session_state.pending_prompt:
        st.markdown(f"**{t['examples_title']}**")
        ex_cols = st.columns(len(t["examples"]))
        for idx, example in enumerate(t["examples"]):
            if ex_cols[idx].button(example, key=f"ex_{lang_code}_{idx}", use_container_width=True):
                st.session_state.pending_prompt = example
                st.rerun()

    # Affichage de tout l'historique de conversation
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            if msg["role"] == "assistant":
                _render_assistant_message(msg, t)
            else:
                st.markdown(msg["content"])

    # Zone de saisie utilisateur
    user_input = st.chat_input(t["input_placeholder"])
    prompt = user_input or st.session_state.pending_prompt
    st.session_state.pending_prompt = None

    if prompt:
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            with st.spinner(t["spinner"]):
                selected_lois = lois if lois else None
                result = _get_rag_answer(
                    query=prompt,
                    lois=selected_lois,
                    langue=lang_code,
                )

            assistant_msg = {
                "role": "assistant",
                "content": result.get("response", ""),
                "sources": result.get("sources", []),
                "guardrail_triggered": bool(result.get("guardrail_triggered", False)),
            }
            _render_assistant_message(assistant_msg, t)
            st.session_state.messages.append(assistant_msg)

    # Disclaimer juridique toujours visible
    st.divider()
    st.warning(t["disclaimer"])