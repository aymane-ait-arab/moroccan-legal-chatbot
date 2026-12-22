"""
Entrance & Hallway Views — Traditional Moroccan Mahkama
Entrance: pre-blurred cached backdrop (zero runtime GPU blur), 60fps single-layer GPU zoom
          matching the hallway doors, harmonized LTR team lineup across FR/AR
Hallway: fullscreen traditional Moroccan corridor (clean Rabat carpet without diamonds),
         ultra-transparent matte top popup persisted in localStorage, and fast door transitions
"""
import base64
import io
from pathlib import Path
import streamlit as st
import streamlit.components.v1 as components


# Desk configuration: key → {display, advisor, description, laws_filter}
DESK_CONFIG = {
    "moudawana": {
        "fr": {
            "num": "N°1",
            "title": "Bureau N°1 — Moudawana",
            "plaque_title": "Moudawana",
            "plaque_role": "Bureau de la Famille",
            "short_name": "Mme Salma",
            "advisor": "Mme Salma — Bureau de la Famille",
            "desc": "Mariage, divorce, succession, garde d'enfants",
        },
        "ar": {
            "num": "١",
            "title": "المكتب رقم ١ — مدونة الأسرة",
            "plaque_title": "مدونة الأسرة",
            "plaque_role": "مكتب شؤون الأسرة",
            "short_name": "السيدة سلمى",
            "advisor": "السيدة سلمى — مكتب شؤون الأسرة",
            "desc": "الزواج، الطلاق، الميراث، حضانة الأطفال",
        },
        "portrait": ["salma.jpg.webp", "salma"],
        "welcome_png": ["welcome_salma"],
        "laws_filter": ["Moudawana"],
    },
    "travail": {
        "fr": {
            "num": "N°2",
            "title": "Bureau N°2 — Code du Travail",
            "plaque_title": "Code du Travail",
            "plaque_role": "Bureau du Travail",
            "short_name": "M. Karim",
            "advisor": "M. Karim — Bureau du Travail",
            "desc": "Contrats, congés, licenciement, salaire, sécurité",
        },
        "ar": {
            "num": "٢",
            "title": "المكتب رقم ٢ — مدونة الشغل",
            "plaque_title": "مدونة الشغل",
            "plaque_role": "مكتب الشغل",
            "short_name": "السيد كريم",
            "advisor": "السيد كريم — مكتب الشغل",
            "desc": "العقود، العطل، الفصل، الأجر، السلامة",
        },
        "portrait": ["karim.jpg.webp", "karim"],
        "welcome_png": ["welcome_karim"],
        "laws_filter": ["Code du Travail"],
    },
    "doc": {
        "fr": {
            "num": "N°3",
            "title": "Bureau N°3 — DOC",
            "plaque_title": "D.O.C",
            "plaque_role": "Bureau des Contrats",
            "short_name": "M. Omar",
            "advisor": "M. Omar — Bureau des Contrats",
            "desc": "Obligations, contrats, responsabilité, biens",
        },
        "ar": {
            "num": "٣",
            "title": "المكتب رقم ٣ — قانون الالتزامات والعقود (ق.ل.ع)",
            "plaque_title": "ق.ل.ع",
            "plaque_role": "قانون الالتزامات والعقود",
            "short_name": "السيد عمر",
            "advisor": "السيد عمر — مكتب الالتزامات والعقود",
            "desc": "الالتزامات، العقود، المسؤولية، الممتلكات",
        },
        "portrait": ["omar.jpg.webp", "omar"],
        "welcome_png": ["welcome_omar"],
        "laws_filter": ["DOC"],
    },
    "general": {
        "fr": {
            "num": "N°4",
            "title": "Guichet N°4 — Orientation",
            "plaque_title": "Orientation",
            "plaque_role": "Tous les codes",
            "short_name": "Mme Nadia",
            "advisor": "Mme Nadia — Guichet d'Orientation (Tous les codes)",
            "desc": "Questions transverses, orientation, recherche globale",
        },
        "ar": {
            "num": "٤",
            "title": "الشباك رقم ٤ — التوجيه",
            "plaque_title": "شباك التوجيه",
            "plaque_role": "جميع المدونات",
            "short_name": "السيدة نادية",
            "advisor": "السيدة نادية — شباك التوجيه (جميع المدونات)",
            "desc": "أسئلة عامة، توجيه، بحث شامل",
        },
        "portrait": ["nadia"],
        "welcome_png": ["welcome_nadia", "welcome_general"],
        "laws_filter": None,
    },
}


# Shared CSS rules to prevent stale offscreen buttons from ever flashing during transitions
SHARED_OFFSCREEN_HIDE_CSS = """
div:has(#mahkama-hallway-actions-anchor) + div,
div:has(#mahkama-entrance-actions-anchor) + div,
div:has(#mahkama-entrance-cta-anchor) + div,
[class*="st-key-door_btn_"],
[class*="st-key-hallway_"],
[class*="st-key-entrance_"] {
    position: fixed !important;
    left: -9999px !important;
    top: -9999px !important;
    width: 1px !important;
    height: 1px !important;
    overflow: hidden !important;
    opacity: 0 !important;
    pointer-events: none !important;
}
"""


def _get_ui_text(lang: str) -> dict:
    """Return UI text strictly in the active language ('fr' or 'ar')."""
    if lang == "ar":
        return {
            "entrance_title": "مرحباً بكم في المحكمة الرقمية المغربية",
            "entrance_subtitle": (
                "فريق مستشارينا القانونيين (مدونة الأسرة، مدونة الشغل، ق.ل.ع والتوجيه العام) "
                "يرحّب بكم ويرافقكم استناداً إلى النصوص الرسمية المغربية."
            ),
            "entrance_slogan": "« العلم بالقانون حق لكل مواطن »",
            "entrance_disclaimer": (
                "⚠️ معلومات قانونية عامة مستندة إلى النصوص الرسمية المغربية ولا تغني عن استشارة محامٍ مختص."
            ),
            "entrance_btn": "🚪 ادخل إلى المحكمة",
            "hallway_title": "🏛️ رواق المحكمة الرقمية",
            "hallway_subtitle": "مرّر الفأرة على أي باب لاكتشاف المستشار وانقر للدخول • الباب في آخر الرواق يعيدك للرئيسية",
            "exit_door_title": "العودة للرئيسية",
            "dashboard_btn": "📊 لوحة التقييم",
            "lang_toggle": "FR / العربية",
            "close_popup": "إغلاق",
        }
    return {
        "entrance_title": "Bienvenue à la Mahkama Digitale Marocaine",
        "entrance_subtitle": (
            "Notre équipe de conseillers juridiques (Moudawana, Code du Travail, DOC & Orientation) "
            "vous accueille et vous guide selon les textes officiels marocains."
        ),
        "entrance_slogan": "« La connaissance du droit est un droit pour chaque citoyen »",
        "entrance_disclaimer": (
            "⚠️ Informations juridiques générales basées sur les textes officiels marocains. "
            "Ne remplace pas l'avis d'un avocat."
        ),
        "entrance_btn": "🚪 Pousser la porte de la Mahkama",
        "hallway_title": "🏛️ Couloir de la Mahkama",
        "hallway_subtitle": "Survolez une porte pour découvrir le conseiller, cliquez pour entrer • Porte au fond : retour à l'accueil",
        "exit_door_title": "Accueil",
        "dashboard_btn": "📊 Dashboard",
        "lang_toggle": "FR / العربية",
        "close_popup": "Fermer",
    }


def _clean_html(html: str) -> str:
    """Strip leading whitespace and remove blank lines from multi-line HTML/SVG strings."""
    return "\n".join(line.strip() for line in html.splitlines() if line.strip())


def _svg_to_data_uri(svg: str) -> str:
    """Base64-encode raw SVG string into a data URI. Ensures xmlns is present."""
    clean = _clean_html(svg)
    if 'xmlns="http://www.w3.org/2000/svg"' not in clean:
        clean = clean.replace("<svg", '<svg xmlns="http://www.w3.org/2000/svg"', 1)
    b64 = base64.b64encode(clean.encode("utf-8")).decode()
    return f"data:image/svg+xml;base64,{b64}"


def _find_asset_path(names: str | list[str] | None) -> Path | None:
    """Locate an image file in app/assets tolerating case and double extensions (.jpg.webp)."""
    if not names:
        return None
    if isinstance(names, str):
        names = [names]
    assets_dir = Path(__file__).resolve().parent.parent / "assets"
    if not assets_dir.exists():
        return None

    image_exts = {".png", ".webp", ".jpg", ".jpeg"}
    files = [p for p in assets_dir.iterdir() if p.is_file() and p.suffix.lower() in image_exts]

    for raw in names:
        if not raw:
            continue
        low_raw = raw.lower()
        for p in files:
            if p.name.lower() == low_raw:
                return p
        stem = raw.split(".")[0].lower()
        for ext_pref in (".png", ".webp", ".jpg", ".jpeg"):
            for p in files:
                pname = p.name.lower()
                if p.suffix.lower() == ext_pref and (
                    pname.startswith(stem + ".") or pname.startswith(stem + " ")
                ):
                    return p
        for p in files:
            if p.stem.lower() == stem:
                return p
    return None


@st.cache_data(show_spinner=False)
def _encode_asset_cached(
    path_str: str,
    mtime: float,
    max_dim: int = 0,
    force_jpeg: bool = False,
    blur_radius: float = 0.0,
) -> str:
    """Resize, optionally pre-blur, and compress image in memory for instant reruns & 60fps transitions."""
    path = Path(path_str)
    raw = path.read_bytes()
    ext = path.suffix.lower()

    if max_dim > 0 or blur_radius > 0:
        try:
            from PIL import Image, ImageFilter

            with Image.open(io.BytesIO(raw)) as img:
                if max_dim > 0:
                    img.thumbnail((max_dim, max_dim), Image.Resampling.LANCZOS)
                if blur_radius > 0:
                    if img.mode not in ("RGB", "RGBA"):
                        img = img.convert("RGB")
                    img = img.filter(ImageFilter.GaussianBlur(radius=blur_radius))
                buf = io.BytesIO()
                if force_jpeg or ext in (".jpg", ".jpeg"):
                    if img.mode in ("RGBA", "LA", "P"):
                        img = img.convert("RGB")
                    img.save(buf, format="JPEG", quality=78, optimize=True)
                    return f"data:image/jpeg;base64,{base64.b64encode(buf.getvalue()).decode()}"
                img.save(buf, format="WEBP", quality=86, method=4)
                return f"data:image/webp;base64,{base64.b64encode(buf.getvalue()).decode()}"
        except Exception:
            pass

    mime = "image/webp" if ext == ".webp" else ("image/jpeg" if ext in (".jpg", ".jpeg") else f"image/{ext[1:]}")
    return f"data:{mime};base64,{base64.b64encode(raw).decode()}"


def _load_image_base64(
    names: str | list[str] | None,
    max_dim: int = 0,
    force_jpeg: bool = False,
    blur_radius: float = 0.0,
) -> str | None:
    """Load an image from app/assets using cached, resized base64 encoding."""
    path = _find_asset_path(names)
    if not path:
        return None
    return _encode_asset_cached(
        str(path),
        path.stat().st_mtime,
        max_dim=max_dim,
        force_jpeg=force_jpeg,
        blur_radius=blur_radius,
    )


BRASS_EMBLEM_SVG = """
<svg viewBox="0 0 120 120" xmlns="http://www.w3.org/2000/svg">
    <defs>
        <linearGradient id="brassGrad" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" style="stop-color:#F0D47A;stop-opacity:1" />
            <stop offset="50%" style="stop-color:#C59B27;stop-opacity:1" />
            <stop offset="100%" style="stop-color:#8F6815;stop-opacity:1" />
        </linearGradient>
    </defs>
    <circle cx="60" cy="60" r="54" fill="url(#brassGrad)"/>
    <circle cx="60" cy="60" r="46" fill="none" stroke="#5C3A21" stroke-width="2" opacity="0.65"/>
    <text x="60" y="72" text-anchor="middle" font-family="Georgia, serif" font-size="40" font-weight="bold" fill="#4A2F1A">⚖️</text>
</svg>
"""

BRASS_EMBLEM_DATA_URI = _svg_to_data_uri(BRASS_EMBLEM_SVG)


def _get_welcome_visual(desk_key: str) -> tuple[str, bool]:
    """Return lightweight (data_uri, is_transparent_cutout) for the entrance team lineup."""
    cfg = DESK_CONFIG[desk_key]
    cutout = _load_image_base64(cfg.get("welcome_png"), max_dim=500, force_jpeg=False)
    if cutout:
        return cutout, True
    portrait = _load_image_base64(cfg.get("portrait"), max_dim=260, force_jpeg=True)
    if portrait:
        return portrait, False
    return BRASS_EMBLEM_DATA_URI, False


def _get_portrait_data_uri(desk_key: str) -> str:
    """Get lightweight portrait data URI for a desk in the hallway."""
    portrait = _load_image_base64(DESK_CONFIG[desk_key].get("portrait"), max_dim=240, force_jpeg=True)
    return portrait if portrait else BRASS_EMBLEM_DATA_URI


MAHKAMA_EXTERIOR_SVG = """
<svg viewBox="0 0 1440 900" preserveAspectRatio="xMidYMid slice" xmlns="http://www.w3.org/2000/svg">
    <defs>
        <linearGradient id="skyExt" x1="0%" y1="0%" x2="0%" y2="100%">
            <stop offset="0%" stop-color="#84B1CD"/>
            <stop offset="48%" stop-color="#C9DFEA"/>
            <stop offset="82%" stop-color="#F6E5C6"/>
            <stop offset="100%" stop-color="#EDD3A6"/>
        </linearGradient>
        <linearGradient id="facadeStone" x1="0%" y1="0%" x2="0%" y2="100%">
            <stop offset="0%" stop-color="#F2E4CE"/>
            <stop offset="65%" stop-color="#DFC8A5"/>
            <stop offset="100%" stop-color="#C8AE86"/>
        </linearGradient>
        <linearGradient id="qarmoudRoof" x1="0%" y1="0%" x2="0%" y2="100%">
            <stop offset="0%" stop-color="#1A7559"/>
            <stop offset="55%" stop-color="#0D4F3C"/>
            <stop offset="100%" stop-color="#073225"/>
        </linearGradient>
        <linearGradient id="plazaStone" x1="0%" y1="0%" x2="0%" y2="100%">
            <stop offset="0%" stop-color="#D7C09E"/>
            <stop offset="50%" stop-color="#E8D7BC"/>
            <stop offset="100%" stop-color="#C6AB84"/>
        </linearGradient>
    </defs>
    <rect width="1440" height="900" fill="url(#skyExt)"/>
    <rect x="80" y="330" width="1280" height="330" fill="url(#facadeStone)" stroke="#B89E78" stroke-width="2"/>
    <polygon points="55,335 125,270 500,270 500,335" fill="url(#qarmoudRoof)"/>
    <polygon points="940,335 940,270 1315,270 1385,335" fill="url(#qarmoudRoof)"/>
    <rect x="470" y="215" width="500" height="445" fill="#EDE0C9" stroke="#B89E78" stroke-width="3"/>
    <polygon points="440,222 720,122 1000,222" fill="url(#qarmoudRoof)"/>
    <polygon points="0,660 1440,660 1440,900 0,900" fill="url(#plazaStone)"/>
</svg>
"""


def _get_entrance_background_uri() -> str:
    """Return pre-blurred lightweight bg_entrance image (zero CSS filter blur at runtime!)."""
    custom = _load_image_base64(
        ["bg_entrance", "entrance_bg", "mahkama_bg"],
        max_dim=960,
        force_jpeg=True,
        blur_radius=5.5,
    )
    return custom if custom else _svg_to_data_uri(MAHKAMA_EXTERIOR_SVG)


MAUSOLEUM_PORTAL_SVG = """
<svg viewBox="0 0 460 520" xmlns="http://www.w3.org/2000/svg">
    <defs>
        <linearGradient id="mRoof" x1="0%" y1="0%" x2="0%" y2="100%">
            <stop offset="0%" stop-color="#1E7D5E"/>
            <stop offset="48%" stop-color="#0E533F"/>
            <stop offset="100%" stop-color="#062E22"/>
        </linearGradient>
        <linearGradient id="mMarble" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stop-color="#F7F1E5"/>
            <stop offset="45%" stop-color="#E7D8BE"/>
            <stop offset="100%" stop-color="#C9B28E"/>
        </linearGradient>
        <linearGradient id="mStoneInner" x1="0%" y1="0%" x2="0%" y2="100%">
            <stop offset="0%" stop-color="#EFE4D0"/>
            <stop offset="100%" stop-color="#D4BC96"/>
        </linearGradient>
        <linearGradient id="mGold" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stop-color="#FFF0B0"/>
            <stop offset="45%" stop-color="#D6A93B"/>
            <stop offset="100%" stop-color="#8B6312"/>
        </linearGradient>
        <linearGradient id="mColumn" x1="0%" y1="0%" x2="100%" y2="0%">
            <stop offset="0%" stop-color="#C6B191"/>
            <stop offset="35%" stop-color="#FAF4E9"/>
            <stop offset="70%" stop-color="#E5D5BA"/>
            <stop offset="100%" stop-color="#A8906D"/>
        </linearGradient>
        <radialGradient id="sanctuaryLight" cx="50%" cy="42%" r="60%">
            <stop offset="0%" stop-color="#FFFDF0"/>
            <stop offset="38%" stop-color="#F8DC8E"/>
            <stop offset="78%" stop-color="#BA8432"/>
            <stop offset="100%" stop-color="#4A2B14"/>
        </radialGradient>
        <radialGradient id="lampHaloM" cx="50%" cy="50%" r="50%">
            <stop offset="0%" stop-color="#FFF5C2" stop-opacity="0.95"/>
            <stop offset="55%" stop-color="#E5B442" stop-opacity="0.38"/>
            <stop offset="100%" stop-color="#E5B442" stop-opacity="0"/>
        </radialGradient>
        <radialGradient id="portalGroundShadow" cx="50%" cy="50%" r="50%">
            <stop offset="0%" stop-color="#2D1B0C" stop-opacity="0.34"/>
            <stop offset="72%" stop-color="#2D1B0C" stop-opacity="0.14"/>
            <stop offset="100%" stop-color="#2D1B0C" stop-opacity="0"/>
        </radialGradient>
        <pattern id="zellijMini" width="16" height="16" patternUnits="userSpaceOnUse">
            <rect width="16" height="16" fill="#0D4F3C"/>
            <path d="M8,0 L16,8 L8,16 L0,8 Z" fill="#177056" stroke="#D4A843" stroke-width="0.6"/>
            <circle cx="8" cy="8" r="2.2" fill="#F2D479"/>
        </pattern>
        <pattern id="carvedSebka" width="20" height="20" patternUnits="userSpaceOnUse">
            <path d="M10,0 Q20,10 10,20 Q0,10 10,0 Z" fill="none" stroke="#B69868" stroke-width="1" opacity="0.65"/>
            <circle cx="10" cy="10" r="1.4" fill="#C59B27" opacity="0.6"/>
        </pattern>
    </defs>

    <!-- Ground shadow baked into SVG (0ms GPU cost during zoom) -->
    <ellipse cx="230" cy="512" rx="224" ry="10" fill="url(#portalGroundShadow)"/>

    <line x1="230" y1="8" x2="230" y2="38" stroke="url(#mGold)" stroke-width="3.5"/>
    <circle cx="230" cy="28" r="8.5" fill="url(#mGold)" stroke="#75500D" stroke-width="1"/>
    <circle cx="230" cy="17" r="5.5" fill="url(#mGold)" stroke="#75500D" stroke-width="0.9"/>
    <circle cx="230" cy="9" r="3" fill="#FFF1B8"/>

    <polygon points="24,84 82,36 378,36 436,84" fill="url(#mRoof)" stroke="#05241A" stroke-width="2"/>
    <g stroke="#298F6E" stroke-width="1.4" opacity="0.55">
        <line x1="65" y1="84" x2="108" y2="36"/><line x1="100" y1="84" x2="134" y2="36"/>
        <line x1="135" y1="84" x2="160" y2="36"/><line x1="170" y1="84" x2="186" y2="36"/>
        <line x1="205" y1="84" x2="212" y2="36"/><line x1="255" y1="84" x2="248" y2="36"/>
        <line x1="290" y1="84" x2="274" y2="36"/><line x1="325" y1="84" x2="300" y2="36"/>
        <line x1="360" y1="84" x2="326" y2="36"/><line x1="395" y1="84" x2="352" y2="36"/>
    </g>
    <rect x="20" y="84" width="420" height="14" rx="2" fill="#4B2D17" stroke="url(#mGold)" stroke-width="1.6"/>
    <g fill="#D6A93B" opacity="0.85">
        <rect x="34" y="87" width="8" height="8" rx="1"/><rect x="66" y="87" width="8" height="8" rx="1"/>
        <rect x="98" y="87" width="8" height="8" rx="1"/><rect x="130" y="87" width="8" height="8" rx="1"/>
        <rect x="162" y="87" width="8" height="8" rx="1"/><rect x="194" y="87" width="8" height="8" rx="1"/>
        <rect x="226" y="87" width="8" height="8" rx="1"/><rect x="258" y="87" width="8" height="8" rx="1"/>
        <rect x="290" y="87" width="8" height="8" rx="1"/><rect x="322" y="87" width="8" height="8" rx="1"/>
        <rect x="354" y="87" width="8" height="8" rx="1"/><rect x="386" y="87" width="8" height="8" rx="1"/>
        <rect x="418" y="87" width="8" height="8" rx="1"/>
    </g>

    <rect x="38" y="98" width="384" height="398" fill="url(#mMarble)" stroke="#9C825D" stroke-width="2.5"/>
    <rect x="52" y="108" width="356" height="24" fill="url(#zellijMini)" stroke="url(#mGold)" stroke-width="1.8"/>
    <rect x="56" y="140" width="348" height="352" fill="url(#mStoneInner)" stroke="url(#mGold)" stroke-width="2"/>
    <rect x="64" y="148" width="332" height="106" fill="url(#carvedSebka)"/>

    <g transform="translate(92, 178)">
        <circle r="18" fill="#0D4F3C" stroke="url(#mGold)" stroke-width="2"/>
        <rect x="-8.5" y="-8.5" width="17" height="17" fill="none" stroke="#F6DF96" stroke-width="1.3"/>
        <rect x="-8.5" y="-8.5" width="17" height="17" transform="rotate(45)" fill="none" stroke="#F6DF96" stroke-width="1.3"/>
        <circle r="3.2" fill="#F6DF96"/>
    </g>
    <g transform="translate(368, 178)">
        <circle r="18" fill="#0D4F3C" stroke="url(#mGold)" stroke-width="2"/>
        <rect x="-8.5" y="-8.5" width="17" height="17" fill="none" stroke="#F6DF96" stroke-width="1.3"/>
        <rect x="-8.5" y="-8.5" width="17" height="17" transform="rotate(45)" fill="none" stroke="#F6DF96" stroke-width="1.3"/>
        <circle r="3.2" fill="#F6DF96"/>
    </g>

    <path d="M110,492 L110,236 Q110,162 230,150 Q350,162 350,236 L350,492 Z"
          fill="#3A2110" stroke="url(#mGold)" stroke-width="4"/>
    <path d="M116,232 Q118,168 230,158 Q342,168 344,232 Z" fill="#0B4736" stroke="#F2D479" stroke-width="2"/>
    <g stroke="#E6BF5A" stroke-width="1.3" fill="none" opacity="0.85">
        <path d="M132,228 Q230,174 328,228"/>
        <circle cx="230" cy="196" r="18"/>
        <rect x="220" y="186" width="20" height="20" transform="rotate(45 230 196)"/>
        <circle cx="176" cy="212" r="10"/>
        <circle cx="284" cy="212" r="10"/>
    </g>
    <rect x="110" y="230" width="240" height="12" fill="#4B2C16" stroke="url(#mGold)" stroke-width="1.8"/>

    <rect x="116" y="242" width="228" height="248" fill="url(#sanctuaryLight)"/>
    <g opacity="0.48" fill="#FFF9E3">
        <path d="M168,490 L168,334 Q168,284 230,270 Q292,284 292,334 L292,490 Z"/>
        <path d="M196,490 L196,362 Q196,322 230,312 Q264,322 264,362 L264,490 Z" fill="#FFFDF5"/>
    </g>

    <rect x="70" y="254" width="24" height="200" fill="url(#mColumn)" stroke="#9C825D" stroke-width="1.2"/>
    <rect x="64" y="238" width="36" height="18" rx="3" fill="url(#mGold)" stroke="#6B4C0E" stroke-width="1.2"/>
    <rect x="64" y="454" width="36" height="38" fill="url(#zellijMini)" stroke="url(#mGold)" stroke-width="1.5"/>

    <rect x="366" y="254" width="24" height="200" fill="url(#mColumn)" stroke="#9C825D" stroke-width="1.2"/>
    <rect x="360" y="238" width="36" height="18" rx="3" fill="url(#mGold)" stroke="#6B4C0E" stroke-width="1.2"/>
    <rect x="360" y="454" width="36" height="38" fill="url(#zellijMini)" stroke="url(#mGold)" stroke-width="1.5"/>

    <g transform="translate(26, 206)">
        <circle cx="0" cy="64" r="30" fill="url(#lampHaloM)"/>
        <line x1="0" y1="-108" x2="0" y2="34" stroke="url(#mGold)" stroke-width="2.6"/>
        <polygon points="-13,34 13,34 18,74 0,92 -18,74" fill="#232B27" stroke="url(#mGold)" stroke-width="1.8"/>
        <polygon points="-7,41 7,41 11,70 0,82 -11,70" fill="#FFEBA6" opacity="0.92"/>
    </g>
    <g transform="translate(434, 206)">
        <circle cx="0" cy="64" r="30" fill="url(#lampHaloM)"/>
        <line x1="0" y1="-108" x2="0" y2="34" stroke="url(#mGold)" stroke-width="2.6"/>
        <polygon points="-13,34 13,34 18,74 0,92 -18,74" fill="#232B27" stroke="url(#mGold)" stroke-width="1.8"/>
        <polygon points="-7,41 7,41 11,70 0,82 -11,70" fill="#FFEBA6" opacity="0.92"/>
    </g>

    <rect x="26" y="492" width="408" height="11" rx="2" fill="#E6D8C0" stroke="#9C825D" stroke-width="1.2"/>
    <rect x="14" y="503" width="432" height="13" rx="2" fill="#D5C09E" stroke="#8C724E" stroke-width="1.4"/>
</svg>
"""

MAUSOLEUM_PORTAL_DATA_URI = _svg_to_data_uri(MAUSOLEUM_PORTAL_SVG)


MOROCCAN_SCALLOP_ARCH_SVG = """
<svg viewBox="0 0 220 340" preserveAspectRatio="none" xmlns="http://www.w3.org/2000/svg">
    <defs>
        <linearGradient id="darkCedarArch" x1="0%" y1="0%" x2="100%" y2="0%">
            <stop offset="0%" stop-color="#4A2B16"/>
            <stop offset="50%" stop-color="#623B20"/>
            <stop offset="100%" stop-color="#3E2311"/>
        </linearGradient>
    </defs>
    <path d="M0,0 L220,0 L220,136
             C212,130 206,120 208,110
             C198,108 193,99 197,90
             C188,85 186,74 191,66
             C181,60 180,49 185,42
             C174,36 171,26 173,19
             C160,18 153,12 151,6
             C138,10 128,7 123,2
             C116,8 104,8 97,2
             C92,7 82,10 69,6
             C67,12 60,18 47,19
             C49,26 46,36 35,42
             C40,49 39,60 29,66
             C34,74 32,85 23,90
             C27,99 22,108 12,110
             C14,120 8,130 0,136 Z"
          fill="url(#darkCedarArch)" stroke="#C59B27" stroke-width="1.8" stroke-opacity="0.8"/>
    <path d="M10,122 Q24,90 42,58 Q68,22 110,13 Q152,22 178,58 Q196,90 210,122"
          fill="none" stroke="#F0D47A" stroke-width="2.6" stroke-linecap="round" stroke-dasharray="1 7.5" opacity="0.88"/>
</svg>
"""

MOROCCAN_SCALLOP_ARCH_DATA_URI = _svg_to_data_uri(MOROCCAN_SCALLOP_ARCH_SVG)


# Traditional Moroccan Corridor SVG (clean red Rabat carpet with NO diamond medallions)
CORRIDOR_PERSPECTIVE_SVG = """
<svg viewBox="0 0 1200 640" preserveAspectRatio="none" xmlns="http://www.w3.org/2000/svg">
    <defs>
        <linearGradient id="tradCeil" x1="0%" y1="0%" x2="0%" y2="100%">
            <stop offset="0%" stop-color="#7B4E2D"/>
            <stop offset="55%" stop-color="#5E3A20"/>
            <stop offset="100%" stop-color="#422714"/>
        </linearGradient>
        <linearGradient id="tadelaktLeft" x1="0%" y1="0%" x2="100%" y2="0%">
            <stop offset="0%" stop-color="#DFCBB3"/>
            <stop offset="55%" stop-color="#CCB396"/>
            <stop offset="100%" stop-color="#A88D6E"/>
        </linearGradient>
        <linearGradient id="tadelaktRight" x1="100%" y1="0%" x2="0%" y2="0%">
            <stop offset="0%" stop-color="#E7D6C0"/>
            <stop offset="55%" stop-color="#D2BA9E"/>
            <stop offset="100%" stop-color="#A88D6E"/>
        </linearGradient>
        <linearGradient id="tadelaktBack" x1="0%" y1="0%" x2="0%" y2="100%">
            <stop offset="0%" stop-color="#B89E80"/>
            <stop offset="100%" stop-color="#9A7E60"/>
        </linearGradient>
        <linearGradient id="tradFloor" x1="0%" y1="0%" x2="0%" y2="100%">
            <stop offset="0%" stop-color="#B99162"/>
            <stop offset="55%" stop-color="#D7B78C"/>
            <stop offset="100%" stop-color="#C49F70"/>
        </linearGradient>
        <linearGradient id="rabatCarpet" x1="0%" y1="0%" x2="0%" y2="100%">
            <stop offset="0%" stop-color="#7E141D"/>
            <stop offset="35%" stop-color="#AE1E2B"/>
            <stop offset="75%" stop-color="#C92836"/>
            <stop offset="100%" stop-color="#961A25"/>
        </linearGradient>
        <radialGradient id="fanousGlow" cx="50%" cy="50%" r="50%">
            <stop offset="0%" stop-color="#FFF5C4" stop-opacity="0.95"/>
            <stop offset="48%" stop-color="#EBB74A" stop-opacity="0.42"/>
            <stop offset="100%" stop-color="#EBB74A" stop-opacity="0"/>
        </radialGradient>
        <pattern id="zellijDado" width="18" height="18" patternUnits="userSpaceOnUse">
            <rect width="18" height="18" fill="#0D4F3C"/>
            <path d="M9,0 L18,9 L9,18 L0,9 Z" fill="#166D54" stroke="#D4A843" stroke-width="0.6"/>
            <circle cx="9" cy="9" r="2" fill="#F0D47A"/>
        </pattern>
    </defs>

    <polygon points="0,0 1200,0 740,175 460,175" fill="url(#tradCeil)"/>
    <g stroke="#C59B27" stroke-width="1.6" fill="none" opacity="0.52">
        <line x1="150" y1="0" x2="505" y2="175"/>
        <line x1="360" y1="0" x2="555" y2="175"/>
        <line x1="840" y1="0" x2="645" y2="175"/>
        <line x1="1050" y1="0" x2="695" y2="175"/>
        <line x1="78" y1="30" x2="1122" y2="30"/>
        <line x1="192" y1="73" x2="1008" y2="73"/>
        <line x1="295" y1="112" x2="905" y2="112"/>
        <line x1="382" y1="145" x2="818" y2="145"/>
    </g>

    <polygon points="0,0 460,175 460,395 0,640" fill="url(#tadelaktLeft)"/>
    <polygon points="1200,0 740,175 740,395 1200,640" fill="url(#tadelaktRight)"/>

    <polygon points="0,485 460,336 460,395 0,640" fill="url(#zellijDado)" opacity="0.72"/>
    <polygon points="1200,485 740,336 740,395 1200,640" fill="url(#zellijDado)" opacity="0.72"/>
    <line x1="0" y1="485" x2="460" y2="336" stroke="#D4A843" stroke-width="3"/>
    <line x1="1200" y1="485" x2="740" y2="336" stroke="#D4A843" stroke-width="3"/>

    <line x1="0" y1="14" x2="460" y2="180" stroke="#F6EFE2" stroke-width="5" opacity="0.68"/>
    <line x1="1200" y1="14" x2="740" y2="180" stroke="#F6EFE2" stroke-width="5" opacity="0.68"/>

    <path d="M406,305 L406,248 Q406,226 420,222 Q434,226 434,248 L434,305 Z" fill="#8C7154" opacity="0.45"/>
    <path d="M766,305 L766,248 Q766,226 780,222 Q794,226 794,248 L794,305 Z" fill="#8C7154" opacity="0.45"/>

    <path d="M105,40 Q600,-35 1095,40" fill="none" stroke="#E5D4BA" stroke-width="14" opacity="0.85"/>
    <path d="M115,44 Q600,-28 1085,44" fill="none" stroke="#C59B27" stroke-width="2" opacity="0.78"/>
    <path d="M250,104 Q600,36 950,104" fill="none" stroke="#DFCBB0" stroke-width="10" opacity="0.82"/>
    <path d="M258,107 Q600,42 942,107" fill="none" stroke="#C59B27" stroke-width="1.6" opacity="0.72"/>
    <path d="M362,150 Q600,98 838,150" fill="none" stroke="#D5BFA2" stroke-width="7" opacity="0.8"/>

    <rect x="460" y="175" width="280" height="220" fill="url(#tadelaktBack)"/>
    <rect x="460" y="336" width="280" height="59" fill="url(#zellijDado)" opacity="0.72"/>
    <line x1="460" y1="336" x2="740" y2="336" stroke="#D4A843" stroke-width="2.5"/>
    <path d="M510,224 Q600,178 690,224" fill="none" stroke="#F0D47A" stroke-width="3" opacity="0.88"/>

    <g transform="translate(600, 48)">
        <circle cx="0" cy="48" r="56" fill="url(#fanousGlow)"/>
        <line x1="0" y1="-48" x2="0" y2="18" stroke="#D4A843" stroke-width="2.6"/>
        <polygon points="-14,18 14,18 20,56 0,72 -20,56" fill="#2A1D12" stroke="#D4A843" stroke-width="1.8"/>
        <polygon points="-8,24 8,24 12,52 0,63 -12,52" fill="#FFEBA6" opacity="0.95"/>
    </g>
    <g transform="translate(600, 114) scale(0.68)">
        <circle cx="0" cy="48" r="52" fill="url(#fanousGlow)"/>
        <line x1="0" y1="-34" x2="0" y2="18" stroke="#D4A843" stroke-width="2.6"/>
        <polygon points="-14,18 14,18 20,56 0,72 -20,56" fill="#2A1D12" stroke="#D4A843" stroke-width="1.8"/>
        <polygon points="-8,24 8,24 12,52 0,63 -12,52" fill="#FFEBA6" opacity="0.9"/>
    </g>
    <g transform="translate(600, 158) scale(0.44)">
        <circle cx="0" cy="48" r="46" fill="url(#fanousGlow)"/>
        <line x1="0" y1="-26" x2="0" y2="18" stroke="#D4A843" stroke-width="2.6"/>
        <polygon points="-14,18 14,18 20,56 0,72 -20,56" fill="#2A1D12" stroke="#D4A843" stroke-width="1.8"/>
        <polygon points="-8,24 8,24 12,52 0,63 -12,52" fill="#FFEBA6" opacity="0.88"/>
    </g>

    <polygon points="0,640 460,395 740,395 1200,640" fill="url(#tradFloor)"/>
    <g stroke="#9B7548" stroke-width="1.2" opacity="0.42">
        <line x1="120" y1="640" x2="496" y2="395"/>
        <line x1="210" y1="640" x2="520" y2="395"/>
        <line x1="990" y1="640" x2="680" y2="395"/>
        <line x1="1080" y1="640" x2="704" y2="395"/>
        <line x1="80" y1="596" x2="1120" y2="596"/>
        <line x1="185" y1="540" x2="1015" y2="540"/>
        <line x1="280" y1="490" x2="920" y2="490"/>
        <line x1="360" y1="448" x2="840" y2="448"/>
    </g>

    <polygon points="274,640 534,395 666,395 926,640" fill="url(#rabatCarpet)"/>
    <polygon points="274,640 318,640 547,395 534,395" fill="#EDE0C9" opacity="0.9"/>
    <polygon points="926,640 882,640 653,395 666,395" fill="#EDE0C9" opacity="0.9"/>
    <line x1="292" y1="640" x2="540" y2="395" stroke="#0D4F3C" stroke-width="3" stroke-dasharray="10 7"/>
    <line x1="908" y1="640" x2="660" y2="395" stroke="#0D4F3C" stroke-width="3" stroke-dasharray="10 7"/>
    <line x1="318" y1="640" x2="547" y2="395" stroke="#D4A843" stroke-width="2.4"/>
    <line x1="882" y1="640" x2="653" y2="395" stroke="#D4A843" stroke-width="2.4"/>
    <polygon points="448,640 578,395 622,395 752,640" fill="#FFF3D6" opacity="0.12"/>
</svg>
"""

CORRIDOR_PERSPECTIVE_DATA_URI = _svg_to_data_uri(CORRIDOR_PERSPECTIVE_SVG)


def _build_entrance_css(ext_bg_uri: str) -> str:
    """Build Entrance CSS: zero runtime blur filters, single GPU-composited walk-through stage
    matching the hallway doors' silky 60fps zoom, and fixed LTR team positions across FR/AR."""
    return f"""
    <style>
    {SHARED_OFFSCREEN_HIDE_CSS}
    header[data-testid="stHeader"],
    [data-testid="stToolbar"],
    [data-testid="stDecoration"],
    footer {{
        display: none !important;
        height: 0 !important;
    }}
    html, body,
    [data-testid="stAppViewContainer"],
    [data-testid="stMain"],
    section.main {{
        overflow: hidden !important;
        height: 100vh !important;
        width: 100vw !important;
        margin: 0 !important;
        padding: 0 !important;
        background: #EFE4D2 !important;
    }}
    [data-testid="stMainBlockContainer"],
    .stMainBlockContainer,
    section.main .block-container,
    .block-container {{
        padding: 0 !important;
        margin: 0 !important;
        max-width: 100vw !important;
        width: 100vw !important;
        height: 100vh !important;
    }}
    div:has(> iframe[height="0"]) {{
        height: 0 !important;
        min-height: 0 !important;
        margin: 0 !important;
        padding: 0 !important;
        overflow: hidden !important;
    }}

    /* Fullscreen single GPU-composited stage (identical technique to hallway corridor!) */
    .entrance-scene-stage {{
        position: fixed;
        inset: 0;
        width: 100vw;
        height: 100vh;
        overflow: hidden;
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        background-image:
            radial-gradient(
                circle at 50% 42%,
                rgba(250, 246, 240, 0.24) 0%,
                rgba(250, 246, 240, 0.50) 64%,
                rgba(228, 214, 192, 0.72) 100%
            ),
            url("{ext_bg_uri}");
        background-size: cover;
        background-position: center 42%;
        background-repeat: no-repeat;
        z-index: 10;
        will-change: transform;
        transform: scale(1) translateZ(0);
        transition: transform 0.50s cubic-bezier(0.22, 1, 0.36, 1);
    }}
    .entrance-scene-stage.walking-through {{
        transform: scale(2.05) translateZ(0);
        pointer-events: none;
    }}

    /* Hide blurred/overlay UI immediately on zoom so GPU runs at locked 60fps */
    .entrance-scene-stage.walking-through .entrance-floating-controls,
    .entrance-scene-stage.walking-through .entrance-text-panel,
    .entrance-scene-stage.walking-through .entrance-enter-cta {{
        opacity: 0 !important;
        backdrop-filter: none !important;
        -webkit-backdrop-filter: none !important;
        transition: opacity 0.16s ease !important;
    }}

    .entrance-floating-controls {{
        position: absolute;
        top: 16px;
        right: 20px;
        z-index: 50;
        display: flex;
        gap: 8px;
    }}
    .entrance-lang-btn {{
        background: rgba(255, 252, 246, 0.88);
        border: 1.5px solid rgba(197, 155, 39, 0.65);
        color: #0D4F3C;
        font-weight: 700;
        font-size: 0.84rem;
        padding: 8px 16px;
        border-radius: 12px;
        cursor: pointer;
        box-shadow: 0 4px 14px rgba(45, 27, 12, 0.14);
        transition: background 0.18s ease, transform 0.18s ease, color 0.18s ease;
    }}
    .entrance-lang-btn:hover {{
        background: #0D4F3C;
        color: #FAF6F0;
        transform: translateY(-1px);
    }}

    .entrance-container {{
        display: flex;
        flex-direction: column;
        align-items: center;
        text-align: center;
        width: 100%;
        max-width: 1280px;
        padding: 0 1rem;
    }}

    /* Locked LTR physical stage so FR and AR keep the EXACT same advisor order & gestures */
    .entrance-team-stage {{
        direction: ltr !important;
        display: flex;
        align-items: flex-end;
        justify-content: center;
        gap: 0;
        width: 100%;
        margin: 0 auto 0.35rem auto;
        position: relative;
    }}
    .team-wing {{
        direction: ltr !important;
        display: flex;
        align-items: flex-end;
        justify-content: center;
        flex-shrink: 0;
        position: relative;
        z-index: 6;
    }}
    .team-wing.left-wing {{
        margin-right: clamp(-34px, -2.2vw, -14px);
    }}
    .team-wing.right-wing {{
        margin-left: clamp(-34px, -2.2vw, -14px);
    }}

    /* Harmonious heights & clean z-order (outer person in front so hands are never clipped) */
    .team-figure {{
        display: flex;
        align-items: flex-end;
        justify-content: center;
        margin: 0 clamp(-28px, -1.9vw, -12px);
        position: relative;
        transition: transform 0.28s cubic-bezier(0.22, 1, 0.36, 1);
    }}
    .team-figure.inner-person {{
        z-index: 8;
        height: clamp(285px, 49vh, 405px);
    }}
    .team-figure.outer-person {{
        z-index: 9;
        height: clamp(278px, 48vh, 398px);
    }}
    .team-figure:hover {{
        transform: translateY(-5px) scale(1.03);
        z-index: 15;
    }}
    .team-figure img.cutout-img {{
        height: 100% !important;
        width: auto !important;
        max-width: 290px !important;
        object-fit: contain !important;
        object-position: bottom center !important;
        display: block;
    }}
    /* Mirror left-wing cutouts so all four advisors gesture inward toward the central portal */
    .team-wing.left-wing .team-figure img.cutout-img {{
        transform: scaleX(-1);
    }}
    .team-figure.is-fallback {{
        height: clamp(180px, 30vh, 235px);
        margin: 0 6px 10px 6px;
    }}
    .team-figure img.fallback-img {{
        width: clamp(114px, 11vw, 146px) !important;
        height: clamp(160px, 26vh, 210px) !important;
        object-fit: cover !important;
        object-position: top center !important;
        border-radius: 75px 75px 10px 10px;
        border: 2.5px solid #D4A843;
        box-shadow: 0 10px 22px rgba(42, 26, 12, 0.25);
        display: block;
    }}

    /* Majestic Mausoleum Portal — NO CSS drop-shadow filter = silky 60fps zoom */
    .portal-3d {{
        position: relative !important;
        height: clamp(285px, 49vh, 405px) !important;
        width: auto !important;
        aspect-ratio: 460 / 520;
        margin: 0 !important;
        flex-shrink: 0;
        z-index: 5;
        background-size: 100% 100% !important;
        background-position: center !important;
        background-repeat: no-repeat !important;
        cursor: pointer !important;
        filter: none !important;
    }}
    .portal-doorway {{
        position: absolute !important;
        top: 46.5% !important;
        right: 25.2% !important;
        bottom: 5.8% !important;
        left: 25.2% !important;
        perspective: 950px !important;
        perspective-origin: 50% 52% !important;
        overflow: hidden !important;
    }}
    .portal-doorway .portal-glow {{
        position: absolute !important;
        inset: 0 !important;
        background: radial-gradient(circle at 50% 48%, #FFFDF6 0%, #FCE5A2 55%, rgba(212, 168, 67, 0.25) 100%) !important;
        opacity: 0 !important;
        transition: opacity 0.34s ease !important;
        pointer-events: none !important;
    }}
    .portal-doorway .door-leaf {{
        position: absolute !important;
        inset: auto !important;
        top: 0 !important;
        bottom: 0 !important;
        width: 50% !important;
        background:
            repeating-linear-gradient(
                90deg,
                rgba(42, 22, 10, 0.28) 0px,
                rgba(42, 22, 10, 0.28) 1.5px,
                transparent 1.5px,
                transparent 14px
            ),
            linear-gradient(180deg, #6B4022 0%, #4E2C15 55%, #371E0D 100%) !important;
        border: 1.5px solid #C59B27 !important;
        box-shadow: inset 0 0 18px rgba(0, 0, 0, 0.48) !important;
        transform-style: preserve-3d !important;
        backface-visibility: visible !important;
        will-change: transform;
        transition: transform 0.42s cubic-bezier(0.22, 1, 0.36, 1) !important;
        pointer-events: none !important;
    }}
    .portal-doorway .door-leaf-left {{
        left: 0 !important;
        right: auto !important;
        transform-origin: left center !important;
    }}
    .portal-doorway .door-leaf-right {{
        left: auto !important;
        right: 0 !important;
        transform-origin: right center !important;
    }}
    .mausoleum-khatam {{
        position: absolute;
        top: 23%;
        left: 50%;
        transform: translateX(-50%);
        width: 30px;
        height: 30px;
        border-radius: 50%;
        border: 2px solid #E8C563;
        background: radial-gradient(circle, rgba(240, 212, 122, 0.35), rgba(13, 79, 60, 0.72));
        box-shadow: inset 0 0 0 3px rgba(197, 155, 39, 0.35);
    }}
    .mausoleum-khatam::before {{
        content: "✦";
        position: absolute;
        inset: 0;
        display: flex;
        align-items: center;
        justify-content: center;
        color: #F7E199;
        font-size: 14px;
    }}
    .mausoleum-brass-bar {{
        position: absolute;
        left: 7%;
        right: 7%;
        height: 5px;
        border-radius: 2px;
        background: linear-gradient(90deg, #9C7212, #F7E49E, #C59B27, #8A6210);
    }}
    .mausoleum-brass-bar.top-bar {{ top: 9%; }}
    .mausoleum-brass-bar.mid-bar {{ top: 66%; }}
    .mausoleum-brass-bar.bot-bar {{ bottom: 9%; }}
    .mausoleum-ring-knocker {{
        position: absolute;
        top: 50%;
        width: 16px;
        height: 16px;
        border-radius: 50%;
        border: 2.5px solid #EBC867;
        background: radial-gradient(circle at 35% 35%, #FFF2B8, #A87A14 70%);
    }}
    .door-leaf-left .mausoleum-ring-knocker {{ right: 14%; }}
    .door-leaf-right .mausoleum-ring-knocker {{ left: 14%; }}

    .portal-3d:hover .door-leaf-left {{ transform: rotateY(56deg) !important; }}
    .portal-3d:hover .door-leaf-right {{ transform: rotateY(-56deg) !important; }}
    .portal-3d:hover .door-center-stile,
    .portal-3d.opening .door-center-stile {{
        opacity: 0 !important;
        transition: opacity 0.14s ease !important;
    }}
    .portal-3d:hover .portal-glow,
    .portal-3d.opening .portal-glow {{ opacity: 1 !important; }}

    .portal-3d.opening .door-leaf-left {{
        transform: rotateY(102deg) !important;
    }}
    .portal-3d.opening .door-leaf-right {{
        transform: rotateY(-102deg) !important;
    }}

    .entrance-text-panel {{
        background: rgba(250, 246, 240, 0.84);
        border: 1.5px solid rgba(197, 155, 39, 0.48);
        border-radius: 16px;
        padding: 9px 26px 10px 26px;
        margin-bottom: 0.5rem;
        box-shadow: 0 8px 24px rgba(54, 34, 14, 0.12);
        max-width: 820px;
    }}
    .entrance-title {{
        margin: 0 0 0.14rem 0 !important;
        font-size: clamp(1.38rem, 2.3vw, 1.95rem) !important;
        line-height: 1.18 !important;
        color: #0D4F3C !important;
        font-weight: 800 !important;
    }}
    .entrance-subtitle {{
        margin: 0 0 0.12rem 0 !important;
        font-size: 0.88rem !important;
        line-height: 1.35 !important;
        color: #2B332F !important;
        font-weight: 500;
    }}
    .entrance-slogan {{
        margin: 0 0 0.2rem 0 !important;
        font-size: 0.83rem !important;
        font-style: italic;
        color: #9F7412 !important;
        font-weight: 700;
    }}
    .entrance-disclaimer {{
        max-width: 720px;
        margin: 0 auto !important;
        font-size: 0.72rem !important;
        line-height: 1.3 !important;
        color: #544E46 !important;
    }}
    .entrance-enter-cta {{
        min-width: min(460px, 85vw);
        padding: 12px 28px;
        border-radius: 12px;
        border: 1.5px solid #D4A843;
        background: linear-gradient(135deg, #0D4F3C 0%, #146950 100%);
        color: #FAF6F0;
        font-size: 0.98rem;
        font-weight: 700;
        cursor: pointer;
        box-shadow: 0 8px 22px rgba(13, 79, 60, 0.28);
        transition: transform 0.18s ease, box-shadow 0.18s ease, background 0.18s ease;
    }}
    .entrance-enter-cta:hover {{
        transform: translateY(-2px);
        background: linear-gradient(135deg, #11624B 0%, #187C5F 100%);
        box-shadow: 0 12px 28px rgba(13, 79, 60, 0.36);
    }}

    @media (max-width: 960px) {{
        .team-wing {{ display: none; }}
    }}
    </style>
    """


HALLWAY_FULLSCREEN_CSS = f"""
<style>
{SHARED_OFFSCREEN_HIDE_CSS}
header[data-testid="stHeader"],
[data-testid="stToolbar"],
[data-testid="stDecoration"],
footer {{
    display: none !important;
    height: 0 !important;
}}
html, body,
[data-testid="stAppViewContainer"],
[data-testid="stMain"],
section.main {{
    overflow: hidden !important;
    height: 100vh !important;
    width: 100vw !important;
    margin: 0 !important;
    padding: 0 !important;
}}
[data-testid="stMainBlockContainer"],
.stMainBlockContainer,
section.main .block-container,
.block-container {{
    padding: 0 !important;
    margin: 0 !important;
    max-width: 100vw !important;
    width: 100vw !important;
    height: 100vh !important;
}}
div:has(> iframe[height="0"]) {{
    height: 0 !important;
    min-height: 0 !important;
    margin: 0 !important;
    padding: 0 !important;
    overflow: hidden !important;
}}

.perspective-corridor-stage {{
    position: fixed;
    inset: 0;
    width: 100vw;
    height: 100vh;
    overflow: hidden;
    background-size: 100% 100%;
    background-position: center;
    background-repeat: no-repeat;
    z-index: 10;
    will-change: transform;
    transform: scale(1) translateZ(0);
    transition: transform 0.46s cubic-bezier(0.22, 1, 0.36, 1);
}}
.perspective-corridor-stage.walking-through {{
    transform: scale(1.85) translateZ(0);
    pointer-events: none;
}}

.corridor-top-popup {{
    position: absolute;
    top: 16px;
    left: 50%;
    transform: translateX(-50%);
    z-index: 45;
    max-width: min(670px, 60vw);
    padding: 11px 42px 11px 24px;
    border-radius: 18px;
    background: rgba(14, 38, 30, 0.22) !important;
    backdrop-filter: blur(14px) saturate(120%) !important;
    -webkit-backdrop-filter: blur(14px) saturate(120%) !important;
    border: 1px solid rgba(246, 224, 152, 0.34) !important;
    box-shadow:
        0 8px 26px rgba(10, 14, 12, 0.16),
        inset 0 1px 0 rgba(255, 255, 255, 0.18) !important;
    text-align: center;
    color: #FAF6F0;
    opacity: 0;
    pointer-events: none;
    transition: opacity 0.28s ease;
}}
.corridor-top-popup.visible {{
    opacity: 1;
    pointer-events: auto;
}}
.corridor-top-popup[dir="rtl"] {{
    padding: 11px 24px 11px 42px;
}}
.perspective-corridor-stage.walking-through .corridor-top-popup,
.perspective-corridor-stage.walking-through .corridor-floating-controls {{
    display: none !important;
}}
.corridor-popup-title {{
    margin: 0 0 3px 0;
    font-size: clamp(1.02rem, 1.75vw, 1.38rem);
    font-weight: 800;
    color: #FFF0B3;
    line-height: 1.2;
    text-shadow: 0 2px 10px rgba(0, 0, 0, 0.45);
}}
.corridor-popup-sub {{
    margin: 0;
    font-size: clamp(0.75rem, 1.02vw, 0.86rem);
    color: rgba(255, 252, 246, 0.95);
    line-height: 1.35;
    font-weight: 500;
    text-shadow: 0 1px 6px rgba(0, 0, 0, 0.38);
}}
.corridor-popup-close {{
    position: absolute;
    top: 9px;
    right: 11px;
    width: 23px;
    height: 23px;
    border-radius: 50%;
    border: 1px solid rgba(246, 224, 152, 0.42);
    background: rgba(255, 255, 255, 0.12);
    color: #FAF6F0;
    font-size: 14px;
    font-weight: 700;
    line-height: 1;
    cursor: pointer;
    display: flex;
    align-items: center;
    justify-content: center;
    transition: background 0.2s ease;
}}
.corridor-top-popup[dir="rtl"] .corridor-popup-close {{
    right: auto;
    left: 11px;
}}
.corridor-popup-close:hover {{
    background: rgba(212, 168, 67, 0.48);
}}

.corridor-floating-controls {{
    position: absolute;
    top: 16px;
    right: 18px;
    z-index: 50;
    display: flex;
    gap: 8px;
}}
.corridor-matte-btn {{
    background: rgba(14, 38, 30, 0.34) !important;
    backdrop-filter: blur(14px) saturate(120%) !important;
    -webkit-backdrop-filter: blur(14px) saturate(120%) !important;
    border: 1px solid rgba(246, 224, 152, 0.42) !important;
    color: #FAF6F0;
    font-weight: 700;
    font-size: 0.82rem;
    padding: 8px 14px;
    border-radius: 12px;
    cursor: pointer;
    box-shadow: 0 6px 18px rgba(10, 14, 12, 0.18);
    transition: background 0.2s ease, transform 0.2s ease, border-color 0.2s ease;
}}
.corridor-matte-btn:hover {{
    background: rgba(197, 155, 39, 0.88) !important;
    color: #1E2421;
    border-color: #FFF2C2 !important;
    transform: translateY(-1px);
}}

.hall-door-slot {{
    position: absolute;
    display: flex;
    flex-direction: column;
    align-items: stretch;
    cursor: pointer;
    z-index: 15;
    transition: transform 0.42s cubic-bezier(0.22, 1, 0.36, 1);
    transform-style: preserve-3d;
}}
.hall-door-slot.left-near {{
    left: 1.6%;
    top: 13%;
    width: 19.6%;
    height: 81%;
    transform: perspective(1150px) rotateY(24deg);
    transform-origin: left center;
}}
.hall-door-slot.left-far {{
    left: 23.8%;
    top: 23%;
    width: 15.2%;
    height: 54%;
    transform: perspective(1150px) rotateY(28deg);
    transform-origin: left center;
}}
.hall-door-slot.right-near {{
    right: 1.6%;
    top: 13%;
    width: 19.6%;
    height: 81%;
    transform: perspective(1150px) rotateY(-24deg);
    transform-origin: right center;
}}
.hall-door-slot.right-far {{
    right: 23.8%;
    top: 23%;
    width: 15.2%;
    height: 54%;
    transform: perspective(1150px) rotateY(-28deg);
    transform-origin: right center;
}}

.hall-door-slot.left-near:hover,
.hall-door-slot.left-near.entering {{
    transform: perspective(1150px) rotateY(5deg) scale(1.04);
    z-index: 40;
}}
.hall-door-slot.left-far:hover,
.hall-door-slot.left-far.entering {{
    transform: perspective(1150px) rotateY(5deg) scale(1.16);
    z-index: 40;
}}
.hall-door-slot.right-near:hover,
.hall-door-slot.right-near.entering {{
    transform: perspective(1150px) rotateY(-5deg) scale(1.04);
    z-index: 40;
}}
.hall-door-slot.right-far:hover,
.hall-door-slot.right-far.entering {{
    transform: perspective(1150px) rotateY(-5deg) scale(1.16);
    z-index: 40;
}}

.hall-door-frame {{
    position: relative;
    flex: 1;
    border-radius: 5px 5px 2px 2px;
    background: linear-gradient(180deg, #4E2E18 0%, #3B2313 55%, #2B170B 100%);
    padding: 9px 9px 0 9px;
    border: 2px solid #8A6428;
    box-shadow:
        0 14px 28px rgba(24, 14, 7, 0.48),
        inset 0 0 0 1.5px rgba(212, 168, 67, 0.55);
    perspective: 1100px;
}}
.hall-door-slot:hover .hall-door-frame,
.hall-door-slot.entering .hall-door-frame {{
    box-shadow:
        0 18px 34px rgba(197, 155, 39, 0.48),
        inset 0 0 0 2px #F2D88B;
}}

.hall-door-room {{
    position: relative;
    width: 100%;
    height: 100%;
    background: radial-gradient(circle at 50% 38%, #FFF7E0 0%, #ECD19A 58%, #AE834E 100%);
    box-shadow: inset 0 8px 22px rgba(42, 24, 10, 0.42);
    overflow: hidden;
    perspective: 1100px;
}}
.hall-scallop-arch-overlay {{
    position: absolute;
    inset: 0;
    z-index: 4;
    background-image: url("{MOROCCAN_SCALLOP_ARCH_DATA_URI}");
    background-size: 100% 100%;
    background-repeat: no-repeat;
    pointer-events: none;
}}

.hall-door-advisor {{
    position: absolute;
    inset: 0;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    padding: 28% 10px 10px 10px;
    text-align: center;
    gap: 6px;
    z-index: 1;
}}
.hall-door-advisor img {{
    border-radius: 50% !important;
    object-fit: cover !important;
    object-position: top center !important;
    border: 3px solid #C59B27 !important;
    box-shadow: 0 5px 14px rgba(58, 36, 18, 0.32);
    transform: scale(0.9);
    transition: transform 0.42s cubic-bezier(0.22, 1, 0.36, 1);
}}
.hall-door-slot:hover .hall-door-advisor img,
.hall-door-slot.entering .hall-door-advisor img {{
    transform: scale(1.05);
}}
.hall-advisor-name {{
    font-size: 0.84rem;
    font-weight: 800;
    color: #0D4F3C;
    line-height: 1.15;
}}
.hall-advisor-desc {{
    font-size: 0.72rem;
    color: #423121;
    line-height: 1.22;
}}
.left-far .hall-advisor-name,
.right-far .hall-advisor-name {{ font-size: 0.7rem; }}
.left-far .hall-advisor-desc,
.right-far .hall-advisor-desc {{ font-size: 0.6rem; }}

.hall-door-leaf {{
    position: absolute;
    inset: 0;
    z-index: 2;
    background:
        repeating-linear-gradient(
            90deg,
            rgba(32, 17, 7, 0.25) 0px,
            rgba(32, 17, 7, 0.25) 2px,
            transparent 2px,
            transparent 16px
        ),
        linear-gradient(180deg, #6B4124 0%, #52301A 52%, #3D2312 100%);
    border: 1.5px solid #7E502D;
    box-shadow: inset 0 0 18px rgba(0, 0, 0, 0.42);
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    padding: 22% 10% 8% 10%;
    transform-style: preserve-3d;
    transition: transform 0.58s cubic-bezier(0.22, 1, 0.36, 1), opacity 0.4s ease;
    pointer-events: none;
}}
.hall-door-leaf.wall-left {{ transform-origin: left center; }}
.hall-door-leaf.wall-right {{ transform-origin: right center; }}
.hall-door-slot:hover .hall-door-leaf.wall-left {{
    transform: rotateY(108deg);
    opacity: 0.14;
}}
.hall-door-slot:hover .hall-door-leaf.wall-right {{
    transform: rotateY(-108deg);
    opacity: 0.14;
}}
.hall-door-slot.entering .hall-door-leaf.wall-left {{
    transform: rotateY(120deg);
    opacity: 0;
}}
.hall-door-slot.entering .hall-door-leaf.wall-right {{
    transform: rotateY(-120deg);
    opacity: 0;
}}

.door-wood-panel {{
    width: 100%;
    border: 2px solid rgba(197, 155, 39, 0.38);
    border-radius: 3px;
    background: linear-gradient(135deg, rgba(125, 78, 44, 0.42), rgba(38, 20, 9, 0.50));
    box-shadow: inset 0 2px 7px rgba(0, 0, 0, 0.45);
    display: flex;
    align-items: center;
    justify-content: center;
    padding: 6px;
}}
.door-wood-panel.top-panel {{ height: 50%; }}
.door-wood-panel.bottom-panel {{ height: 32%; }}

.door-riveted-brass-bar {{
    width: 100%;
    height: 13px;
    border-radius: 2px;
    background: linear-gradient(180deg, #F5DC8E 0%, #C89B35 55%, #8F6614 100%);
    border: 1px solid #5C3D0C;
    box-shadow: 0 2px 6px rgba(0, 0, 0, 0.45), inset 0 1px 1px rgba(255, 248, 214, 0.72);
    position: relative;
    margin: 4px 0;
}}
.door-riveted-brass-bar::after {{
    content: "•  •  •  •  •  •  •";
    position: absolute;
    inset: 0;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 8px;
    letter-spacing: 3px;
    color: rgba(58, 36, 12, 0.78);
}}

.door-mounted-plaque {{
    width: 94%;
    background: linear-gradient(180deg, #0F5B45 0%, #08392A 100%);
    border: 2px solid #D4A843;
    border-radius: 7px;
    padding: 8px 6px;
    text-align: center;
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.48), inset 0 0 0 1px rgba(246, 226, 153, 0.45);
    position: relative;
}}
.door-mounted-plaque::before,
.door-mounted-plaque::after {{
    content: "";
    position: absolute;
    top: 5px;
    width: 4.5px;
    height: 4.5px;
    border-radius: 50%;
    background: #F5E199;
}}
.door-mounted-plaque::before {{ left: 6px; }}
.door-mounted-plaque::after {{ right: 6px; }}

.plaque-num {{
    display: inline-block;
    background: linear-gradient(180deg, #F6E299, #C59B27);
    color: #36200E;
    font-size: 0.68rem;
    font-weight: 800;
    padding: 1px 8px;
    border-radius: 999px;
    margin-bottom: 3px;
}}
.plaque-title {{
    color: #FAF6F0;
    font-weight: 800;
    font-size: 0.88rem;
    line-height: 1.15;
    margin-bottom: 2px;
}}
.plaque-role {{
    color: #F2DF9F;
    font-weight: 600;
    font-size: 0.7rem;
    line-height: 1.16;
}}
.plaque-advisor {{
    color: rgba(250, 246, 240, 0.86);
    font-size: 0.65rem;
    margin-top: 3px;
    border-top: 1px solid rgba(212, 168, 67, 0.35);
    padding-top: 2px;
}}

.left-far .door-mounted-plaque,
.right-far .door-mounted-plaque {{ padding: 5px 4px; }}
.left-far .plaque-num,
.right-far .plaque-num {{ font-size: 0.56rem; padding: 1px 5px; }}
.left-far .plaque-title,
.right-far .plaque-title {{ font-size: 0.72rem; }}
.left-far .plaque-role,
.right-far .plaque-role {{ font-size: 0.58rem; }}
.left-far .plaque-advisor,
.right-far .plaque-advisor {{ font-size: 0.54rem; }}
.left-far .door-riveted-brass-bar,
.right-far .door-riveted-brass-bar {{ height: 9px; }}

.door-brass-handle {{
    position: absolute;
    top: 63%;
    width: 9px;
    height: 36px;
    border-radius: 5px;
    background: linear-gradient(180deg, #F6E299, #C59B27 55%, #845F12);
    border: 1px solid #3B2313;
    box-shadow: 0 2px 5px rgba(0, 0, 0, 0.45);
    transform: translateY(-50%);
}}
.door-brass-handle::after {{
    content: "";
    position: absolute;
    top: 44%;
    width: 18px;
    height: 5px;
    border-radius: 3px;
    background: linear-gradient(90deg, #F5E199, #B98A1F);
    border: 1px solid #3B2313;
}}
.wall-left .door-brass-handle {{ right: 4%; }}
.wall-left .door-brass-handle::after {{ right: 4px; }}
.wall-right .door-brass-handle {{ left: 4%; }}
.wall-right .door-brass-handle::after {{ left: 4px; }}

.far-exit-door-slot {{
    position: absolute;
    left: 43.4%;
    top: 34.0%;
    width: 13.2%;
    height: 27.8%;
    z-index: 20;
    cursor: pointer;
    background: #2A190E;
    padding: 6px 6px 0 6px;
    border: 2px solid #8A6428;
    border-radius: 4px 4px 0 0;
    box-shadow: 0 8px 20px rgba(24, 14, 7, 0.48);
    perspective: 900px;
    transition: transform 0.28s ease, box-shadow 0.28s ease;
}}
.far-exit-door-slot:hover,
.far-exit-door-slot.entering {{
    transform: scale(1.06);
    box-shadow: 0 12px 26px rgba(197, 155, 39, 0.55);
    z-index: 38;
}}
.far-exit-opening {{
    position: relative;
    width: 100%;
    height: 100%;
    overflow: hidden;
    background: radial-gradient(circle at 50% 45%, #FFFDF0 0%, #F7DF9C 55%, #C99A49 100%);
    perspective: 900px;
}}
.far-exit-inside-label {{
    position: absolute;
    inset: 0;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    text-align: center;
    color: #0D4F3C;
    font-weight: 800;
    font-size: 0.72rem;
    padding: 4px;
    z-index: 1;
}}
.far-exit-leaf {{
    position: absolute;
    top: 0;
    bottom: 0;
    width: 50%;
    background: linear-gradient(180deg, #5C3920, #3F2513);
    border: 1px solid #2A170B;
    display: flex;
    align-items: flex-start;
    justify-content: center;
    padding-top: 12%;
    z-index: 2;
    transition: transform 0.42s cubic-bezier(0.22, 1, 0.36, 1);
    pointer-events: none;
}}
.far-exit-leaf.leaf-l {{ left: 0; transform-origin: left center; }}
.far-exit-leaf.leaf-r {{ right: 0; transform-origin: right center; }}
.far-exit-door-slot:hover .far-exit-leaf.leaf-l,
.far-exit-door-slot.entering .far-exit-leaf.leaf-l {{ transform: rotateY(102deg); }}
.far-exit-door-slot:hover .far-exit-leaf.leaf-r,
.far-exit-door-slot.entering .far-exit-leaf.leaf-r {{ transform: rotateY(-102deg); }}
.far-exit-glass {{
    width: 68%;
    height: 52%;
    border-radius: 18px 18px 2px 2px;
    background: radial-gradient(circle at 50% 40%, #FFF5D6, #D4A66A 65%, #8A5D36);
    border: 1.5px solid rgba(212, 168, 67, 0.65);
}}
.far-exit-plaque {{
    position: absolute;
    top: -28px;
    left: 50%;
    transform: translateX(-50%);
    background: linear-gradient(90deg, #0D4F3C, #146950, #0D4F3C);
    color: #FAF6F0;
    border: 1.5px solid #D4A843;
    border-radius: 6px;
    padding: 2px 10px;
    font-size: 0.68rem;
    font-weight: 800;
    white-space: nowrap;
    box-shadow: 0 3px 8px rgba(0, 0, 0, 0.3);
}}
</style>
"""


def _inject_click_bridge(mode: str) -> None:
    """Handle 60fps single-layer GPU door transitions for both entrance and hallway + permanent popup dismissal."""
    components.html(
        f"""
        <script>
        (function() {{
            const parentWin = window.parent;
            const doc = parentWin.document;
            const VEIL_ID = 'mahkama-transition-veil';
            const POPUP_KEY = 'mahkama_hallway_popup_dismissed';

            const oldArrow = doc.getElementById('mahkama-scroll-bottom-btn');
            if (oldArrow) oldArrow.remove();
            if (parentWin.__mahkamaScrollObserver) {{
                try {{ parentWin.__mahkamaScrollObserver.disconnect(); }} catch (e) {{}}
                parentWin.__mahkamaScrollObserver = null;
            }}

            const existingVeil = doc.getElementById(VEIL_ID);
            if (existingVeil) {{
                requestAnimationFrame(function() {{
                    existingVeil.style.opacity = '0';
                    setTimeout(function() {{
                        const v = doc.getElementById(VEIL_ID);
                        if (v) v.remove();
                    }}, 260);
                }});
            }}

            function showTransitionVeil() {{
                let v = doc.getElementById(VEIL_ID);
                if (!v) {{
                    v = doc.createElement('div');
                    v.id = VEIL_ID;
                    Object.assign(v.style, {{
                        position: 'fixed',
                        inset: '0',
                        zIndex: '999999',
                        pointerEvents: 'none',
                        opacity: '0',
                        background: 'radial-gradient(circle at 50% 46%, #FFFDF5 0%, #F5E5BD 58%, #FAF6F0 100%)',
                        transition: 'opacity 0.24s ease-in-out',
                    }});
                    doc.body.appendChild(v);
                }}
                requestAnimationFrame(function() {{ v.style.opacity = '1'; }});
                setTimeout(function() {{
                    const stale = doc.getElementById(VEIL_ID);
                    if (stale) {{
                        stale.style.opacity = '0';
                        setTimeout(function() {{ if (stale.parentNode) stale.remove(); }}, 260);
                    }}
                }}, 1800);
            }}

            function findActionButtons(anchorId) {{
                const anchor = doc.getElementById(anchorId);
                if (!anchor) return [];
                let el = anchor.closest('[data-testid="stElementContainer"], .element-container');
                let sib = el ? el.nextElementSibling : null;
                while (sib) {{
                    const btns = sib.querySelectorAll ? Array.from(sib.querySelectorAll('button')) : [];
                    if (btns.length > 0) return btns;
                    sib = sib.nextElementSibling;
                }}
                return [];
            }}

            function bind() {{
                if ("{mode}" === "entrance") {{
                    let navigating = false;
                    const clickEntranceAction = function(idx) {{
                        const btns = findActionButtons('mahkama-entrance-actions-anchor');
                        if (btns[idx] && !btns[idx].disabled) btns[idx].click();
                    }};

                    const langBtn = doc.getElementById('mahkama-entrance-lang-btn');
                    if (langBtn) {{
                        langBtn.onclick = function(ev) {{
                            ev.stopPropagation();
                            if (navigating) return;
                            clickEntranceAction(1);
                        }};
                    }}

                    const triggerEntranceWalk = function(ev) {{
                        if (ev) ev.stopPropagation();
                        if (navigating) return;
                        navigating = true;

                        const stage = doc.querySelector('.entrance-scene-stage');
                        const portal = doc.querySelector('.portal-3d');
                        const doorway = doc.querySelector('.portal-doorway');

                        if (portal) portal.classList.add('opening');

                        if (stage && doorway) {{
                            const sRect = stage.getBoundingClientRect();
                            const dRect = doorway.getBoundingClientRect();
                            const cx = (dRect.left - sRect.left) + (dRect.width * 0.5);
                            const cy = (dRect.top - sRect.top) + (dRect.height * 0.52);
                            stage.style.transformOrigin = cx + 'px ' + cy + 'px';
                            setTimeout(function() {{
                                requestAnimationFrame(function() {{
                                    stage.classList.add('walking-through');
                                }});
                            }}, 85);
                        }}

                        setTimeout(showTransitionVeil, 220);
                        setTimeout(function() {{
                            clickEntranceAction(0);
                        }}, 450);
                    }};

                    const portal = doc.querySelector('.portal-3d');
                    if (portal) portal.onclick = triggerEntranceWalk;
                    const cta = doc.getElementById('mahkama-enter-cta');
                    if (cta) cta.onclick = triggerEntranceWalk;

                }} else if ("{mode}" === "hallway") {{
                    const popup = doc.querySelector('.corridor-top-popup');
                    if (popup) {{
                        let dismissed = false;
                        try {{ dismissed = parentWin.localStorage.getItem(POPUP_KEY) === '1'; }} catch (e) {{}}
                        if (dismissed) {{
                            popup.style.display = 'none';
                        }} else {{
                            requestAnimationFrame(function() {{ popup.classList.add('visible'); }});
                        }}
                    }}

                    const closeBtn = doc.querySelector('.corridor-popup-close');
                    if (closeBtn) {{
                        closeBtn.onclick = function(ev) {{
                            ev.stopPropagation();
                            try {{ parentWin.localStorage.setItem(POPUP_KEY, '1'); }} catch (e) {{}}
                            if (popup) {{
                                popup.classList.remove('visible');
                                setTimeout(function() {{ popup.style.display = 'none'; }}, 260);
                            }}
                        }};
                    }}

                    let navigating = false;
                    const clickAction = function(idx) {{
                        const btns = findActionButtons('mahkama-hallway-actions-anchor');
                        if (btns[idx] && !btns[idx].disabled) btns[idx].click();
                    }};

                    doc.querySelectorAll('[data-hall-action]').forEach(function(el) {{
                        const idx = parseInt(el.getAttribute('data-hall-action') || '0', 10);
                        el.onclick = function(ev) {{
                            ev.stopPropagation();
                            if (navigating) return;

                            if (idx >= 5) {{
                                clickAction(idx);
                                return;
                            }}

                            navigating = true;
                            const stage = doc.querySelector('.perspective-corridor-stage');
                            el.classList.add('entering');

                            if (stage) {{
                                const sRect = stage.getBoundingClientRect();
                                const dRect = el.getBoundingClientRect();
                                const cx = (dRect.left - sRect.left) + (dRect.width * 0.5);
                                const cy = (dRect.top - sRect.top) + (dRect.height * 0.52);
                                stage.style.transformOrigin = cx + 'px ' + cy + 'px';
                                requestAnimationFrame(function() {{
                                    stage.classList.add('walking-through');
                                }});
                            }}

                            setTimeout(showTransitionVeil, 170);
                            setTimeout(function() {{
                                clickAction(idx);
                            }}, 410);
                        }};
                    }});
                }}
            }}

            bind();
            setTimeout(bind, 100);
        }})();
        </script>
        """,
        height=0,
        width=0,
    )


def _build_standing_advisor_html(desk_key: str, position_cls: str, lang: str) -> str:
    """Render one advisor standing directly in front of the Mahkama with inline size guards."""
    texts = DESK_CONFIG[desk_key][lang]
    img_uri, is_cutout = _get_welcome_visual(desk_key)
    tooltip = f"{texts['short_name']} — {texts['plaque_title']}"
    if is_cutout:
        return (
            f'<div class="team-figure {position_cls}" title="{tooltip}">'
            f'<img src="{img_uri}" alt="{texts["short_name"]}" class="cutout-img" '
            f'style="max-height:410px;width:auto;display:block;" />'
            f'</div>'
        )
    return (
        f'<div class="team-figure is-fallback {position_cls}" title="{tooltip}">'
        f'<img src="{img_uri}" alt="{texts["short_name"]}" class="fallback-img" '
        f'style="width:130px;height:190px;object-fit:cover;display:block;" />'
        f'</div>'
    )


def render_entrance() -> None:
    """Render Entrance with fixed LTR team positions across FR/AR and silky 60fps walk-through portal."""
    ext_bg_uri = _get_entrance_background_uri()
    st.markdown(_clean_html(_build_entrance_css(ext_bg_uri)), unsafe_allow_html=True)

    lang = st.session_state.get("lang", "fr")
    t = _get_ui_text(lang)
    text_dir = 'dir="rtl"' if lang == "ar" else 'dir="ltr"'

    left_team_html = (
        _build_standing_advisor_html("general", "outer-person", lang)
        + _build_standing_advisor_html("travail", "inner-person", lang)
    )
    right_team_html = (
        _build_standing_advisor_html("doc", "inner-person", lang)
        + _build_standing_advisor_html("moudawana", "outer-person", lang)
    )

    st.markdown(
        _clean_html(f"""
        <div class="entrance-scene-stage">
            <div class="entrance-floating-controls">
                <button type="button" id="mahkama-entrance-lang-btn" class="entrance-lang-btn">{t["lang_toggle"]}</button>
            </div>
            <div class="entrance-container">
                <div class="entrance-team-stage" dir="ltr">
                    <div class="team-wing left-wing">{left_team_html}</div>
                    <div class="portal-3d"
                         role="button"
                         tabindex="0"
                         style="background-image: url('{MAUSOLEUM_PORTAL_DATA_URI}');">
                        <div class="portal-doorway">
                            <div class="portal-glow"></div>
                            <div class="door-leaf door-leaf-left">
                                <div class="mausoleum-brass-bar top-bar"></div>
                                <div class="mausoleum-khatam"></div>
                                <div class="mausoleum-ring-knocker"></div>
                                <div class="mausoleum-brass-bar mid-bar"></div>
                                <div class="mausoleum-brass-bar bot-bar"></div>
                            </div>
                            <div class="door-leaf door-leaf-right">
                                <div class="mausoleum-brass-bar top-bar"></div>
                                <div class="mausoleum-khatam"></div>
                                <div class="mausoleum-ring-knocker"></div>
                                <div class="mausoleum-brass-bar mid-bar"></div>
                                <div class="mausoleum-brass-bar bot-bar"></div>
                            </div>
                            <div class="door-center-stile"></div>
                        </div>
                    </div>
                    <div class="team-wing right-wing">{right_team_html}</div>
                </div>
                <div class="entrance-text-panel" {text_dir}>
                    <h1 class="entrance-title">{t["entrance_title"]}</h1>
                    <p class="entrance-subtitle">{t["entrance_subtitle"]}</p>
                    <p class="entrance-slogan">{t["entrance_slogan"]}</p>
                    <p class="entrance-disclaimer">{t["entrance_disclaimer"]}</p>
                </div>
                <button type="button" id="mahkama-enter-cta" class="entrance-enter-cta" {text_dir}>{t["entrance_btn"]}</button>
            </div>
        </div>
        <div id="mahkama-entrance-actions-anchor" style="height:0;overflow:hidden;"></div>
        """),
        unsafe_allow_html=True,
    )

    act_cols = st.columns(2)
    with act_cols[0]:
        if st.button("enter_mahkama", key="entrance_real_enter_btn"):
            st.session_state.view = "hallway"
            st.rerun()
    with act_cols[1]:
        if st.button("toggle_lang", key="entrance_lang_toggle_btn"):
            st.session_state.lang = "ar" if lang == "fr" else "fr"
            st.rerun()

    _inject_click_bridge("entrance")


def _build_perspective_door_html(desk_key: str, action_idx: int, slot_cls: str, wall_cls: str, lang: str) -> str:
    """Build HTML for a dark-cedar scalloped-arch corridor door with inline image size guards."""
    texts = DESK_CONFIG[desk_key][lang]
    portrait_uri = _get_portrait_data_uri(desk_key)
    dir_attr = 'dir="rtl"' if lang == "ar" else 'dir="ltr"'
    img_px = "62px" if "far" in slot_cls else "90px"

    return _clean_html(f"""
    <div class="hall-door-slot {slot_cls}" data-hall-action="{action_idx}" role="button" tabindex="0" title="{texts['title']}" {dir_attr}>
        <div class="hall-door-frame">
            <div class="hall-door-room">
                <div class="hall-door-advisor">
                    <img src="{portrait_uri}" alt="{texts['short_name']}"
                         style="width:{img_px};height:{img_px};max-width:{img_px};max-height:{img_px};border-radius:50%;object-fit:cover;object-position:top center;" />
                    <div class="hall-advisor-name">{texts["short_name"]}</div>
                    <div class="hall-advisor-desc">{texts["desc"]}</div>
                </div>
                <div class="hall-door-leaf {wall_cls}">
                    <div class="door-wood-panel top-panel">
                        <div class="door-mounted-plaque">
                            <span class="plaque-num">{texts["num"]}</span>
                            <div class="plaque-title">{texts["plaque_title"]}</div>
                            <div class="plaque-role">{texts["plaque_role"]}</div>
                            <div class="plaque-advisor">{texts["short_name"]}</div>
                        </div>
                    </div>
                    <div class="door-riveted-brass-bar"></div>
                    <div class="door-wood-panel bottom-panel"></div>
                    <div class="door-brass-handle"></div>
                </div>
                <div class="hall-scallop-arch-overlay"></div>
            </div>
        </div>
    </div>
    """)


def render_hallway() -> None:
    """Render the fullscreen traditional Moroccan 1-point perspective Mahkama Hallway."""
    st.markdown(_clean_html(HALLWAY_FULLSCREEN_CSS), unsafe_allow_html=True)

    lang = st.session_state.get("lang", "fr")
    t = _get_ui_text(lang)
    dir_attr = 'dir="rtl"' if lang == "ar" else 'dir="ltr"'

    doors_html = "\n".join([
        _build_perspective_door_html("moudawana", 0, "left-near", "wall-left", lang),
        _build_perspective_door_html("travail", 1, "left-far", "wall-left", lang),
        _build_perspective_door_html("doc", 2, "right-near", "wall-right", lang),
        _build_perspective_door_html("general", 3, "right-far", "wall-right", lang),
    ])

    far_exit_door_html = _clean_html(f"""
    <div class="far-exit-door-slot" data-hall-action="4" role="button" tabindex="0" title="{t['exit_door_title']}" {dir_attr}>
        <div class="far-exit-plaque">🚪 {t["exit_door_title"]}</div>
        <div class="far-exit-opening">
            <div class="far-exit-inside-label">
                <span>🏛️</span>
                <span>{t["exit_door_title"]}</span>
            </div>
            <div class="far-exit-leaf leaf-l"><div class="far-exit-glass"></div></div>
            <div class="far-exit-leaf leaf-r"><div class="far-exit-glass"></div></div>
        </div>
    </div>
    """)

    st.markdown(
        _clean_html(f"""
        <div class="perspective-corridor-stage" style="background-image: url('{CORRIDOR_PERSPECTIVE_DATA_URI}');">
            <div class="corridor-top-popup" {dir_attr}>
                <button type="button" class="corridor-popup-close" aria-label="{t['close_popup']}" title="{t['close_popup']}">×</button>
                <div class="corridor-popup-title">{t["hallway_title"]}</div>
                <p class="corridor-popup-sub">{t["hallway_subtitle"]}</p>
            </div>
            <div class="corridor-floating-controls">
                <button type="button" class="corridor-matte-btn" data-hall-action="5">{t["lang_toggle"]}</button>
                <button type="button" class="corridor-matte-btn" data-hall-action="6">{t["dashboard_btn"]}</button>
            </div>
            {far_exit_door_html}
            {doors_html}
        </div>
        <div id="mahkama-hallway-actions-anchor" style="height:0;overflow:hidden;"></div>
        """),
        unsafe_allow_html=True,
    )

    action_cols = st.columns(7)
    desk_keys = ["moudawana", "travail", "doc", "general"]
    for idx, key in enumerate(desk_keys):
        with action_cols[idx]:
            if st.button(f"open_{key}", key=f"door_btn_{key}"):
                st.session_state.active_desk = key
                st.session_state.lois_filter = DESK_CONFIG[key]["laws_filter"]
                st.session_state.view = "chat"
                st.rerun()

    with action_cols[4]:
        if st.button("exit_to_entrance", key="hallway_exit_home_btn"):
            st.session_state.view = "entrance"
            st.session_state.active_desk = None
            st.session_state.lois_filter = None
            st.rerun()

    with action_cols[5]:
        if st.button("toggle_lang", key="hallway_lang_btn"):
            st.session_state.lang = "ar" if lang == "fr" else "fr"
            st.rerun()

    with action_cols[6]:
        if st.button("open_dashboard", key="hallway_dash_btn"):
            st.session_state.previous_view = "hallway"
            st.session_state.view = "dashboard"
            st.rerun()

    _inject_click_bridge("hallway")


__all__ = ["render_entrance", "render_hallway", "DESK_CONFIG"]