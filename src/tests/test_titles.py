import pytest

from martevi.providers._internal.titles import fix_translated_title


@pytest.mark.parametrize(
    ("source", "translated", "expected"),
    [
        ("Still Life with Fish", "Ainda Vida com Peixe", "Natureza-morta com Peixe"),
        ("Still life with a Teapot", "Ainda a vida com um bule", "Natureza-morta com um bule"),
        ("Still-Life", "Ainda-vida", "Natureza-morta"),
        # The model sometimes leaves the phrase in English.
        ("Still Life, 2 bottles", "Still Life, 2 garrafas", "Natureza-morta, 2 garrafas"),
        (
            "Trompe-l'Oeil Still Life with a Flower",
            "Trompe-l'Oeil ainda vida com uma flor",
            "Trompe-l'Oeil natureza-morta com uma flor",
        ),
        ("Head of a Woman", "Chefe de uma mulher", "Cabeça de uma mulher"),
        ("Study for a Portrait", "Estude para um retrato", "Estudo para um retrato"),
        ("Madonna and Child", "Madonna e Criança", "Madonna e o Menino"),
        (
            "Virgin and Child with Saints",
            "Virgem e Criança com Santos",
            "Virgem e o Menino com Santos",
        ),
        ("Sidewall - fragment", "Parede lateral - fragmento", "Papel de parede - fragmento"),
        ("Sidewall - sample", "Lado da parede - amostra", "Papel de parede - amostra"),
        ("Sidewall sample", "Amostra de parede lateral", "Amostra de papel de parede"),
        ("Sidewall and border", "Parede lateral e fronteira", "Papel de parede e barrado"),
        ("Sidewall (USA)", '"Sidewall" (EUA)', "Papel de parede (EUA)"),
        (
            "Cup and Saucer, from a Tea Service",
            "Copo e Saucer, de um serviço de chá",
            "Xícara e pires, de um serviço de chá",
        ),
        (
            "Silhouette Portrait of a Young Woman",
            "Retrato de Silhouette de uma jovem mulher",
            "Retrato em silhueta de uma jovem mulher",
        ),
        (
            "Silhouette Portrait of a Man",
            "Retrato Silhouette de um homem",
            "Retrato em silhueta de um homem",
        ),
        ("Portrait in Silhouette", "Retrato em Silhouette", "Retrato em silhueta"),
        ("Self-Portrait in Silhouette", "Auto-retrato em Silhouette", "Autorretrato em silhueta"),
        (
            "Silhouette of a Young Woman",
            "Silhouette de uma jovem mulher",
            "Silhueta de uma jovem mulher",
        ),
        (
            "Carriage and Horses in Silhouette",
            "Transporte e cavalos em Silhouette",
            "Transporte e cavalos em silhueta",
        ),
        ("Silhouettes on the Bridge", "Silhuetas na Ponte", "Silhuetas na Ponte"),
        ("Inkwell with Cover", "Inkwell com capa", "Tinteiro com capa"),
        ("Design for an Inkstand", "Desenho para uma banca de tinta", "Desenho para um tinteiro"),
        ("inkwell", "Tinkwell.", "tinteiro"),
        ("Teapot", "Bule.", "Bule"),
        ("Mount Fuji", "Monte Fuji.", "Monte Fuji"),
    ],
)
def test_fixes_known_mistranslations(source, translated, expected):
    assert fix_translated_title(source, translated) == expected


def test_keeps_a_period_the_source_already_had():
    assert fix_translated_title("Portrait of J. Smith, Esq.", "Retrato de J. Smith, Esq.") == (
        "Retrato de J. Smith, Esq."
    )


def test_leaves_words_alone_when_the_source_lacks_the_phrase():
    # "Chefe" is the right word here; the fix only fires for a source "Head of".
    assert fix_translated_title("Chief of the Tribe", "Chefe da Tribo") == "Chefe da Tribo"
    assert fix_translated_title("Life Goes On", "Ainda a vida continua") == "Ainda a vida continua"
    # "Fronteira" stays when the source is about a frontier, not a border.
    assert fix_translated_title("The Frontier", "A Fronteira") == "A Fronteira"
    # Frieze is also an art fair; only whole titles are glossary entries.
    assert fix_translated_title("Frieze Week", "Semana Frieze") == "Semana Frieze"


def test_leaves_correct_translations_unchanged():
    assert fix_translated_title("Sunflowers", "Girassóis") == "Girassóis"
