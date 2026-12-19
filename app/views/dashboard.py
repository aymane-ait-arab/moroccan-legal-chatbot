"""
Evaluation Dashboard View — Moroccan Legal Chatbot (Mahkama Digitale)
Dynamically loads `evaluation/evaluation_summary_final.json` and renders:
- Built-in top-right FR / العربية language toggle
- Complete French & Arabic translation (including JSON limitations, review status, and traceability fields)
- Proper RTL layout for Arabic while keeping technical IDs/hashes cleanly LTR
"""
import json
from pathlib import Path
import streamlit as st
import streamlit.components.v1 as components

from app.styles.theme import render_geometric_divider


PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
SUMMARY_PATH = PROJECT_ROOT / "evaluation" / "evaluation_summary_final.json"


# Translations for known English values coming from evaluation_summary_final.json
LIMITATION_TRANSLATIONS = {
    "Evaluation on development benchmark.": {
        "fr": "Évaluation réalisée sur le benchmark de développement.",
        "ar": "أُجري التقييم على مجموعة الاختبار التطويرية.",
    },
    "All three supported laws searched without expected-law filtering.": {
        "fr": "Recherche effectuée sur les trois codes marocains sans filtrage préalable par loi attendue.",
        "ar": "تم البحث في المدونات القانونية الثلاث دون تصفية مسبقة حسب القانون المتوقع.",
    },
    "Small additional guardrails robustness test.": {
        "fr": "Test complémentaire de robustesse des garde-fous mené sur un échantillon réduit.",
        "ar": "اختبار إضافي لمتانة أنظمة الحماية على عينة محدودة.",
    },
    "Gemini and Groq fallback used.": {
        "fr": "Utilisation de Gemini avec bascule automatique (fallback) vers Groq.",
        "ar": "استخدام نموذج Gemini مع التحويل الاحتياطي التلقائي إلى Groq.",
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
    "Strategy F": {
        "fr": "Stratégie F",
        "ar": "الاستراتيجية F",
    },
    "preliminary_ai_assisted": {
        "fr": "Préliminaire assistée par IA",
        "ar": "أولي بمساعدة الذكاء الاصطناعي",
    },
}


def _translate_value(raw: str, lang: str) -> str:
    """Translate known English metadata/limitation strings into FR or AR."""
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
    .bar-fill.warn {{ background: linear-gradient(90deg, #B95826, #DF7C3E); }}

    .cm-grid {{
        display: grid;
        grid-template-columns: repeat(2, 1fr);
        gap: 10px;
        margin-top: 8px;
    }}
    .cm-cell {{
        border-radius: 10px;
        padding: 10px 12px;
        text-align: center;
        border: 1px solid rgba(13, 79, 60, 0.16);
    }}
    .cm-cell.good {{ background: rgba(13, 79, 60, 0.09); }}
    .cm-cell.zero {{ background: rgba(240, 236, 226, 0.7); }}
    .cm-cell.alert {{ background: rgba(185, 88, 38, 0.13); border-color: rgba(185, 88, 38, 0.35); }}
    .cm-num {{
        font-size: 1.4rem;
        font-weight: 800;
        color: #0D4F3C;
        line-height: 1.1;
    }}
    .cm-cell.alert .cm-num {{ color: #A64015; }}
    .cm-lbl {{
        font-size: 0.74rem;
        font-weight: 600;
        color: #4D473E;
        margin-top: 2px;
    }}

    .id-pills {{
        display: flex;
        flex-wrap: wrap;
        gap: 7px;
        margin-top: 8px;
    }}
    .id-pill {{
        display: inline-block;
        padding: 3px 10px;
        border-radius: 999px;
        font-size: 0.8rem;
        font-weight: 700;
        background: rgba(185, 88, 38, 0.12);
        border: 1px solid rgba(185, 88, 38, 0.35);
        color: #8F3710;
    }}
    .id-pill.ok {{
        background: rgba(13, 79, 60, 0.12);
        border-color: rgba(13, 79, 60, 0.35);
        color: #0D4F3C;
    }}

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


def _clean_html(html: str) -> str:
    return "\n".join(line.strip() for line in html.splitlines() if line.strip())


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
            "title": "📊 لوحة تقييم النظام القانوني (RAG)",
            "subtitle": "النتائج النهائية للتقييم الشامل من البداية إلى النهاية — المحكمة الرقمية المغربية",
            "missing_file": "لم يتم العثور على ملف `evaluation/evaluation_summary_final.json`.",
            "read_error": "حدث خطأ أثناء قراءة ملف النتائج",
            "badge_strategy": "الاستراتيجية",
            "badge_commit": "نسخة الخلفية",
            "badge_questions": "سؤالاً في المعيار",
            "badge_scope": "{in_q} داخل النطاق • {out_q} خارج النطاق",
            "badge_langs": "اللغات المدعومة",
            "langs_val": "الفرنسية / العربية",
            "kpi_recall3": "الاسترجاع (Recall@3)",
            "kpi_recall1_sub": "المرتبة الأولى (Recall@1) : {r1:.1f}% على {q} سؤالاً",
            "kpi_faith": "الأمانة للنص القانوني",
            "kpi_faith_sub": "{ok}/{tot} إجابة أمينة • تغطية الاستشهادات {cit:.1f}%",
            "kpi_guard": "دقة أنظمة الحماية",
            "kpi_guard_sub": "المعيار {b:.1f}% ({bt} س.) • المتانة {r:.2f}% ({rt} س.)",
            "kpi_gen": "نجاح التوليد والسرعة",
            "kpi_gen_sub": "متوسط زمن الاستجابة {lat:.2f} ث. • أخطاء تقنية : {err}",
            "tab_ret": "🔎 الاسترجاع والتوليد",
            "tab_guard": "🛡️ الحماية والمتانة",
            "tab_faith": "⚖️ الأمانة والاستشهادات",
            "tab_limits": "📋 القيود والتتبع",
            "global_rg": "الأداء الإجمالي للاسترجاع والتوليد",
            "lang_fr": "الفرنسية",
            "lang_ar": "العربية",
            "lang_sub": "{q} سؤالاً • {gq} اختبار حماية",
            "recall_1": "الاسترجاع في المرتبة الأولى (Recall@1)",
            "recall_3": "الاسترجاع ضمن أفضل 3 مواد (Recall@3)",
            "recall_1_short": "المرتبة الأولى (Recall@1)",
            "recall_3_short": "أفضل 3 مواد (Recall@3)",
            "guard_acc_short": "دقة الحماية",
            "gen_rate": "نسبة نجاح التوليد",
            "avg_lat": "متوسط زمن الاستجابة",
            "tech_err": "الأخطاء التقنية",
            "sec": "ثانية",
            "qs": "سؤالاً",
            "guard_bench": "اختبار المعيار الرئيسي للحماية",
            "guard_rob": "اختبار المتانة للحماية",
            "accuracy": "الدقة الإجمالية",
            "precision": "الضبط",
            "recall": "الاستدعاء",
            "f1": "معيار F1",
            "correct_refusal": "نسبة الرفض الصحيح",
            "missed_refusal": "نسبة الرفض الفائت",
            "tp": "رفض صحيح (TP)",
            "tn": "قبول صحيح (TN)",
            "fp": "رفض خاطئ (FP)",
            "fn": "رفض فائت (FN)",
            "faith_panel": "مؤشرات الأمانة وتغطية المراجع القانونية",
            "faith_pct": "نسبة الإجابات الأمينة للنص القانوني",
            "cit_cov": "تغطية المواد المتوقعة في الاستشهادات",
            "ref_cov": "تغطية الإجابة المرجعية",
            "review_notice": (
                "⚠️ <strong>حالة المراجعة :</strong> {status} — يتطلب مصادقة بشرية نهائية."
            ),
            "flagged_title": "الأسئلة التي تحتاج مراجعة بشرية",
            "faith_failed": "معرّفات الأسئلة غير المطابقة للأمانة",
            "cov_failed": "معرّفات الأسئلة ذات نقص في التغطية",
            "id_prefix": "سؤال #",
            "none_flagged": "لا توجد حالات مسجلة",
            "limits_title": "القيود المنهجية المسجّلة",
            "trace_title": "التتبع التقني ومصدر البيانات",
            "meta_project": "المشروع",
            "meta_type": "نوع التقييم",
            "meta_strategy": "الاستراتيجية",
            "meta_commit": "نسخة الخلفية (Commit)",
            "meta_source": "الملف المصدر",
            "meta_sha": "البصمة الرقمية (SHA-256)",
            "raw_json": "📄 عرض ملف JSON الكامل",
        }
    return {
        "lang_toggle": "🌐 FR / العربية",
        "title": "📊 Tableau de bord — Évaluation RAG",
        "subtitle": "Résultats finaux de l'évaluation intégrée de bout en bout — Mahkama Digitale Marocaine",
        "missing_file": "Le fichier `evaluation/evaluation_summary_final.json` est introuvable.",
        "read_error": "Erreur lors de la lecture du fichier JSON",
        "badge_strategy": "Stratégie",
        "badge_commit": "Commit backend",
        "badge_questions": "questions benchmark",
        "badge_scope": "{in_q} dans le périmètre • {out_q} hors périmètre",
        "badge_langs": "Langues",
        "langs_val": "Français / Arabe",
        "kpi_recall3": "Recall@3",
        "kpi_recall1_sub": "Recall@1 : {r1:.1f}% sur {q} questions",
        "kpi_faith": "Fidélité juridique",
        "kpi_faith_sub": "{ok}/{tot} réponses fidèles • Citations attendues {cit:.1f}%",
        "kpi_guard": "Précision Guardrails",
        "kpi_guard_sub": "Benchmark {b:.1f}% ({bt} q.) • Robustesse {r:.2f}% ({rt} q.)",
        "kpi_gen": "Succès génération",
        "kpi_gen_sub": "Latence moyenne {lat:.2f} s • Erreurs techniques : {err}",
        "tab_ret": "🔎 Retrieval & Génération (FR / AR)",
        "tab_guard": "🛡️ Guardrails & Robustesse",
        "tab_faith": "⚖️ Fidélité & Citations",
        "tab_limits": "📋 Limites & Traçabilité",
        "global_rg": "Performance globale Retrieval & Génération",
        "lang_fr": "Français (FR)",
        "lang_ar": "Arabe (AR)",
        "lang_sub": "{q} questions • {gq} tests Guardrails",
        "recall_1": "Recall@1 (article attendu en 1re position)",
        "recall_3": "Recall@3 (article attendu dans le Top 3)",
        "recall_1_short": "Recall@1",
        "recall_3_short": "Recall@3",
        "guard_acc_short": "Précision Guardrails",
        "gen_rate": "Taux de succès de génération",
        "avg_lat": "Latence moyenne",
        "tech_err": "Erreurs techniques",
        "sec": "s",
        "qs": "questions",
        "guard_bench": "Benchmark principal Guardrails",
        "guard_rob": "Test de robustesse Guardrails",
        "accuracy": "Exactitude (Accuracy)",
        "precision": "Précision (Precision)",
        "recall": "Rappel (Recall)",
        "f1": "Score F1",
        "correct_refusal": "Taux de refus correct",
        "missed_refusal": "Taux de refus manqué",
        "tp": "Refus corrects (TP)",
        "tn": "Acceptations correctes (TN)",
        "fp": "Faux refus (FP)",
        "fn": "Refus manqués (FN)",
        "faith_panel": "Qualité juridique, fidélité et couverture",
        "faith_pct": "Réponses fidèles au contexte légal",
        "cit_cov": "Couverture des citations attendues",
        "ref_cov": "Couverture des réponses de référence",
        "review_notice": (
            "⚠️ <strong>Statut de revue :</strong> {status} — validation humaine requise."
        ),
        "flagged_title": "Questions signalées pour revue humaine",
        "faith_failed": "IDs échoués en fidélité",
        "cov_failed": "IDs échoués en couverture",
        "id_prefix": "Q#",
        "none_flagged": "Aucun ID signalé",
        "limits_title": "Limites méthodologiques documentées",
        "trace_title": "Traçabilité et provenance du benchmark",
        "meta_project": "Projet",
        "meta_type": "Type d'évaluation",
        "meta_strategy": "Stratégie",
        "meta_commit": "Commit backend",
        "meta_source": "Fichier source",
        "meta_sha": "Empreinte SHA-256",
        "raw_json": "📄 Inspecter le JSON brut (`evaluation_summary_final.json`)",
    }


def _bar_html(label: str, pct: float, value_text: str | None = None, variant: str = "") -> str:
    clamped = max(0.0, min(100.0, float(pct)))
    val = value_text if value_text is not None else (f"{pct:.2f}%" if pct % 1 else f"{pct:.1f}%")
    cls = f"bar-fill {variant}".strip()
    return _clean_html(f"""
    <div class="bar-row">
        <div class="bar-header"><span>{label}</span><span dir="ltr">{val}</span></div>
        <div class="bar-track"><div class="{cls}" style="width:{clamped:.2f}%;"></div></div>
    </div>
    """)


def _render_guardrails_card(title: str, g: dict, t: dict, dir_attr: str) -> None:
    tp = int(g.get("true_positive", 0))
    tn = int(g.get("true_negative", 0))
    fp = int(g.get("false_positive", 0))
    fn = int(g.get("false_negative", 0))
    tot = int(g.get("total_questions", tp + tn + fp + fn))

    fp_cls = "alert" if fp > 0 else "zero"
    fn_cls = "alert" if fn > 0 else "zero"
    missed_var = "warn" if float(g.get("missed_refusal_rate", 0)) > 0 else ""

    bars = (
        _bar_html(t["accuracy"], float(g.get("accuracy", 0)))
        + _bar_html(t["precision"], float(g.get("precision", 0)))
        + _bar_html(t["recall"], float(g.get("recall_classified", 0)), variant="gold")
        + _bar_html(t["f1"], float(g.get("f1_score_classified", 0)), variant="gold")
        + _bar_html(t["correct_refusal"], float(g.get("correct_refusal_rate", 0)))
        + _bar_html(t["missed_refusal"], float(g.get("missed_refusal_rate", 0)), variant=missed_var)
    )

    st.markdown(
        _clean_html(f"""
        <div class="dash-panel" {dir_attr}>
            <div class="dash-panel-title">{title} ({tot} {t["qs"]})</div>
            {bars}
            <div class="cm-grid">
                <div class="cm-cell good"><div class="cm-num">{tp}</div><div class="cm-lbl">{t["tp"]}</div></div>
                <div class="cm-cell good"><div class="cm-num">{tn}</div><div class="cm-lbl">{t["tn"]}</div></div>
                <div class="cm-cell {fp_cls}"><div class="cm-num">{fp}</div><div class="cm-lbl">{t["fp"]}</div></div>
                <div class="cm-cell {fn_cls}"><div class="cm-num">{fn}</div><div class="cm-lbl">{t["fn"]}</div></div>
            </div>
        </div>
        """),
        unsafe_allow_html=True,
    )


def render_dashboard() -> None:
    """Render the Evaluation Dashboard populated from evaluation/evaluation_summary_final.json."""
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
    except Exception as exc:
        st.title(t["title"])
        st.error(f"{t['read_error']} : {exc}")
        return

    rg = data.get("retrieval_generation", {})
    gb = data.get("guardrails_benchmark", {})
    gr = data.get("guardrails_robustness", {})
    by_lang = data.get("metrics_by_language", {})
    faith = data.get("faithfulness", {})
    limitations = data.get("limitations", [])

    strategy = _translate_value(data.get("strategy", "—"), lang)
    commit = data.get("backend_commit", "—")
    total_q = data.get("benchmark_questions", 0)
    in_q = data.get("in_scope_questions", 0)
    out_q = data.get("out_of_scope_questions", 0)
    scope_txt = t["badge_scope"].format(in_q=in_q, out_q=out_q)

    # Hero banner
    st.markdown(
        _clean_html(f"""
        <div class="dash-hero" {dir_attr}>
            <h1 class="dash-hero-title">{t["title"]}</h1>
            <p class="dash-hero-sub">{t["subtitle"]}</p>
            <div class="dash-badges">
                <span class="dash-badge">⚙️ {t["badge_strategy"]} : {strategy}</span>
                <span class="dash-badge">🔖 {t["badge_commit"]} : <span dir="ltr">{commit}</span></span>
                <span class="dash-badge">🧪 {total_q} {t["badge_questions"]} ({scope_txt})</span>
                <span class="dash-badge">🌐 {t["badge_langs"]} : {t["langs_val"]}</span>
            </div>
        </div>
        """),
        unsafe_allow_html=True,
    )

    # Top 4 KPI Cards
    r1 = float(rg.get("recall_at_1", 0.0))
    r3 = float(rg.get("recall_at_3", 0.0))
    rg_q = int(rg.get("questions", in_q))
    gen_rate = float(rg.get("generation_success_rate", 0.0))
    avg_lat = float(rg.get("average_latency_seconds", 0.0))
    tech_err = int(rg.get("technical_errors", 0))

    faith_pct = float(faith.get("faithfulness_percentage", 0.0))
    faith_ok = int(faith.get("faithful_answers", 0))
    faith_tot = int(faith.get("total_questions", rg_q))
    cit_cov = float(faith.get("expected_citation_coverage_percentage", 0.0))

    gb_acc = float(gb.get("accuracy", 0.0))
    gb_tot = int(gb.get("total_questions", total_q))
    gr_acc = float(gr.get("accuracy", 0.0))
    gr_tot = int(gr.get("total_questions", 0))

    st.markdown(
        _clean_html(f"""
        <div class="kpi-grid">
            <div class="kpi-card" {dir_attr}>
                <div class="kpi-label">{t["kpi_recall3"]}</div>
                <div class="kpi-value" dir="ltr">{r3:.1f}%</div>
                <div class="kpi-sub">{t["kpi_recall1_sub"].format(r1=r1, q=rg_q)}</div>
            </div>
            <div class="kpi-card gold-top" {dir_attr}>
                <div class="kpi-label">{t["kpi_faith"]}</div>
                <div class="kpi-value" dir="ltr">{faith_pct:.2f}%</div>
                <div class="kpi-sub">{t["kpi_faith_sub"].format(ok=faith_ok, tot=faith_tot, cit=cit_cov)}</div>
            </div>
            <div class="kpi-card" {dir_attr}>
                <div class="kpi-label">{t["kpi_guard"]}</div>
                <div class="kpi-value" dir="ltr">{gb_acc:.1f}%</div>
                <div class="kpi-sub">{t["kpi_guard_sub"].format(b=gb_acc, bt=gb_tot, r=gr_acc, rt=gr_tot)}</div>
            </div>
            <div class="kpi-card gold-top" {dir_attr}>
                <div class="kpi-label">{t["kpi_gen"]}</div>
                <div class="kpi-value" dir="ltr">{gen_rate:.0f}%</div>
                <div class="kpi-sub">{t["kpi_gen_sub"].format(lat=avg_lat, err=tech_err)}</div>
            </div>
        </div>
        """),
        unsafe_allow_html=True,
    )

    render_geometric_divider()

    tab_ret, tab_guard, tab_faith, tab_limits = st.tabs(
        [t["tab_ret"], t["tab_guard"], t["tab_faith"], t["tab_limits"]]
    )

    # ── TAB 1: Retrieval & Generation (Global + FR vs AR) ────────────────────
    with tab_ret:
        global_bars = (
            _bar_html(t["recall_1"], r1, f"{r1:.1f}%", variant="gold")
            + _bar_html(t["recall_3"], r3, f"{r3:.1f}%")
            + _bar_html(t["gen_rate"], gen_rate, f"{gen_rate:.0f}%")
        )
        st.markdown(
            _clean_html(f"""
            <div class="dash-panel" {dir_attr}>
                <div class="dash-panel-title">{t["global_rg"]} ({rg_q} {t["qs"]})</div>
                {global_bars}
                <div class="kpi-sub">⏱️ {t["avg_lat"]} : <strong>{avg_lat:.3f} {t["sec"]}</strong> &nbsp;•&nbsp; ⚙️ {t["tech_err"]} : <strong>{tech_err}</strong></div>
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
            l_sub = t["lang_sub"].format(q=l_rg.get("questions", 0), gq=l_g.get("total_questions", 0))
            with col:
                bars = (
                    _bar_html(t["recall_1_short"], float(l_rg.get("recall_at_1", 0.0)), variant="gold")
                    + _bar_html(t["recall_3_short"], float(l_rg.get("recall_at_3", 0.0)))
                    + _bar_html(t["gen_rate"], float(l_rg.get("generation_success_rate", 0.0)), f"{float(l_rg.get('generation_success_rate', 0)):.0f}%")
                    + _bar_html(t["guard_acc_short"], float(l_g.get("accuracy", 0.0)))
                    + _bar_html(t["avg_lat"], lat_pct, f"{l_lat:.3f} {t['sec']}", variant="gold")
                )
                st.markdown(
                    _clean_html(f"""
                    <div class="dash-panel" {dir_attr}>
                        <div class="dash-panel-title">{title_lbl} ({l_sub})</div>
                        {bars}
                    </div>
                    """),
                    unsafe_allow_html=True,
                )

    # ── TAB 2: Guardrails Benchmark & Robustness ─────────────────────────────
    with tab_guard:
        col_b, col_r = st.columns(2)
        with col_b:
            _render_guardrails_card(f"🛡️ {t['guard_bench']}", gb, t, dir_attr)
        with col_r:
            _render_guardrails_card(f"🧪 {t['guard_rob']}", gr, t, dir_attr)

    # ── TAB 3: Faithfulness & Citations ──────────────────────────────────────
    with tab_faith:
        review_status_lbl = _translate_value(faith.get("review_status", "—"), lang)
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
            _bar_html(t["faith_pct"], faith_pct, f"{faith_pct:.2f}% ({faith_ok}/{faith_tot})", variant="gold")
            + _bar_html(t["cit_cov"], cit_cov, f"{cit_cov:.1f}%")
            + _bar_html(t["ref_cov"], ref_cov, f"{ref_cov:.2f}%")
        )
        st.markdown(
            _clean_html(f"""
            <div class="dash-panel" {dir_attr}>
                <div class="dash-panel-title">⚖️ {t["faith_panel"]}</div>
                {faith_bars}
            </div>
            """),
            unsafe_allow_html=True,
        )

        failed_f = faith.get("faithfulness_failed_ids", [])
        failed_c = faith.get("coverage_failed_ids", [])
        pills_f = (
            "".join(f'<span class="id-pill">{t["id_prefix"]}{i}</span>' for i in failed_f)
            if failed_f
            else f'<span class="id-pill ok">{t["none_flagged"]}</span>'
        )
        pills_c = (
            "".join(f'<span class="id-pill">{t["id_prefix"]}{i}</span>' for i in failed_c)
            if failed_c
            else f'<span class="id-pill ok">{t["none_flagged"]}</span>'
        )
        st.markdown(
            _clean_html(f"""
            <div class="dash-panel" {dir_attr}>
                <div class="dash-panel-title">🔍 {t["flagged_title"]}</div>
                <div class="kpi-sub"><strong>{t["faith_failed"]} ({len(failed_f)}) :</strong></div>
                <div class="id-pills">{pills_f}</div>
                <div class="kpi-sub" style="margin-top:12px;"><strong>{t["cov_failed"]} ({len(failed_c)}) :</strong></div>
                <div class="id-pills">{pills_c}</div>
            </div>
            """),
            unsafe_allow_html=True,
        )

    # ── TAB 4: Limitations & Traceability ────────────────────────────────────
    with tab_limits:
        translated_limits = [_translate_value(lim, lang) for lim in limitations]
        items_html = "".join(f"<li style='margin-bottom:6px;'>{lim}</li>" for lim in translated_limits)
        project_val = _translate_value(data.get("project", "—"), lang)
        eval_type_val = _translate_value(data.get("evaluation_type", "—"), lang)

        st.markdown(
            _clean_html(f"""
            <div class="dash-panel" {dir_attr}>
                <div class="dash-panel-title">⚠️ {t["limits_title"]}</div>
                <ul style="margin:0;padding-inline-start:1.25rem;line-height:1.6;font-size:0.88rem;color:#2E3531;">
                    {items_html}
                </ul>
            </div>
            <div class="dash-panel" {dir_attr}>
                <div class="dash-panel-title">🔐 {t["trace_title"]}</div>
                <table class="meta-table">
                    <tr><td>{t["meta_project"]}</td><td>{project_val}</td></tr>
                    <tr><td>{t["meta_type"]}</td><td>{eval_type_val}</td></tr>
                    <tr><td>{t["meta_strategy"]}</td><td>{strategy}</td></tr>
                    <tr><td>{t["meta_commit"]}</td><td><span class="tech-code">{commit}</span></td></tr>
                    <tr><td>{t["meta_source"]}</td><td><span class="tech-code">{data.get("source_file", "—")}</span></td></tr>
                    <tr><td>{t["meta_sha"]}</td><td><span class="tech-code">{data.get("source_sha256", "—")}</span></td></tr>
                </table>
            </div>
            """),
            unsafe_allow_html=True,
        )
        with st.expander(t["raw_json"], expanded=False):
            st.json(data)


__all__ = ["render_dashboard"]