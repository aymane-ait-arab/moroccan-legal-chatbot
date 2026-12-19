"""
Theme utilities — CSS injection for Traditional Moroccan Mahkama Streamlit app.
Import and call `inject_theme_css()` once in `main.py`.
"""
import streamlit as st


THEME_CSS = """
/* ============================================================
   TRADITIONAL MOROCCAN MAHKA THEME
   Colors:
     --parchment: #FAF6F0 (warm parchment)
     --emerald:   #0D4F3C (emerald)
     --brass:     #C59B27 (brass gold)
     --cedar:     #5C3A21 (cedar wood)
     --text:      #1E2421 (dark forest)
   ============================================================ */

:root {
    --parchment: #FAF6F0;
    --parchment-secondary: #F2EBE0;
    --emerald: #0D4F3C;
    --emerald-light: #156B52;
    --brass: #C59B27;
    --brass-light: #D4A843;
    --cedar: #5C3A21;
    --text: #1E2421;
    /* Portal frame background (set inline via style attr) */
    --portal-frame-bg: none;
}

/* ---- Global page background ---- */
.stApp {
    background: var(--parchment);
    color: var(--text);
}

/* ---- Aggressive top/bottom padding removal for zero-scroll entrance (1366x768) ---- */
header[data-testid="stHeader"],
[data-testid="stToolbar"] {
    display: none !important;
    height: 0 !important;
    visibility: hidden !important;
}

[data-testid="stMainBlockContainer"],
.stMainBlockContainer,
section.main .block-container,
.block-container,
section.main {
    padding-top: 0.4rem !important;
    padding-bottom: 0.4rem !important;
    max-width: 1120px !important;
}

/* ---- Hide sidebar when requested ---- */
.hide-sidebar [data-testid="stSidebar"],
.hide-sidebar [data-testid="stSidebarCollapsedControl"] {
    display: none !important;
}

/* ---- Hide sidebar when requested ---- */
.hide-sidebar [data-testid="stSidebar"],
.hide-sidebar [data-testid="stSidebarCollapsedControl"] {
    display: none !important;
}

/* ---- Smooth fade + slide transition on view/desk/lang changes (Fix 5) ---- */
@keyframes mahkamaFadeSlideA {
    from { opacity: 0; transform: translateY(10px); }
    to { opacity: 1; transform: translateY(0); }
}
@keyframes mahkamaFadeSlideB {
    from { opacity: 0; transform: translateY(10px); }
    to { opacity: 1; transform: translateY(0); }
}

/* Animation applied to main content container */
section.main .block-container {
    animation: mahkamaFadeSlideA 0.35s cubic-bezier(0.22, 1, 0.36, 1) both;
}

/* Alternate keyframe name via inline style injection in inject_theme_css() */

/* ---- Arched Moroccan Door Cards (Hallway) ---- */
.door-card {
    background: var(--parchment-secondary);
    border: 1px solid rgba(197, 155, 39, 0.3);
    border-radius: 20px 20px 14px 14px;
    padding: 12px 14px;
    text-align: center;
    transition:
        transform 0.18s ease,
        box-shadow 0.18s ease,
        border-color 0.18s ease;
    cursor: pointer;
    height: 100%;
    display: flex;
    flex-direction: column;
    justify-content: center;
    position: relative;
    overflow: hidden;
}

.door-card::before {
    content: "";
    position: absolute;
    top: 0;
    left: 50%;
    transform: translateX(-50%);
    width: 55%;
    height: 14px;
    background: var(--parchment-secondary);
    border: 1px solid rgba(197, 155, 39, 0.3);
    border-bottom: none;
    border-radius: 24px 24px 0 0;
    z-index: 1;
}

.door-card:hover {
    transform: translateY(-3px);
    box-shadow:
        0 10px 20px -6px rgba(197, 155, 39, 0.25),
        0 0 0 1px rgba(197, 155, 39, 0.5);
    border-color: var(--brass);
}

.door-card:active {
    transform: translateY(-1px);
}

.door-portrait-wrapper {
    display: flex;
    justify-content: center;
    margin-bottom: 8px;
    position: relative;
    z-index: 2;
}

.door-portrait,
.door-emblem {
    width: 84px !important;
    height: 84px !important;
    min-width: 84px !important;
    max-width: 84px !important;
    border-radius: 12px;
    object-fit: cover;
    object-position: top center;
    border: 2px solid var(--brass);
    box-shadow: 0 3px 8px rgba(92, 58, 33, 0.15);
    flex-shrink: 0;
}

.door-title {
    font-size: 1rem;
    font-weight: 700;
    color: var(--emerald);
    margin: 6px 0 3px 0;
    letter-spacing: 0.01em;
    position: relative;
    z-index: 2;
    line-height: 1.3;
}

.door-advisor {
    font-size: 0.78rem;
    color: var(--text);
    opacity: 0.75;
    margin: 0 0 4px 0;
    font-weight: 500;
    position: relative;
    z-index: 2;
    line-height: 1.3;
}

.door-desc {
    font-size: 0.72rem;
    color: var(--text);
    opacity: 0.55;
    margin: 0;
    line-height: 1.3;
    position: relative;
    z-index: 2;
    display: -webkit-box;
    -webkit-line-clamp: 1;
    -webkit-box-orient: vertical;
    overflow: hidden;
}

/* ---- Geometric Accent Divider (Moroccan pattern) ---- */
.ma-divider {
    height: 2px;
    background: linear-gradient(
        90deg,
        transparent 0%,
        var(--brass) 20%,
        var(--emerald) 50%,
        var(--brass) 80%,
        transparent 100%
    );
    border: none;
    border-radius: 1px;
    margin: 1rem 0;
    opacity: 0.6;
}

.ma-divider::before,
.ma-divider::after {
    content: "";
    display: block;
    width: 20px;
    height: 20px;
    margin: -8px auto 0;
    background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23C59B27' stroke-width='1.5'%3E%3Cpath d='M12 2L2 7l10 5 10-5-10-5zM2 17l10 5 10-5M2 12l10 5 10-5'/%3E%3C/svg%3E");
    background-size: contain;
    background-repeat: no-repeat;
    background-position: center;
    opacity: 0.4;
}

/* ---- Advisor Header Card (Chat) - Fixed layout (Fix 2) ---- */
.advisor-header {
    background: linear-gradient(135deg, var(--parchment-secondary) 0%, #FFFFFF 100%);
    border: 1px solid rgba(197, 155, 39, 0.25);
    border-radius: 16px;
    padding: 16px 20px;
    margin-bottom: 12px;
    display: flex;
    align-items: center;
    gap: 20px;
    box-shadow: 0 2px 8px -2px rgba(13, 79, 60, 0.08);
}

.advisor-avatar-wrapper {
    flex-shrink: 0;
    display: flex;
    align-items: center;
}

.advisor-portrait,
.advisor-emblem {
    width: 150px !important;
    height: 150px !important;
    min-width: 150px !important;
    max-width: 150px !important;
    border-radius: 16px;
    border: 3px solid var(--brass);
    object-fit: cover;
    object-position: top center;
    flex-shrink: 0;
    box-shadow: 0 4px 12px rgba(92, 58, 33, 0.15);
}

.advisor-info {
    flex: 1;
    min-width: 0;
    white-space: normal;
    word-break: normal;
    overflow-wrap: break-word;
}

.advisor-name {
    font-size: 1.15rem;
    font-weight: 700;
    color: var(--emerald);
    margin: 0 0 4px 0;
    line-height: 1.3;
}

.advisor-plaque {
    font-size: 0.9rem;
    font-weight: 600;
    color: var(--cedar);
    background: linear-gradient(90deg, rgba(197, 155, 39, 0.15), transparent);
    padding: 3px 10px;
    border-radius: 6px;
    display: inline-block;
    margin-bottom: 4px;
    border: 1px solid rgba(197, 155, 39, 0.3);
}

.advisor-scope {
    font-size: 0.75rem;
    color: var(--emerald);
    background: rgba(13, 79, 60, 0.1);
    padding: 2px 8px;
    border-radius: 999px;
    font-weight: 600;
    white-space: nowrap;
    display: inline-block;
}

/* Warm welcome message bubble */
.advisor-welcome {
    background: linear-gradient(135deg, rgba(197, 155, 39, 0.08), rgba(13, 79, 60, 0.05));
    border: 1px solid rgba(197, 155, 39, 0.2);
    border-left: 3px solid var(--brass);
    border-radius: 10px;
    padding: 12px 16px;
    margin: 8px 0 12px 0;
    font-size: 0.9rem;
    color: var(--text);
    line-height: 1.6;
}

/* ---- Moudawana Mediation Banner ---- */
.mediation-banner {
    background: linear-gradient(90deg, rgba(197, 155, 39, 0.12), rgba(13, 79, 60, 0.08));
    border: 1px solid rgba(197, 155, 39, 0.3);
    border-left: 4px solid var(--brass);
    border-radius: 10px;
    padding: 0.875rem 1rem;
    margin: 1rem 0;
    display: flex;
    align-items: flex-start;
    gap: 0.75rem;
}

.mediation-icon {
    font-size: 1.25rem;
    flex-shrink: 0;
    margin-top: 0.1rem;
}

.mediation-content {
    flex: 1;
    font-size: 0.875rem;
    color: var(--text);
    line-height: 1.5;
}

.mediation-content strong {
    color: var(--emerald);
}

/* ---- RTL Message Helper ---- */
.rtl-message {
    direction: rtl;
    text-align: right;
}

/* ---- RTL layout fixes ---- */
[dir="rtl"] .door-card,
[dir="rtl"] .advisor-header,
[dir="rtl"] .mediation-banner {
    direction: rtl;
}

[dir="rtl"] .door-advisor,
[dir="rtl"] .door-desc,
[dir="rtl"] .advisor-plaque,
[dir="rtl"] .advisor-scope,
[dir="rtl"] .mediation-content {
    text-align: right;
}

/* ---- Entrance Page (Zero-scroll compact) ---- */
.entrance-container {
    max-width: 720px;
    margin: 0.5rem auto 1rem auto;
    padding: 1rem 1.5rem;
    text-align: center;
}

.entrance-title {
    font-size: 2rem;
    font-weight: 800;
    color: var(--emerald);
    margin: 0.5rem 0 0.3rem 0;
    letter-spacing: -0.02em;
    background: linear-gradient(135deg, var(--emerald), var(--brass));
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
    line-height: 1.2;
}

.entrance-subtitle {
    font-size: 1rem;
    color: var(--text);
    opacity: 0.7;
    margin: 0 0 0.5rem 0;
    font-weight: 400;
    line-height: 1.4;
}

.entrance-slogan {
    font-size: 0.95rem;
    font-style: italic;
    color: var(--brass);
    margin: 0 0 0.75rem 0;
    font-weight: 500;
    line-height: 1.4;
}

.entrance-disclaimer {
    font-size: 0.75rem;
    color: var(--text);
    opacity: 0.5;
    margin: 0.5rem 0 1rem 0;
    line-height: 1.5;
}

.entrance-btn {
    background: linear-gradient(135deg, var(--emerald), var(--emerald-light)) !important;
    color: white !important;
    border: none !important;
    border-radius: 10px !important;
    padding: 0.75rem 2rem !important;
    font-size: 1rem !important;
    font-weight: 700 !important;
    letter-spacing: 0.02em !important;
    box-shadow: 0 6px 20px -6px rgba(13, 79, 60, 0.5) !important;
    transition: transform 0.15s ease, box-shadow 0.15s ease !important;
}

.entrance-btn:hover {
    transform: translateY(-2px) !important;
    box-shadow: 0 10px 28px -8px rgba(13, 79, 60, 0.6) !important;
}

.entrance-btn:active {
    transform: translateY(0) !important;
}

/* ============================================================
   MONUMENTAL MOROCCAN PORTAL — 3D Double-Door Animation
   ============================================================ */

.portal-3d {
    position: relative;
    width: clamp(280px, 38vw, 360px);
    height: clamp(250px, 40vh, 320px);
    margin: 0 auto;
    /* Arch frame, zellij, lanterns, warm interior as background */
    background-image: var(--portal-frame-bg);
    background-size: contain;
    background-repeat: no-repeat;
    background-position: center;
    filter: drop-shadow(0 20px 40px rgba(0,0,0,0.35));
}

/* Perspective container INSIDE the arch opening */
.portal-doorway {
    position: absolute;
    inset: 29% 19% 5% 19%;
    perspective: 1200px;
    perspective-origin: center 70%;
}

/* Each 3D door leaf */
.door-leaf {
    position: absolute;
    top: 0;
    bottom: 0;
    width: 50%;
    background: linear-gradient(180deg, #8B5E3C 0%, #6B4226 30%, #5C3A21 70%, #4A2F1A 100%);
    border: 2px solid #C59B27;
    border-radius: 2px;
    box-shadow:
        inset 0 0 0 1px rgba(212, 168, 67, 0.3),
        inset 0 2px 4px rgba(0,0,0,0.2),
        0 4px 16px rgba(0,0,0,0.3);
    transform-style: preserve-3d;
    z-index: 1;
    overflow: hidden;
}

/* Keyframe animations (play on mount after st.rerun) */
@keyframes openLeftDoor {
    from { transform: rotateY(0deg); }
    to { transform: rotateY(-108deg); }
}
@keyframes openRightDoor {
    from { transform: rotateY(0deg); }
    to { transform: rotateY(108deg); }
}
@keyframes portalZoomIn {
    from { transform: scale(1); }
    to { transform: scale(1.06); }
}

/* Wood grain overlay */
.door-leaf::before {
    content: "";
    position: absolute;
    inset: 0;
    background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 200 400'%3E%3Cpath d='M0,50 Q20,45 40,50 Q60,55 80,50 Q100,45 120,50 Q140,55 160,50 Q180,45 200,50' stroke='%234A2F1A' stroke-width='0.5' fill='none' opacity='0.3'/%3E%3Cpath d='M0,120 Q20,115 40,120 Q60,125 80,120 Q100,115 120,120 Q140,125 160,120 Q180,115 200,120' stroke='%234A2F1A' stroke-width='0.5' fill='none' opacity='0.2'/%3E%3Cpath d='M0,200 Q20,195 40,200 Q60,205 80,200 Q100,195 120,200 Q140,205 160,200 Q180,195 200,200' stroke='%234A2F1A' stroke-width='0.5' fill='none' opacity='0.2'/%3E%3Cpath d='M0,280 Q20,275 40,280 Q60,285 80,280 Q100,275 120,280 Q140,285 160,280 Q180,275 200,280' stroke='%234A2F1A' stroke-width='0.5' fill='none' opacity='0.15'/%3E%3Cpath d='M0,360 Q20,355 40,360 Q60,365 80,360 Q100,355 120,360 Q140,365 160,360 Q180,355 200,360' stroke='%234A2F1A' stroke-width='0.5' fill='none' opacity='0.1'/%3E%3C/svg%3E");
    background-size: 100% 100%;
    pointer-events: none;
}

/* Brass horizontal bands (3 bands) */
.door-leaf::after {
    content: "";
    position: absolute;
    left: 8%;
    right: 8%;
    height: 6px;
    background: linear-gradient(90deg, #F5E6A0, #D4A843, #A67C1E);
    box-shadow: 0 0 8px rgba(197, 155, 39, 0.6), inset 0 1px 2px rgba(255,255,255,0.3);
    border-radius: 2px;
}
.door-leaf .band-2,
.door-leaf .band-3 {
    position: absolute;
    left: 8%;
    right: 8%;
    height: 6px;
    background: linear-gradient(90deg, #F5E6A0, #D4A843, #A67C1E);
    box-shadow: 0 0 8px rgba(197, 155, 39, 0.6), inset 0 1px 2px rgba(255,255,255,0.3);
    border-radius: 2px;
}
.door-leaf::after { top: 15%; }
.door-leaf .band-2 { top: 45%; }
.door-leaf .band-3 { top: 75%; }

/* Left door leaf (hinges on left) */
.door-leaf-left {
    left: 0;
    transform-origin: left center;
    border-top-right-radius: 0;
    border-bottom-right-radius: 0;
    border-right: 1px solid #A67C1E;
}

/* Right door leaf (hinges on right) */
.door-leaf-right {
    right: 0;
    transform-origin: right center;
    border-top-left-radius: 0;
    border-bottom-left-radius: 0;
    border-left: 1px solid #A67C1E;
}

/* Center brass vertical strip (meeting stile) */
.door-center-stile {
    position: absolute;
    top: 0;
    bottom: 0;
    left: 50%;
    width: 8px;
    margin-left: -4px;
    background: linear-gradient(180deg, #F0D47A, #D4A843, #C59B27, #A67C1E);
    box-shadow: 0 0 12px rgba(197, 155, 39, 0.5);
    z-index: 2;
    pointer-events: none;
}

/* Door knockers */
.door-knocker {
    position: absolute;
    top: 48%;
    width: 28px;
    height: 28px;
    border-radius: 50%;
    background: radial-gradient(circle at 30% 30%, #F5E6A0, #D4A843 60%, #A67C1E);
    border: 2px solid #8B6B1A;
    box-shadow: 0 3px 8px rgba(0,0,0,0.3), inset 0 1px 2px rgba(255,255,255,0.2);
    pointer-events: none;
}
.door-leaf-left .door-knocker { right: 12%; }
.door-leaf-right .door-knocker { left: 12%; }
.door-knocker::before {
    content: "";
    position: absolute;
    top: 50%;
    left: 50%;
    transform: translate(-50%, -50%);
    width: 14px;
    height: 14px;
    border-radius: 50%;
    border: 2px solid #8B6B1A;
    background: transparent;
}

/* Warm golden glow behind doors */
.portal-glow {
    position: absolute;
    inset: 0;
    background: radial-gradient(ellipse at center, rgba(245, 230, 160, 0.18) 0%, rgba(212, 168, 67, 0.1) 40%, transparent 70%);
    opacity: 0;
    transition: opacity 0.4s ease;
    pointer-events: none;
    z-index: 0;
}

/* Hover state: doors slightly ajar */
.portal-3d:hover .door-leaf-left {
    transform: rotateY(-12deg);
}
.portal-3d:hover .door-leaf-right {
    transform: rotateY(12deg);
}
.portal-3d:hover .portal-glow {
    opacity: 1;
}

/* Opening animation state (triggered by click) — keyframes play on mount */
.portal-3d.opening .door-leaf-left {
    animation: openLeftDoor 0.9s cubic-bezier(0.22, 1, 0.36, 1) forwards;
}
.portal-3d.opening .door-leaf-right {
    animation: openRightDoor 0.9s cubic-bezier(0.22, 1, 0.36, 1) forwards;
}
.portal-3d.opening .portal-glow {
    opacity: 1;
    transition: opacity 0.3s ease 0.1s;
}
.portal-3d.opening {
    animation: portalZoomIn 0.9s cubic-bezier(0.22, 1, 0.36, 1) forwards;
    z-index: 10;
}

/* Entrance title RTL support */
.entrance-title[dir="rtl"] {
    direction: rtl;
    font-family: "Amiri", "Noto Naskh Arabic", "Segoe UI", Tahoma, sans-serif;
}

/* Hallway Page (Zero-scroll compact) ---- */
.hallway-header {
    text-align: center;
    margin-bottom: 1rem;
}

.hallway-title {
    font-size: 1.4rem;
    font-weight: 700;
    color: var(--emerald);
    margin: 0 0 0.3rem 0;
    line-height: 1.3;
}

.hallway-subtitle {
    font-size: 0.9rem;
    color: var(--text);
    opacity: 0.6;
    margin: 0;
    line-height: 1.4;
}

/* ---- Sidebar Quick-Switch Buttons ---- */
.desk-switch-btn {
    width: 100%;
    text-align: left;
    padding: 0.6rem 0.875rem;
    border-radius: 8px;
    border: 1px solid transparent;
    background: transparent;
    color: var(--text);
    font-size: 0.875rem;
    font-weight: 500;
    cursor: pointer;
    transition: all 0.15s ease;
    display: flex;
    align-items: center;
    gap: 0.5rem;
}

.desk-switch-btn:hover {
    background: rgba(197, 155, 39, 0.1);
    border-color: rgba(197, 155, 39, 0.3);
}

.desk-switch-btn.active {
    background: linear-gradient(135deg, rgba(13, 79, 60, 0.1), rgba(13, 79, 60, 0.05));
    border-color: var(--emerald);
    color: var(--emerald);
}

.desk-switch-btn .desk-icon {
    font-size: 1.1rem;
}

/* Starter question buttons */
.stButton > button[k^="starter_"] {
    font-size: 0.82rem !important;
    padding: 0.5rem 0.75rem !important;
    border-radius: 8px !important;
    white-space: normal !important;
    word-break: break-word !important;
    line-height: 1.3 !important;
}
"""


def inject_theme_css(hide_sidebar: bool = False, transition_tick: int = 0) -> None:
    """Inject the Traditional Moroccan Mahkama theme CSS into the page.

    Args:
        hide_sidebar: If True, injects CSS to hide the Streamlit sidebar.
        transition_tick: Incremented when view/desk/lang changes; used to alternate animation keyframe.
    """
    css = THEME_CSS

    if hide_sidebar:
        # Pure CSS approach — no <script> tags (Streamlit strips them)
        # Header hiding is now in base THEME_CSS for zero-scroll on entrance/hallway
        css += """
/* ---- Force-hide sidebar ---- */
section[data-testid="stSidebar"],
[data-testid="stSidebarCollapsedControl"] {
    display: none !important;
}
"""

    # Alternate animation keyframe name based on transition_tick parity (Fix 5)
    # This forces Streamlit to re-apply the animation on every navigation change
    anim_name = "mahkamaFadeSlideA" if (transition_tick % 2 == 0) else "mahkamaFadeSlideB"
    css += f"""
/* ---- Override animation with alternating keyframe name ---- */
section.main .block-container {{
    animation: {anim_name} 0.35s cubic-bezier(0.22, 1, 0.36, 1) both !important;
}}
"""

    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


def render_geometric_divider() -> None:
    """Render the Moroccan geometric accent divider."""
    st.markdown('<hr class="ma-divider">', unsafe_allow_html=True)


def set_rtl_direction(is_arabic: bool = False) -> None:
    """No-op compatibility shim for older views (dashboard.py).

    RTL is now handled via per-message `<div dir="rtl" class="rtl-message">`
    in chat.py and via `[dir="rtl"]` CSS rules in theme.css.
    """
    pass