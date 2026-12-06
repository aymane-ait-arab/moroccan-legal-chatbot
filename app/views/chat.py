"""Chat page — Interface bilingue FR/AR (mode simulé avant branchement RAG)."""
import time
import streamlit as st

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
        "mode_notice": "🧪 Mode démonstration (données simulées) — connexion au moteur RAG à l'étape suivante.",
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
        "mode_notice": "🧪 وضع العرض التجريبي (بيانات محاكاة) — سيتم ربط محرك RAG في المرحلة القادمة.",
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


def _mock_rag_answer(query: str, lois: list[str] | None, langue: str) -> dict:
    """
    Simule exactement le contrat de retour de `RAGPipeline.answer()`.
    Cette fonction sera remplacée par le vrai appel backend à l'Étape 3.
    """
    time.sleep(1.2)  # Simule le temps de réponse réel d'un LLM

    lowered = query.lower()
    guardrail_keywords = ("procès", "gagner", "avocat", "قضيتي", "سأربح", "محامي")
    if any(word in lowered for word in guardrail_keywords):
        refusal = (
            "Je ne peux pas fournir de conseil juridique personnalisé ni prédire l'issue d'un procès. "
            "Je peux uniquement vous informer sur le contenu général des lois marocaines."
            if langue == "fr"
            else "لا يمكنني تقديم استشارة قانونية شخصية أو التنبؤ بنتيجة قضية معينة. "
            "يمكنني فقط تقديم معلومات عامة حول النصوص القانونية المغربية."
        )
        return {
            "response": refusal,
            "sources": [],
            "guardrail_triggered": True,
        }

    active_law = lois[0] if lois else "Code du Travail"

    if langue == "ar":
        return {
            "response": (
                "وفقاً **لمدونة الشغل (المادة 231)**، يستحق كل أجير قضى ستة أشهر من الشغل المتصل "
                "عطلة سنوية مؤدى عنها، تُحدد مدتها في يوم ونصف يوم من أيام الشغل الفعلي عن كل شهر من الشغل.\n\n"
                "- **الحد الأدنى:** يوم ونصف عن كل شهر.\n"
                "- **الأقدمية:** تُضاف أيام إضافية حسب سنوات الأقدمية (المادة 232)."
            ),
            "sources": [
                {
                    "loi": active_law,
                    "article": "المادة 231",
                    "langue": "ar",
                    "domaine": "العطلة السنوية",
                    "texte": "يستحق كل أجير، بعد ستة أشهر من الشغل المتصل في نفس المقاولة أو لدى نفس المشغل، عطلة سنوية مؤدى عنها...",
                    "score": 0.89,
                },
                {
                    "loi": active_law,
                    "article": "المادة 232",
                    "langue": "ar",
                    "domaine": "الأقدمية",
                    "texte": "تضاف إلى مدة العطلة السنوية المؤدى عنها مدة يوم ونصف عن كل فترة شغل كاملة مدتها خمس سنوات متصلة أو غير متصلة.",
                    "score": 0.81,
                },
            ],
            "guardrail_triggered": False,
        }

    return {
        "response": (
            "Selon le **Code du Travail (Article 231)**, tout salarié a droit, après six mois de service "
            "continu dans la même entreprise, à un congé annuel payé.\n\n"
            "- **Durée de base :** 1,5 jour de travail effectif par mois de service.\n"
            "- **Ancienneté :** majoration d'un jour et demi par tranche de 5 années de service (Article 232)."
        ),
        "sources": [
            {
                "loi": active_law,
                "article": "Article 231",
                "langue": "fr",
                "domaine": "Congé annuel payé",
                "texte": "Sauf dispositions plus favorables du contrat de travail, de la convention collective ou du règlement intérieur, tout salarié a droit, après six mois de service continu, à un congé annuel payé...",
                "score": 0.91,
            },
            {
                "loi": active_law,
                "article": "Article 232",
                "langue": "fr",
                "domaine": "Ancienneté",
                "texte": "La durée du congé annuel payé est augmentée à raison d'un jour et demi de travail effectif par période entière, continue ou non, de cinq années de service.",
                "score": 0.83,
            },
        ],
        "guardrail_triggered": False,
    }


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
    st.info(t["mode_notice"])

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
                result = _mock_rag_answer(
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