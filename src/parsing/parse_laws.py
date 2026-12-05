"""
Découpe les textes français extraits (data/processed/txt/*.txt)
en articles et les enregistre en JSON (1 article = 1 entrée).

Usage (depuis la racine du projet) :
    python src/parsing/parse_laws.py
"""
import json
import re
from pathlib import Path

TXT = Path("data/processed/txt")
OUT = Path("data/processed")

# fichier texte -> (fichier JSON de sortie, nom de la loi, domaine)
LOIS = {
    "code_du_travail_fr": ("code_travail_fr", "Code du Travail", "droit_travail"),
    "moudawana_fr": ("moudawana_fr", "Moudawana", "droit_famille"),
    "doc_fr": ("doc_fr", "DOC", "droit_civil"),
}

# "Article 231" seul sur sa ligne (ancré au début de ligne : on ignore
# les renvois du genre "conformément à l'article 52")
HEADER = re.compile(
    r"^[ \t]*Article[ \t]+(premier|\d+(?:-\d+)?(?:[ \t]+(?:bis|ter|quater)\d*)?)(?:[ \t]+\d+)?[ \t]*$",
    re.M | re.I,
)
PAGE = re.compile(r"^[ \t]*-\s*\d+\s*-[ \t]*$", re.M)  # lignes "- 6 -"


def fix_number(
    raw: str,
    prev: int | None,
    prev_sub: tuple[int, int] | None,
) -> str:
    """Corrige les numéros de note collés aux numéros d'article (ex: 25635 -> 256, 618-3117 -> 618-3)."""
    raw = re.sub(r"\s+", " ", raw.strip())
    if raw.lower() == "premier":
        return "1"

    # Cas "618-3 bis119" -> "618-3 bis"
    m_latin = re.match(r"^(\d+(?:-\d+)?\s+(?:bis|ter|quater))\d+$", raw, re.I)
    if m_latin:
        return m_latin.group(1)

    # Cas hyphenated "base-sub" (ex: 2-12 -> 2-1, 417-178 -> 417-1, 618-3117 -> 618-3)
    m_hyph = re.match(r"^(\d+)-(\d+)$", raw)
    if m_hyph:
        base = int(m_hyph.group(1))
        sub_str = m_hyph.group(2)
        expected_sub = (prev_sub[1] + 1) if (prev_sub and prev_sub[0] == base) else 1
        if sub_str == str(expected_sub):
            return raw
        for k in range(expected_sub, expected_sub + 5):
            if sub_str.startswith(str(k)) and len(sub_str) > len(str(k)):
                return f"{base}-{k}"
        return raw

    if raw.isdigit() and prev is not None:
        if raw == str(prev + 1):
            return raw
        for k in range(prev + 1, prev + 6):
            if raw.startswith(str(k)) and len(raw) > len(str(k)):
                return str(k)
    return raw


def clean_body(text: str) -> str:
    """Normalise les retours ligne et caractères spéciaux Word."""
    body = text.replace("\uf02d", "-").replace("\r", "\n")
    body = re.sub(r"[ \t]+\n", "\n", body)
    body = re.sub(r"\n{3,}", "\n\n", body)
    return body.strip()


def parse(text: str, loi: str, domaine: str, langue: str = "fr") -> list[dict]:
    text = PAGE.sub("", text)
    matches = list(HEADER.finditer(text))
    articles, prev, prev_sub, seen, dropped = [], None, None, set(), []

    for i, m in enumerate(matches):
        num = fix_number(m.group(1), prev, prev_sub)
        if num.isdigit() and (prev is None or prev < int(num) <= prev + 60):
            prev = int(num)
            prev_sub = None
        else:
            m_hyph = re.match(r"^(\d+)-(\d+)$", num)
            if m_hyph:
                prev_sub = (int(m_hyph.group(1)), int(m_hyph.group(2)))

        if num in seen:  # doublon (ex. texte d'une loi modificative) : on garde le 1er
            dropped.append(num)
            continue
        seen.add(num)

        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        body = clean_body(text[m.end():end])
        if not body:  # article abrogé sans contenu
            continue

        articles.append({
            "loi": loi,
            "article": f"Art. {num}",
            "texte": body,
            "langue": langue,
            "domaine": domaine,
        })

    if dropped:
        print(f"   doublons ignorés : {len(dropped)} {dropped[:10]}")
    return articles


if __name__ == "__main__":
    for stem, (name, loi, domaine) in LOIS.items():
        text = (TXT / f"{stem}.txt").read_text(encoding="utf-8")
        arts = parse(text, loi, domaine)
        out = OUT / f"{name}.json"
        out.write_text(json.dumps(arts, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"{loi}: {len(arts)} articles -> {out}")
