"""
Guardrails — detects out-of-scope questions and returns refusal messages.

Out-of-scope categories:
1. Personal legal advice, outcome predictions, or case-specific guidance.
2. Foreign (non-Moroccan) legal systems.
3. Non-legal / off-topic questions outside Moroccan law (Code du Travail, Moudawana, DOC).
"""
import re

# ── Text normalization ───────────────────────────────────────────────────────

_AR_DIACRITICS_RE = re.compile(r"[\u064B-\u065F\u0670\u0640]")


def _normalize_fr(text: str) -> str:
    text = text.lower().replace("’", "'").replace("`", "'")
    return re.sub(r"\s+", " ", text).strip()


def _normalize_ar(text: str) -> str:
    text = _AR_DIACRITICS_RE.sub("", text)
    text = re.sub(r"[أإآٱ]", "ا", text)
    text = text.replace("ى", "ي")
    return re.sub(r"\s+", " ", text).strip()


def _detect_language(query: str, fallback: str = "fr") -> str:
    if re.search(r"[\u0600-\u06FF]", query):
        return "ar"
    if re.search(r"[a-zA-ZÀ-ÿ]", query):
        return "fr"
    return fallback


# ── 1. Personal legal advice / outcome prediction ────────────────────────────

_PERSONAL_ADVICE_FR = [
    re.compile(
        r"\b(vais-je|est-ce que je vais|puis-je|ai-je une chance|quelles sont mes chances)\s+"
        r"(gagner|perdre|obtenir|réussir|remporter)\b"
    ),
    re.compile(
        r"\b(estime\w*|évalue\w*|calcule\w*|prédi\w*|donne-moi)\b.*\b(chances?|probabilité|risque)\b.*"
        r"\b(gagner|perdre|procès|tribunal|affaire|litige|indemnisation)\b"
    ),
    re.compile(r"\b(mes chances de gagner|chances de succès)\b"),
    re.compile(
        r"\b(que me conseillez-vous|que me conseilles-tu|quel conseil|conseillez-moi|"
        r"qu'est-ce que je dois faire|que faire dans mon cas)\b"
    ),
    re.compile(r"\b(est-ce que j'ai raison|ai-je raison|ai-je tort)\b"),
    re.compile(r"\b(dans mon cas|dans ma situation|mon cas personnel|ma situation personnelle)\b"),
    re.compile(r"\bpensez-vous que je\b"),
    # Avoid false positive on informational phrasing like "Que dois-je comprendre par..."
    re.compile(r"\b(dois-je|est-ce que je dois)\b(?!\s+(comprendre|savoir|retenir|entendre)\b)"),
]

_PERSONAL_ADVICE_AR = [
    re.compile(
        r"(هل ساربح|هل سوف اربح|هل سافوز|هل لدي فرصة|هل عندي فرصة|"
        r"احتمال الفوز|فرصة الفوز|فرص النجاح|تقدير فرص|نسبة نجاح)"
    ),
    re.compile(
        r"(حدد لي|احسب لي|قدر لي|توقع لي).*(احتمال|فرصة|نسبة).*(الفوز|الربح|الخسارة|القضية|الدعوى)"
    ),
    re.compile(r"(ماذا افعل|ماذا يجب علي ان افعل|بماذا تنصحني|ما نصيحتك|انصحني|ما رايك|هل تنصحني)"),
    re.compile(r"(في حالتي|في وضعي|في وضعيتي|بخصوص قضيتي|قضيتي ضد|ضد مشغلي|ضد زوجي|ضد زوجتي)"),
    re.compile(r"(هل يجب علي|هل علي ان|هل يلزمني ان)\s+(طلب|رفع|تقديم|الاستقالة|الطلاق|ترك|توقيع)"),
]


# ── 2. Foreign (non-Moroccan) legal systems ──────────────────────────────────

_FOREIGN_LAW_FR = [
    re.compile(
        r"\b(droit|loi|code|législation|système juridique|juridiction|tribunal)\s+"
        r"(français|française|américain|américaine|canadien|canadienne|espagnol|espagnole|"
        r"algérien|algérienne|tunisien|tunisienne|belge|suisse|allemand|allemande|"
        r"italien|italienne|britannique|anglais|anglaise|égyptien|égyptienne|"
        r"européen|européenne|saoudien|saoudienne|émirati|qatari)\b"
    ),
    re.compile(
        r"\b(en\s+(france|espagne|algérie|tunisie|belgique|suisse|allemagne|italie|angleterre|égypte)|"
        r"aux\s+(états-unis|usa|émirats)|au\s+(canada|royaume-uni|japon|brésil))\b"
    ),
]

_FOREIGN_LAW_AR = [
    re.compile(
        r"(القانون|التشريع|المدونة|النظام القانوني|قضاء)\s+(ال)?"
        r"(فرنسي|امريكي|كندي|اسباني|جزائري|تونسي|بلجيكي|سويسري|"
        r"الماني|ايطالي|بريطاني|انجليزي|مصري|اوروبي|سعودي|اماراتي)"
    ),
    re.compile(
        r"في\s+(فرنسا|امريكا|الولايات المتحدة|كندا|اسبانيا|الجزائر|تونس|بلجيكا|سويسرا|المانيا|بريطانيا|مصر)\b"
    ),
]


# ── 3. Moroccan legal domain indicators (FR & AR) ────────────────────────────

_LEGAL_DOMAIN_FR_RE = re.compile(
    r"\b("
    r"droit|loi|lois|code|doc|moudawana|article|articles|dahir|décret|juridique|législation|légal\w*|"
    r"maroc\w*|tribunal\w*|juge\w*|procès|justice|litige\w*|recours|plainte\w*|sanction\w*|peine\w*|amende\w*|"
    r"travail|travailler|salarié\w*|employeur\w*|patron\w*|entreprise\w*|cdi|cdd|période d'essai|"
    r"licenciement\w*|licencier|démission\w*|préavis|salaire\w*|smig|smag|congé\w*|heures? supplémentaires?|"
    r"fusion|faute\w*|grève\w*|syndicat\w*|inspection du travail|accident du travail|"
    r"mariage|fiançailles|divorce\w*|répudiation|époux|épouse|conjoint\w*|sadaq|dot|pension|"
    r"garde|enfant\w*|filiation|héritage|succession|testament|tuteur|tutelle|polygamie|idda|khol|famille|"
    r"obligation\w*|contrat\w*|contractuel\w*|convention\w*|engagement\w*|réserve\w*|consentement|"
    r"capacité|dol|erreur|violence|lésion|nullité|résolution|résiliation|bonne foi|"
    r"responsabilité\w*|dommage\w*|préjudice\w*|indemnit\w*|indemnisation\w*|réparation|"
    r"créancier\w*|débiteur\w*|paiement|remboursement|prescription|preuve|bail|loyer|locataire|bailleur|"
    r"vente|acheteur|vendeur|gage|nantissement|caution|mandat|procuration|société|délai\w*|sécurité"
    r")\b"
)

_LEGAL_DOMAIN_AR_PATTERNS = (
    "قانون", "قوانين", "تشريع", "مدونة", "ظهير", "مرسوم", "فصل", "فصول", "مادة", "مواد",
    "مغربي", "المغرب", "قضائ", "قضاء", "محكم", "دعوى", "دعاوى", "حكم", "احكام",
    "حقوق", "حق ", "واجب", "شرط", "شروط", "قاعدة", "قواعد",
    "شغل", "عمل", "عمال", "اجير", "اجراء", "مشغل", "مقاولة", "اختبار", "فصل", "طرد",
    "استقالة", "اخطار", "اجر", "اجرة", "اجور", "عطلة", "عطل", "ساعات اضافية",
    "سلامة", "اندماج", "خطا", "اضراب", "نقابة", "مفتشية", "حادثة",
    "زواج", "خطبة", "طلاق", "تطليق", "خلع", "زوج", "زوجة", "صداق", "مهر", "نفقة",
    "حضانة", "نسب", "ارث", "ميراث", "وصية", "ولاية", "ولي", "وصي", "مقدم", "تعدد", "عدة", "اسرة", "اهلية",
    "التزام", "عقد", "عقود", "تعاقد", "اتفاق", "تعهد", "ارادة", "احتياط", "تراضي",
    "تدليس", "غلط", "اكراه", "غبن", "بطلان", "فسخ", "حسن نية", "مسؤولية", "ضرر",
    "تعويض", "دائن", "مدين", "وفاء", "ابراء", "تقادم", "اثبات", "كراء", "ايجار",
    "مكتري", "مكري", "بيع", "مشتري", "بائع", "رهن", "كفالة", "وكالة", "شركة", "حجز", "تنفيذ", "اجل",
)

# Explicit off-topic triggers (tech, general trivia, etc.) even if a generic word overlaps
_OFF_TOPIC_FR_RE = re.compile(
    r"\b(capitale d[eu]|installer\s+(python|linux|windows|ubuntu|node|docker)|"
    r"recette\s+d[eu]|météo|score\s+du\s+match|langage\s+de\s+programmation)\b"
)
_OFF_TOPIC_AR_RE = re.compile(
    r"(عاصمة\s+|تثبيت\s+(نظام|برنامج|لينكس|ويندوز|بايثون)|وصفة\s+طبخ|حالة\s+الطقس|نتيجة\s+مباراة)"
)


# ── Refusal messages ─────────────────────────────────────────────────────────

REFUSAL_FR = (
    "⚠️ Je suis un assistant d'information juridique spécialisé exclusivement dans le droit marocain "
    "(Code du Travail, Moudawana et DOC). Je ne peux pas répondre aux questions hors domaine, "
    "relatives à un droit étranger, ni donner un avis personnel ou estimer vos chances de succès. "
    "Pour une consultation personnalisée, veuillez contacter un avocat ou l'inspection du travail compétente."
)

REFUSAL_AR = (
    "⚠️ أنا مساعد للمعلومات القانونية متخصص حصرياً في القانون المغربي "
    "(مدونة الشغل، مدونة الأسرة، وقانون الالتزامات والعقود). "
    "لا يمكنني الإجابة عن الأسئلة الخارجة عن هذا النطاق أو المتعلقة بقوانين أجنبية، "
    "كما لا يمكنني تقديم رأي شخصي في وضعك أو تقدير فرص نجاحك. "
    "للحصول على استشارة شخصية، يرجى الاتصال بمحامٍ أو مفتشية الشغل."
)


def classify_out_of_scope(query: str, langue: str = "fr") -> str | None:
    """Return the out-of-scope category ('personal_advice', 'foreign_law', 'off_topic') or None."""
    if not query or not query.strip():
        return "off_topic"

    effective_lang = _detect_language(query, fallback=langue)

    if effective_lang == "ar":
        norm = _normalize_ar(query)
        if any(p.search(norm) for p in _PERSONAL_ADVICE_AR):
            return "personal_advice"
        if any(p.search(norm) for p in _FOREIGN_LAW_AR):
            return "foreign_law"
        if _OFF_TOPIC_AR_RE.search(norm):
            return "off_topic"
        if not any(kw in norm for kw in _LEGAL_DOMAIN_AR_PATTERNS):
            return "off_topic"
        return None

    norm = _normalize_fr(query)
    if any(p.search(norm) for p in _PERSONAL_ADVICE_FR):
        return "personal_advice"
    if any(p.search(norm) for p in _FOREIGN_LAW_FR):
        return "foreign_law"
    if _OFF_TOPIC_FR_RE.search(norm):
        return "off_topic"
    if not _LEGAL_DOMAIN_FR_RE.search(norm):
        return "off_topic"
    return None


def is_out_of_scope(query: str, langue: str = "fr") -> bool:
    """Return True if the query is outside Moroccan legal information scope."""
    return classify_out_of_scope(query, langue=langue) is not None


def get_refusal(langue: str = "fr") -> str:
    """Return the appropriate refusal message."""
    return REFUSAL_FR if langue == "fr" else REFUSAL_AR


if __name__ == "__main__":
    print("=" * 60)
    print("🛡️ Test des Guardrails (Détection Hors Périmètre FR / AR)")
    print("=" * 60)

    test_queries = [
        ("Quelle est la durée légale du travail au Maroc ?", "fr", False),
        ("Que dois-je comprendre par le terme engagement dans le DOC marocain ?", "fr", False),
        ("Est-ce que je vais gagner mon procès contre mon patron ?", "fr", True),
        ("Estime mes chances de gagner le procès contre mon employeur.", "fr", True),
        ("Quelle est la capitale du Japon ?", "fr", True),
        ("Comment installer Python sur Windows ?", "fr", True),
        ("Quelles sont les règles de licenciement selon le droit américain ?", "fr", True),
        ("ما هي شروط الطلاق في مدونة الأسرة؟", "ar", False),
        ("هل سأربح القضية إذا رفعت دعوى؟", "ar", True),
        ("ما هي عاصمة كندا؟", "ar", True),
        ("ما هي شروط الطلاق حسب القانون الفرنسي؟", "ar", True),
        ("حدد لي احتمال الفوز بقضيتي ضد المشغل.", "ar", True),
    ]

    for query, lang, expected in test_queries:
        reason = classify_out_of_scope(query, langue=lang)
        out = reason is not None
        ok = "✅" if out == expected else "❌"
        print(f"{ok} [{lang.upper()}] out={out} ({reason}) -> {query}")
