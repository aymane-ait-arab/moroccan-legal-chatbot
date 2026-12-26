"""
Evaluation Dashboard View — Moroccan Legal Chatbot (Mahkama Digitale)
Public-safe evaluation dashboard:
- Hides internal/confidential metadata (backend commit, strategy ID, raw answered/unanswered counts,
  technical error counts, confusion matrices, missed-refusal bypass rates, failed question IDs,
  LLM provider names, internal paths, SHA-256, and raw JSON dump)
- Escapes dynamic strings to prevent HTML/XSS injection
- Logs read exceptions server-side instead of leaking internal paths/errors to the UI
- Optional admin diagnostic section (strictly hidden unless DASHBOARD_ADMIN_PASSWORD >= 8 chars is set in .env)
"""
import hmac
import html
import json
import logging
import os
from pathlib import Path
import streamlit as st
import streamlit.components.v1 as components
from dotenv import load_dotenv

from app.styles.theme import render_geometric_divider


logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
SUMMARY_PATH = PROJECT_ROOT / "evaluation" / "evaluation_summary_final.json"
load_dotenv(PROJECT_ROOT / ".env", override=False)

_MAX_ADMIN_ATTEMPTS = 5


# Sanitized translations for known English values coming from evaluation_summary_final.json
# (Avoids disclosing internal model/provider names in the public UI)
LIMITATION_TRANSLATIONS = {
    "Evaluation on development benchmark.": {
        "fr": "Évaluation réalisée sur un jeu de référence juridique dédié.",
        "ar": "أُجري التقييم على مجموعة مرجعية قانونية مخصصة.",
    },
    "All three supported laws searched without expected-law filtering.": {
        "fr": "Recherche effectuée simultanément sur les trois codes marocains sans filtrage préalable.",
        "ar": "تم البحث في المدونات القانونية الثلاث معاً دون تصفية مسبقة.",
    },
    "Small additional guardrails robustness test.": {
        "fr": "Vérification complémentaire de robustesse des garde-fous sur des cas variés.",
        "ar": "تحقق إضافي من متانة أنظمة الحماية على حالات متنوعة.",
    },
    "Gemini and Groq fallback used.": {
        "fr": "Génération assistée par modèles de langage avec mécanisme de continuité de service.",
        "ar": "توليد مدعوم بنماذج لغوية مع آلية لضمان استمرارية الخدمة.",
    },
    "Faithfulness requires human validation.": {
        "fr": "L'évaluation de la fidélité juridique nécessite une validation humaine.",
        "ar": "تقييم الأمانة للنص القانوني يتطلب مصادقة بشرية نهائية.",
    },
    "Generation success does not guarantee legal correctness.": {
        "fr": "Le succès technique de génération ne garantit pas l'exactitude juridique absolue.",
        "ar": "نجاح التوليد التقني لا يضمن وحده الصواب القانوني المطلق.",
    },
}

VALUE_TRANSLATIONS = {
    "Moroccan Legal Chatbot": {
        "fr": "Chatbot Juridique Marocain",
        "ar": "المساعد القانوني المغربي",
    },
    "Integrated end-to-end evaluation": {
        "fr": "Évaluation intégrée de bout en bout",
        "ar": "تقييم شامل ومتكامل من البداية إلى النهاية",
    },
    "preliminary_ai_assisted": {
        "fr": "Préliminaire assistée par IA",
        "ar": "أولي بمساعدة الذكاء الاصطناعي",
    },
}


def _esc(val: object) -> str:
    """Safely escape any dynamic value before rendering inside HTML."""
    return html.escape(str(val), quote=True)


def _translate_value(raw: str, lang: str) -> str:
    """Translate and sanitize known English metadata/limitation strings into FR or AR."""
    if not raw:
        return "—"
    if raw in LIMITATION_TRANSLATIONS:
        return LIMITATION_TRANSLATIONS[raw].get(lang, raw)
    if raw in VALUE_TRANSLATIONS:
        return VALUE_TRANSLATIONS[raw].get(lang, raw)
    return raw


def _build_dashboard_css(lang: str) -> str:
    """Return Dashboard CSS with full RTL adaptation when Arabic is active."""
    rtl_extra = ""
    if lang == "ar":
        rtl_extra = """
        [data-testid="stTabs"] [role="tablist"] {
            direction: rtl !important;
            justify-content: flex-start !important;
        }
        [data-testid="stExpander"] summary,
        [data-testid="stExpander"] summary p {
            direction: rtl !important;
            text-align: right !important;
        }
        .dash-badges,
        .id-pills {
            direction: rtl !important;
            justify-content: flex-start !important;
        }
        .bar-header {
            direction: rtl !important;
        }
        .meta-table {
            direction: rtl !important;
        }
        .meta-table td {
            text-align: right !important;
        }
        """

    return f"""
    <style>
    /* Hide any stale offscreen buttons from entrance/hallway */
    div:has(#mahkama-hallway-actions-anchor) + div,
    div:has(#mahkama-entrance-cta-anchor) + div,
    [class*="st-key-door_btn_"],
    [class*="st-key-hallway_"],
    [class*="st-key-entrance_real_enter_btn"] {{
        position: fixed !important;
        left: -9999px !important;
        top: -9999px !important;
        width: 1px !important;
        height: 1px !important;
        overflow: hidden !important;
        opacity: 0 !important;
        pointer-events: none !important;
    }}
    div:has(> iframe[height="0"]) {{
        height: 0 !important;
        min-height: 0 !important;
        margin: 0 !important;
        padding: 0 !important;
        overflow: hidden !important;
    }}

    .dash-hero {{
        background: linear-gradient(135deg, #0D4F3C 0%, #146950 65%, #0A3B2D 100%);
        border: 2px solid #C59B27;
        border-radius: 18px;
        padding: 20px 24px;
        color: #FAF6F0;
        margin-bottom: 1rem;
        box-shadow: 0 10px 26px rgba(13, 79, 60, 0.18);
    }}
    .dash-hero[dir="rtl"] {{ text-align: right; }}
    .dash-hero-title {{
        margin: 0 0 6px 0;
        font-size: clamp(1.35rem, 2.2vw, 1.85rem);
        font-weight: 800;
        color: #FCE69C;
    }}
    .dash-hero-sub {{
        margin: 0 0 12px 0;
        font-size: 0.92rem;
        color: rgba(250, 246, 240, 0.92);
    }}
    .dash-badges {{
        display: flex;
        flex-wrap: wrap;
        gap: 8px;
    }}
    .dash-badge {{
        display: inline-flex;
        align-items: center;
        gap: 5px;
        padding: 4px 11px;
        border-radius: 999px;
        font-size: 0.78rem;
        font-weight: 700;
        background: rgba(250, 246, 240, 0.14);
        border: 1px solid rgba(246, 224, 152, 0.45);
        color: #FFF4CC;
    }}

    .kpi-grid {{
        display: grid;
        grid-template-columns: repeat(4, minmax(0, 1fr));
        gap: 14px;
        margin-bottom: 1.1rem;
    }}
    @media (max-width: 980px) {{
        .kpi-grid {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
    }}
    @media (max-width: 560px) {{
        .kpi-grid {{ grid-template-columns: 1fr; }}
    }}
    .kpi-card {{
        background: rgba(255, 252, 246, 0.92);
        border: 1.5px solid rgba(197, 155, 39, 0.42);
        border-top: 4px solid #0D4F3C;
        border-radius: 14px;
        padding: 15px 16px;
        box-shadow: 0 4px 14px rgba(92, 58, 33, 0.08);
    }}
    .kpi-card.gold-top {{ border-top-color: #C59B27; }}
    .kpi-card[dir="rtl"] {{ text-align: right; }}
    .kpi-label {{
        font-size: 0.8rem;
        font-weight: 700;
        color: #5A5247;
        letter-spacing: 0.02em;
        margin-bottom: 4px;
    }}
    .kpi-value {{
        font-size: 1.85rem;
        font-weight: 800;
        color: #0D4F3C;
        line-height: 1.15;
        margin-bottom: 4px;
    }}
    .kpi-sub {{
        font-size: 0.79rem;
        color: #6B6256;
        line-height: 1.38;
    }}

    .dash-panel {{
        background: rgba(255, 252, 246, 0.92);
        border: 1px solid rgba(197, 155, 39, 0.36);
        border-radius: 14px;
        padding: 16px 18px;
        margin-bottom: 12px;
        box-shadow: 0 3px 12px rgba(92, 58, 33, 0.06);
    }}
    .dash-panel[dir="rtl"] {{ text-align: right; }}
    .dash-panel-title {{
        font-size: 1.02rem;
        font-weight: 800;
        color: #0D4F3C;
        margin: 0 0 12px 0;
    }}

    .bar-row {{ margin-bottom: 11px; }}
    .bar-header {{
        display: flex;
        justify-content: space-between;
        font-size: 0.85rem;
        font-weight: 700;
        color: #2B332F;
        margin-bottom: 4px;
    }}
    .bar-track {{
        width: 100%;
        height: 11px;
        border-radius: 999px;
        background: #EAE2D3;
        overflow: hidden;
    }}
    .bar-fill {{
        height: 100%;
        border-radius: 999px;
        background: linear-gradient(90deg, #0D4F3C, #198062);
    }}
    .bar-fill.gold {{ background: linear-gradient(90deg, #B5891D, #E2BA55); }}

    .status-banner {{
        background: rgba(255, 249, 232, 0.92);
        border: 1px solid rgba(197, 155, 39, 0.45);
        border-left: 4px solid #C59B27;
        border-radius: 10px;
        padding: 10px 14px;
        font-size: 0.85rem;
        color: #3D362B;
        margin-bottom: 12px;
    }}
    .status-banner[dir="rtl"] {{
        border-left: 1px solid rgba(197, 155, 39, 0.45);
        border-right: 4px solid #C59B27;
        text-align: right;
    }}

    .meta-table {{
        width: 100%;
        border-collapse: collapse;
        font-size: 0.85rem;
    }}
    .meta-table td {{
        padding: 8px 10px;
        border-bottom: 1px solid rgba(197, 155, 39, 0.22);
        word-break: break-word;
    }}
    .meta-table td:first-child {{
        font-weight: 700;
        color: #0D4F3C;
        width: 230px;
    }}
    .tech-code {{
        direction: ltr;
        unicode-bidi: isolate;
        display: inline-block;
        font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
        font-size: 0.8rem;
        background: rgba(13, 79, 60, 0.08);
        padding: 2px 7px;
        border-radius: 6px;
        color: #0D4F3C;
        word-break: break-all;
    }}
    {rtl_extra}
    </style>
    """


def _clean_html(html_str: str) -> str:
    return "\n".join(line.strip() for line in html_str.splitlines() if line.strip())


def _inject_cleanup_js() -> None:
    """Remove any lingering chat scroll arrow and dissolve transition veil when entering Dashboard."""
    components.html(
        """
        <script>
        (function() {
            const parentWin = window.parent;
            const doc = parentWin.document;
            const oldArrow = doc.getElementById('mahkama-scroll-bottom-btn');
            if (oldArrow) oldArrow.remove();
            if (parentWin.__mahkamaScrollObserver) {
                try { parentWin.__mahkamaScrollObserver.disconnect(); } catch (e) {}
                parentWin.__mahkamaScrollObserver = null;
            }
            const veil = doc.getElementById('mahkama-transition-veil');
            if (veil) {
                veil.style.opacity = '0';
                setTimeout(function() { if (veil.parentNode) veil.remove(); }, 250);
            }
        })();
        </script>
        """,
        height=0,
        width=0,
    )


@st.cache_data(show_spinner=False)
def _load_summary(path_str: str, mtime: float) -> dict:
    with open(path_str, "r", encoding="utf-8") as f:
        return json.load(f)


def _get_texts(lang: str) -> dict:
    if lang == "ar":
        return {
            "lang_toggle": "🌐 FR / العربية",
            "title": "📊 لوحة جودة النظام القانوني",
            "subtitle": "مؤشرات الجودة والفعالية — المحكمة الرقمية المغربية",
            "missing_file": "بيانات التقييم غير متاحة حالياً.",
            "read_error": "تعذّر تحميل بيانات التقييم حالياً. يرجى المحاولة لاحقاً.",
            "badge_codes": "المدونات المغطاة : مدونة الأسرة • مدونة الشغل • ق.ل.ع",
            "badge_langs": "اللغات المدعومة",
            "langs_val": "الفرنسية / العربية",
            "badge_eval": "تقييم شامل ومتكامل",
            "kpi_recall3": "الاسترجاع (Recall@3)",
            "kpi_recall1_sub": "المرتبة الأولى (Recall@1) : {r1:.1f}%",
            "kpi_faith": "الأمانة للنص القانوني",
            "kpi_faith_sub": "تغطية الاستشهادات القانونية : {cit:.1f}%",
            "kpi_guard": "دقة أنظمة الحماية",
            "kpi_guard_sub": "اختبار المتانة : {r:.2f}%",
            "kpi_gen": "نجاح التوليد والسرعة",
            "kpi_gen_sub": "متوسط زمن الاستجابة : {lat:.2f} ث.",
            "tab_ret": "🔎 الاسترجاع والتوليد",
            "tab_guard": "🛡️ أنظمة الحماية",
            "tab_faith": "⚖️ الأمانة والاستشهادات",
            "tab_limits": "📋 المنهجية والقيود",
            "global_rg": "الأداء الإجمالي للاسترجاع والتوليد",
            "lang_fr": "الفرنسية",
            "lang_ar": "العربية",
            "recall_1": "الاسترجاع في المرتبة الأولى (Recall@1)",
            "recall_3": "الاسترجاع ضمن أفضل 3 مواد (Recall@3)",
            "recall_1_short": "المرتبة الأولى (Recall@1)",
            "recall_3_short": "أفضل 3 مواد (Recall@3)",
            "guard_acc_short": "دقة الحماية",
            "gen_rate": "نسبة نجاح التوليد",
            "avg_lat": "متوسط زمن الاستجابة",
            "sec": "ثانية",
            "guard_bench": "المعيار الرئيسي لأنظمة الحماية",
            "guard_rob": "اختبار المتانة لأنظمة الحماية",
            "accuracy": "الدقة الإجمالية",
            "precision": "الضبط",
            "recall": "الاستدعاء",
            "f1": "معيار F1",
            "correct_refusal": "نسبة الرفض الصحيح",
            "faith_panel": "مؤشرات الأمانة وتغطية المراجع القانونية",
            "faith_pct": "نسبة الإجابات الأمينة للنص القانوني",
            "cit_cov": "تغطية المواد المتوقعة في الاستشهادات",
            "ref_cov": "تغطية الإجابة المرجعية",
            "review_notice": (
                "⚠️ <strong>حالة المراجعة :</strong> {status} — يتطلب مصادقة بشرية نهائية."
            ),
            "limits_title": "القيود المنهجية المسجّلة",
            "scope_title": "نطاق النظام وضمانات الخصوصية",
            "meta_project": "المشروع",
            "meta_type": "نوع التقييم",
            "meta_codes": "النصوص القانونية المغطاة",
            "meta_codes_val": "مدونة الأسرة، مدونة الشغل، قانون الالتزامات والعقود (ق.ل.ع)",
            "meta_langs": "اللغات المدعومة",
            "meta_privacy": "حماية المعطيات",
            "meta_privacy_val": "لا يتم عرض أي بيانات تقنية داخلية أو معطيات مستخدمين في هذه اللوحة.",
            "admin_expander": "🔐 دخول الإدارة (التفاصيل التقنية الداخلية)",
            "admin_pwd_label": "كلمة مرور الإدارة",
            "admin_unlock": "فتح التفاصيل الداخلية",
            "admin_lock": "قفل التفاصيل الداخلية",
            "admin_invalid": "كلمة المرور غير صحيحة.",
            "admin_locked_out": "تم قفل المحاولات مؤقتاً في هذه الجلسة.",
        }
    return {
        "lang_toggle": "🌐 FR / العربية",
        "title": "📊 Tableau de bord — Qualité du système",
        "subtitle": "Indicateurs synthétiques de performance et de fiabilité — Mahkama Digitale Marocaine",
        "missing_file": "Les données d'évaluation ne sont pas disponibles actuellement.",
        "read_error": "Impossible de charger les indicateurs d'évaluation pour le moment.",
        "badge_codes": "Codes couverts : Moudawana • Code du Travail • DOC",
        "badge_langs": "Langues",
        "langs_val": "Français / Arabe",
        "badge_eval": "Évaluation intégrée de bout en bout",
        "kpi_recall3": "Recall@3",
        "kpi_recall1_sub": "Recall@1 : {r1:.1f}%",
        "kpi_faith": "Fidélité juridique",
        "kpi_faith_sub": "Couverture des citations : {cit:.1f}%",
        "kpi_guard": "Précision Guardrails",
        "kpi_guard_sub": "Test de robustesse : {r:.2f}%",
        "kpi_gen": "Succès génération",
        "kpi_gen_sub": "Latence moyenne : {lat:.2f} s",
        "tab_ret": "🔎 Retrieval & Génération (FR / AR)",
        "tab_guard": "🛡️ Guardrails & Robustesse",
        "tab_faith": "⚖️ Fidélité & Citations",
        "tab_limits": "📋 Méthodologie & Limites",
        "global_rg": "Performance globale Retrieval & Génération",
        "lang_fr": "Français (FR)",
        "lang_ar": "Arabe (AR)",
        "recall_1": "Recall@1 (article attendu en 1re position)",
        "recall_3": "Recall@3 (article attendu dans le Top 3)",
        "recall_1_short": "Recall@1",
        "recall_3_short": "Recall@3",
        "guard_acc_short": "Précision Guardrails",
        "gen_rate": "Taux de succès de génération",
        "avg_lat": "Latence moyenne",
        "sec": "s",
        "guard_bench": "Benchmark principal Guardrails",
        "guard_rob": "Test de robustesse Guardrails",
        "accuracy": "Exactitude (Accuracy)",
        "precision": "Précision (Precision)",
        "recall": "Rappel (Recall)",
        "f1": "Score F1",
        "correct_refusal": "Taux de refus correct",
        "faith_panel": "Qualité juridique, fidélité et couverture",
        "faith_pct": "Réponses fidèles au contexte légal",
        "cit_cov": "Couverture des citations attendues",
        "ref_cov": "Couverture des réponses de référence",
        "review_notice": (
            "⚠️ <strong>Statut de revue :</strong> {status} — validation humaine requise."
        ),
        "limits_title": "Limites méthodologiques documentées",
        "scope_title": "Périmètre couvert et confidentialité",
        "meta_project": "Projet",
        "meta_type": "Type d'évaluation",
        "meta_codes": "Codes marocains couverts",
        "meta_codes_val": "Moudawana, Code du Travail, Dahir des Obligations et Contrats (DOC)",
        "meta_langs": "Langues supportées",
        "meta_privacy": "Confidentialité",
        "meta_privacy_val": "Aucune métadonnée interne (commit, compteurs détaillés, empreintes) n'est exposée publiquement.",
        "admin_expander": "🔐 Accès administrateur (audit technique interne)",
        "admin_pwd_label": "Mot de passe administrateur",
        "admin_unlock": "Déverrouiller l'audit interne",
        "admin_lock": "Verrouiller l'audit",
        "admin_invalid": "Mot de passe incorrect.",
        "admin_locked_out": "Trop de tentatives échouées pour cette session.",
    }


def _bar_html(label: str, pct: float, value_text: str | None = None, variant: str = "") -> str:
    clamped = max(0.0, min(100.0, float(pct)))
    val = value_text if value_text is not None else (f"{pct:.2f}%" if pct % 1 else f"{pct:.1f}%")
    cls = f"bar-fill {variant}".strip()
    return _clean_html(f"""
    <div class="bar-row">
        <div class="bar-header"><span>{_esc(label)}</span><span dir="ltr">{_esc(val)}</span></div>
        <div class="bar-track"><div class="{cls}" style="width:{clamped:.2f}%;"></div></div>
    </div>
    """)


def _render_guardrails_card(title: str, g: dict, t: dict, dir_attr: str) -> None:
    """Render public-safe guardrails percentages only (no raw question counts or confusion matrix)."""
    bars = (
        _bar_html(t["accuracy"], float(g.get("accuracy", 0)))
        + _bar_html(t["precision"], float(g.get("precision", 0)))
        + _bar_html(t["recall"], float(g.get("recall_classified", 0)), variant="gold")
        + _bar_html(t["f1"], float(g.get("f1_score_classified", 0)), variant="gold")
        + _bar_html(t["correct_refusal"], float(g.get("correct_refusal_rate", 0)))
    )

    st.markdown(
        _clean_html(f"""
        <div class="dash-panel" {dir_attr}>
            <div class="dash-panel-title">{_esc(title)}</div>
            {bars}
        </div>
        """),
        unsafe_allow_html=True,
    )


def _render_optional_admin_audit(data: dict, t: dict) -> None:
    """
    Show detailed internal audit ONLY if DASHBOARD_ADMIN_PASSWORD (>= 8 chars) is set in .env.
    Completely absent in normal public deployments.
    """
    configured_pwd = os.getenv("DASHBOARD_ADMIN_PASSWORD", "").strip()
    if len(configured_pwd) < 8:
        return

    with st.expander(t["admin_expander"], expanded=False):
        attempts = int(st.session_state.get("dash_admin_attempts", 0))
        unlocked = bool(st.session_state.get("dash_admin_unlocked", False))

        if unlocked:
            if st.button(t["admin_lock"], key="dash_admin_lock_btn"):
                st.session_state.dash_admin_unlocked = False
                st.rerun()
            st.json(data)
            return

        if attempts >= _MAX_ADMIN_ATTEMPTS:
            st.error(t["admin_locked_out"])
            return

        entered = st.text_input(
            t["admin_pwd_label"],
            type="password",
            key="dash_admin_pwd_input",
        )
        if st.button(t["admin_unlock"], key="dash_admin_unlock_btn"):
            if entered and hmac.compare_digest(entered.encode("utf-8"), configured_pwd.encode("utf-8")):
                st.session_state.dash_admin_unlocked = True
                st.session_state.dash_admin_attempts = 0
                st.rerun()
            else:
                st.session_state.dash_admin_attempts = attempts + 1
                st.error(t["admin_invalid"])


def render_dashboard() -> None:
    """Render the sanitized Evaluation Dashboard populated from evaluation_summary_final.json."""
    lang = st.session_state.get("lang", "fr")
    t = _get_texts(lang)
    dir_attr = 'dir="rtl"' if lang == "ar" else 'dir="ltr"'

    st.markdown(_clean_html(_build_dashboard_css(lang)), unsafe_allow_html=True)
    _inject_cleanup_js()

    # Top-right FR / العربية language toggle always visible on the Dashboard
    _, col_lang = st.columns([5.8, 1.4])
    with col_lang:
        if st.button(t["lang_toggle"], key="dashboard_topbar_lang", use_container_width=True):
            st.session_state.lang = "ar" if lang == "fr" else "fr"
            st.rerun()

    if not SUMMARY_PATH.exists():
        st.title(t["title"])
        st.warning(t["missing_file"])
        return

    try:
        data = _load_summary(str(SUMMARY_PATH), SUMMARY_PATH.stat().st_mtime)
    except Exception:
        logger.exception("Failed to load evaluation summary JSON")
        st.title(t["title"])
        st.error(t["read_error"])
        return

    rg = data.get("retrieval_generation", {})
    gb = data.get("guardrails_benchmark", {})
    gr = data.get("guardrails_robustness", {})
    by_lang = data.get("metrics_by_language", {})
    faith = data.get("faithfulness", {})
    limitations = data.get("limitations", [])

    # Hero banner (public-safe badges only: no commit hash, no strategy name, no question counts)
    st.markdown(
        _clean_html(f"""
        <div class="dash-hero" {dir_attr}>
            <h1 class="dash-hero-title">{_esc(t["title"])}</h1>
            <p class="dash-hero-sub">{_esc(t["subtitle"])}</p>
            <div class="dash-badges">
                <span class="dash-badge">⚖️ {_esc(t["badge_codes"])}</span>
                <span class="dash-badge">🌐 {_esc(t["badge_langs"])} : {_esc(t["langs_val"])}</span>
                <span class="dash-badge">✅ {_esc(t["badge_eval"])}</span>
            </div>
        </div>
        """),
        unsafe_allow_html=True,
    )

    # Top 4 KPI Cards (percentages & latency only — no raw answered/unanswered/error counts)
    r1 = float(rg.get("recall_at_1", 0.0))
    r3 = float(rg.get("recall_at_3", 0.0))
    gen_rate = float(rg.get("generation_success_rate", 0.0))
    avg_lat = float(rg.get("average_latency_seconds", 0.0))

    faith_pct = float(faith.get("faithfulness_percentage", 0.0))
    cit_cov = float(faith.get("expected_citation_coverage_percentage", 0.0))

    gb_acc = float(gb.get("accuracy", 0.0))
    gr_acc = float(gr.get("accuracy", 0.0))

    st.markdown(
        _clean_html(f"""
        <div class="kpi-grid">
            <div class="kpi-card" {dir_attr}>
                <div class="kpi-label">{_esc(t["kpi_recall3"])}</div>
                <div class="kpi-value" dir="ltr">{r3:.1f}%</div>
                <div class="kpi-sub">{_esc(t["kpi_recall1_sub"].format(r1=r1))}</div>
            </div>
            <div class="kpi-card gold-top" {dir_attr}>
                <div class="kpi-label">{_esc(t["kpi_faith"])}</div>
                <div class="kpi-value" dir="ltr">{faith_pct:.2f}%</div>
                <div class="kpi-sub">{_esc(t["kpi_faith_sub"].format(cit=cit_cov))}</div>
            </div>
            <div class="kpi-card" {dir_attr}>
                <div class="kpi-label">{_esc(t["kpi_guard"])}</div>
                <div class="kpi-value" dir="ltr">{gb_acc:.1f}%</div>
                <div class="kpi-sub">{_esc(t["kpi_guard_sub"].format(r=gr_acc))}</div>
            </div>
            <div class="kpi-card gold-top" {dir_attr}>
                <div class="kpi-label">{_esc(t["kpi_gen"])}</div>
                <div class="kpi-value" dir="ltr">{gen_rate:.0f}%</div>
                <div class="kpi-sub">{_esc(t["kpi_gen_sub"].format(lat=avg_lat))}</div>
            </div>
        </div>
        """),
        unsafe_allow_html=True,
    )

    render_geometric_divider()

    tab_ret, tab_guard, tab_faith, tab_limits = st.tabs(
        [t["tab_ret"], t["tab_guard"], t["tab_faith"], t["tab_limits"]]
    )

    # ── TAB 1: Retrieval & Generation (Global + FR vs AR, percentages & latency only) ──
    with tab_ret:
        global_bars = (
            _bar_html(t["recall_1"], r1, f"{r1:.1f}%", variant="gold")
            + _bar_html(t["recall_3"], r3, f"{r3:.1f}%")
            + _bar_html(t["gen_rate"], gen_rate, f"{gen_rate:.0f}%")
        )
        st.markdown(
            _clean_html(f"""
            <div class="dash-panel" {dir_attr}>
                <div class="dash-panel-title">{_esc(t["global_rg"])}</div>
                {global_bars}
                <div class="kpi-sub">⏱️ {_esc(t["avg_lat"])} : <strong>{avg_lat:.2f} {_esc(t["sec"])}</strong></div>
            </div>
            """),
            unsafe_allow_html=True,
        )

        col_fr, col_ar = st.columns(2)
        lang_cards = [
            (col_fr, "fr", f"🇫🇷 {t['lang_fr']}"),
            (col_ar, "ar", f"🇲🇦 {t['lang_ar']}"),
        ]
        max_lat = max(
            float(by_lang.get("fr", {}).get("retrieval_generation", {}).get("average_latency_seconds", 1.0)),
            float(by_lang.get("ar", {}).get("retrieval_generation", {}).get("average_latency_seconds", 1.0)),
            1.0,
        )
        for col, code, title_lbl in lang_cards:
            l_data = by_lang.get(code, {})
            l_rg = l_data.get("retrieval_generation", {})
            l_g = l_data.get("guardrails", {})
            l_lat = float(l_rg.get("average_latency_seconds", 0.0))
            lat_pct = (l_lat / max_lat) * 100.0
            with col:
                bars = (
                    _bar_html(t["recall_1_short"], float(l_rg.get("recall_at_1", 0.0)), variant="gold")
                    + _bar_html(t["recall_3_short"], float(l_rg.get("recall_at_3", 0.0)))
                    + _bar_html(
                        t["gen_rate"],
                        float(l_rg.get("generation_success_rate", 0.0)),
                        f"{float(l_rg.get('generation_success_rate', 0)):.0f}%",
                    )
                    + _bar_html(t["guard_acc_short"], float(l_g.get("accuracy", 0.0)))
                    + _bar_html(t["avg_lat"], lat_pct, f"{l_lat:.2f} {t['sec']}", variant="gold")
                )
                st.markdown(
                    _clean_html(f"""
                    <div class="dash-panel" {dir_attr}>
                        <div class="dash-panel-title">{_esc(title_lbl)}</div>
                        {bars}
                    </div>
                    """),
                    unsafe_allow_html=True,
                )

    # ── TAB 2: Guardrails Benchmark & Robustness (sanitized) ─────────────────
    with tab_guard:
        col_b, col_r = st.columns(2)
        with col_b:
            _render_guardrails_card(f"🛡️ {t['guard_bench']}", gb, t, dir_attr)
        with col_r:
            _render_guardrails_card(f"🧪 {t['guard_rob']}", gr, t, dir_attr)

    # ── TAB 3: Faithfulness & Citations (no raw counts or failed question IDs) ─
    with tab_faith:
        review_status_lbl = _esc(_translate_value(faith.get("review_status", "—"), lang))
        if faith.get("human_validation_required", False):
            st.markdown(
                _clean_html(f"""
                <div class="status-banner" {dir_attr}>
                    {t["review_notice"].format(status=review_status_lbl)}
                </div>
                """),
                unsafe_allow_html=True,
            )

        ref_cov = float(faith.get("reference_answer_coverage_percentage", 0.0))
        faith_bars = (
            _bar_html(t["faith_pct"], faith_pct, f"{faith_pct:.2f}%", variant="gold")
            + _bar_html(t["cit_cov"], cit_cov, f"{cit_cov:.1f}%")
            + _bar_html(t["ref_cov"], ref_cov, f"{ref_cov:.2f}%")
        )
        st.markdown(
            _clean_html(f"""
            <div class="dash-panel" {dir_attr}>
                <div class="dash-panel-title">⚖️ {_esc(t["faith_panel"])}</div>
                {faith_bars}
            </div>
            """),
            unsafe_allow_html=True,
        )

    # ── TAB 4: Methodology & Limitations (no commit, file paths, SHA-256 or raw JSON) ──
    with tab_limits:
        translated_limits = [_esc(_translate_value(lim, lang)) for lim in limitations]
        items_html = "".join(f"<li style='margin-bottom:6px;'>{lim}</li>" for lim in translated_limits)
        project_val = _esc(_translate_value(data.get("project", "—"), lang))
        eval_type_val = _esc(_translate_value(data.get("evaluation_type", "—"), lang))

        st.markdown(
            _clean_html(f"""
            <div class="dash-panel" {dir_attr}>
                <div class="dash-panel-title">⚠️ {_esc(t["limits_title"])}</div>
                <ul style="margin:0;padding-inline-start:1.25rem;line-height:1.6;font-size:0.88rem;color:#2E3531;">
                    {items_html}
                </ul>
            </div>
            <div class="dash-panel" {dir_attr}>
                <div class="dash-panel-title">🔐 {_esc(t["scope_title"])}</div>
                <table class="meta-table">
                    <tr><td>{_esc(t["meta_project"])}</td><td>{project_val}</td></tr>
                    <tr><td>{_esc(t["meta_type"])}</td><td>{eval_type_val}</td></tr>
                    <tr><td>{_esc(t["meta_codes"])}</td><td>{_esc(t["meta_codes_val"])}</td></tr>
                    <tr><td>{_esc(t["meta_langs"])}</td><td>{_esc(t["langs_val"])}</td></tr>
                    <tr><td>{_esc(t["meta_privacy"])}</td><td>{_esc(t["meta_privacy_val"])}</td></tr>
                </table>
            </div>
            """),
            unsafe_allow_html=True,
        )

        _render_optional_admin_audit(data, t)


__all__ = ["render_dashboard"]