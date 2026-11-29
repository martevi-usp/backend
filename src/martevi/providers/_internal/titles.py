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
    "bowl": "Tigela",
    "bust of a man": "Busto de homem",
    "bust of a woman": "Busto de mulher",
    "cup and saucer": "Xícara e pires",
    "genre scene": "Cena de gênero",
    "jar": "Pote",
    "night watch": "A Ronda Noturna",
    "nude": "Nu",
    "print": "Gravura",
    "reclining nude": "Nu reclinado",
    "self-portrait": "Autorretrato",
    "sketchbook": "Caderno de esboços",
    "still life": "Natureza-morta",
    "the night watch": "A Ronda Noturna",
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
)


def normalized(text: str) -> str:
    return " ".join(text.casefold().split())


def fix_translated_title(source: str, translated: str) -> str:
    fixed = translated
    for source_phrase, wrong, replacement in _PHRASE_FIXES:
        if source_phrase.search(source):
            fixed = wrong.sub(replacement, fixed)
    # A replacement at the very start keeps the title capitalised.
    if fixed and translated[:1].isupper():
        fixed = fixed[:1].upper() + fixed[1:]
    # The model appends a period to some short titles ("Teapot" -> "Bule.").
    if fixed.endswith(".") and not source.rstrip().endswith("."):
        fixed = fixed[:-1].rstrip()
    return fixed
