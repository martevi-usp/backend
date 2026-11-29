"""Corrections for artwork titles the en→pt model translates wrongly.

Two layers, both checked against the installed model's actual output:

- TITLE_TRANSLATIONS replaces a whole, exact title (case/whitespace-insensitive)
  before the model sees it, for short titles it leaves in English or gets wrong.
- fix_translated_title() repairs recurring phrases inside longer titles after
  the model ran ("Still Life with Fish" -> "Ainda Vida com Peixe"). Each fix
  only fires when the English source contains the phrase, so a title that
  genuinely says "ainda" or "chefe" is left alone.
"""

import re

TITLE_TRANSLATIONS = {
    "bandbox": "Caixa de chapéu",
    "border": "Barrado",
    "bowl": "Tigela",
    "bust of a man": "Busto de homem",
    "bust of a woman": "Busto de mulher",
    "ceiling border": "Barrado de teto",
    "cover": "Tampa",
    "covered cup": "Taça com tampa",
    "cup": "Xícara",
    "cup and saucer": "Xícara e pires",
    "dado": "Lambri",
    "frieze": "Friso",
    "frieze fragment": "Fragmento de friso",
    "genre scene": "Cena de gênero",
    "jar": "Pote",
    "mug": "Caneca",
    "night watch": "A Ronda Noturna",
    "nude": "Nu",
    "pitcher": "Jarro",
    "print": "Gravura",
    "reclining nude": "Nu reclinado",
    "saucer": "Pires",
    "self-portrait": "Autorretrato",
    "shawl": "Xale",
    "sidewall": "Papel de parede",
    "sketchbook": "Caderno de esboços",
    "still life": "Natureza-morta",
    "the night watch": "A Ronda Noturna",
    "waistcoat": "Colete",
    "woodcut": "Xilogravura",
}

# (phrase in the English source, wrong rendering in the model's output, fix)
_PHRASE_FIXES: tuple[tuple[re.Pattern[str], re.Pattern[str], str], ...] = (
    (
        re.compile(r"\bstill[ -]life\b", re.IGNORECASE),
        re.compile(r"\bainda(?: a | |-)vida\b|\bstill[ -]life\b", re.IGNORECASE),
        "natureza-morta",
    ),
    (
        re.compile(r"^head of\b", re.IGNORECASE),
        re.compile(r"^chefe\b", re.IGNORECASE),
        "Cabeça",
    ),
    (
        re.compile(r"^study for\b", re.IGNORECASE),
        re.compile(r"^estude\b", re.IGNORECASE),
        "Estudo",
    ),
    (
        re.compile(r"\b(?:madonna|virgin) and child\b", re.IGNORECASE),
        re.compile(r"\be criança\b", re.IGNORECASE),
        "e o Menino",
    ),
    # Cooper Hewitt's wallpaper terms, which make up much of the Smithsonian's
    # art_design results ("Sidewall" alone titles hundreds of objects).
    (
        re.compile(r"\bsidewall\b", re.IGNORECASE),
        re.compile(
            r'\bde lado\b|\bparede lateral\b|\blado da parede\b|"?\bsidewall\b"?', re.IGNORECASE
        ),
        "papel de parede",
    ),
    (
        re.compile(r"\bborder\b", re.IGNORECASE),
        re.compile(r"\bfronteira\b", re.IGNORECASE),
        "barrado",
    ),
    (
        re.compile(r"\bcups? and saucers?\b", re.IGNORECASE),
        re.compile(r"\bcopos? e (?:saucers?|pires)\b", re.IGNORECASE),
        "xícara e pires",
    ),
)


def normalized(text: str) -> str:
    return " ".join(text.casefold().split())


def _first_letter_is_upper(text: str) -> bool:
    return next((char.isupper() for char in text if char.isalpha()), False)


def fix_translated_title(source: str, translated: str) -> str:
    fixed = translated
    for source_phrase, wrong, replacement in _PHRASE_FIXES:
        if source_phrase.search(source):
            fixed = wrong.sub(replacement, fixed)
    # A replacement at the very start keeps the title capitalised. Compares first
    # letters, not first characters: the model may wrap a word in quotes.
    if fixed != translated and _first_letter_is_upper(source):
        index = next((i for i, char in enumerate(fixed) if char.isalpha()), None)
        if index is not None:
            fixed = fixed[:index] + fixed[index].upper() + fixed[index + 1 :]
    # The model appends a period to some short titles ("Teapot" -> "Bule.").
    if fixed.endswith(".") and not source.rstrip().endswith("."):
        fixed = fixed[:-1].rstrip()
    return fixed
