from conftest import FakeProvider, FakeTranslator

from martevi.providers import MuseumProvider, TranslatingProvider
from martevi.schema import Artwork, ArtworkSummary


def _full_artwork() -> Artwork:
    return Artwork(
        id="met:436535",
        provider_id="met",
        title="Wheat Field with Cypresses",
        date="1889",
        thumbnail_url="https://example.org/thumb.jpg",
        height_cm=73.2,
        width_cm=93.4,
        description="A wall note about the painting.",
        medium="Oil on canvas",
        culture="Dutch",
        department="European Paintings",
        image_url="https://example.org/full.jpg",
        image_zoom_url="https://example.org/iiif",
        source_url="https://example.org/436535",
    )


def _artwork_with_missing_fields() -> Artwork:
    return Artwork(
        id="met:1",
        provider_id="met",
        title="Untitled",
        date=None,
        thumbnail_url=None,
        height_cm=None,
        width_cm=None,
        description=None,
        medium=None,
        culture=None,
        department=None,
        image_url=None,
        image_zoom_url=None,
        source_url=None,
    )


def _summary() -> ArtworkSummary:
    return ArtworkSummary(
        id="met:436535",
        provider_id="met",
        title="Wheat Field with Cypresses",
        date="1889",
        thumbnail_url="https://example.org/thumb.jpg",
        height_cm=73.2,
        width_cm=93.4,
    )


async def test_search_translates_title():
    provider = FakeProvider("met", [_summary()], {})
    translating = TranslatingProvider(provider, FakeTranslator())

    results = await translating.search("wheat", limit=20)

    assert results[0].title == "PT::Wheat Field with Cypresses"


async def test_search_leaves_non_translatable_summary_fields_untouched():
    original = _summary()
    provider = FakeProvider("met", [original], {})
    translating = TranslatingProvider(provider, FakeTranslator())

    result = (await translating.search("wheat", limit=20))[0]

    assert result.id == original.id
    assert result.provider_id == original.provider_id
    assert result.date == original.date
    assert result.thumbnail_url == original.thumbnail_url
    assert result.height_cm == original.height_cm
    assert result.width_cm == original.width_cm


async def test_get_item_translates_title_description_medium_culture():
    original = _full_artwork().model_copy(update={"medium": "Oil on canvas mounted on board"})
    provider = FakeProvider("met", [], {original.id: original})
    translating = TranslatingProvider(provider, FakeTranslator())

    result = await translating.get_item(original.id)

    assert result is not None
    assert result.title == f"PT::{original.title}"
    assert result.description == f"PT::{original.description}"
    assert result.medium == f"PT::{original.medium}"
    assert result.culture == f"PT::{original.culture}"


async def test_medium_glossary_applies_only_to_the_medium_field():
    label = "  Oil on   CANVAS "
    original = _full_artwork().model_copy(update={"title": label, "medium": label})
    provider = FakeProvider("met", [], {original.id: original})
    translator = FakeTranslator()
    translating = TranslatingProvider(provider, translator)

    result = await translating.get_item(original.id)

    assert result is not None
    assert result.medium == "óleo sobre tela"
    assert result.title == f"PT::{label}"
    assert translator.calls.count(label) == 1
    assert original.medium == label


async def test_get_item_leaves_non_translatable_artwork_fields_untouched():
    original = _full_artwork()
    provider = FakeProvider("met", [], {original.id: original})
    translating = TranslatingProvider(provider, FakeTranslator())

    result = await translating.get_item(original.id)

    assert result is not None
    assert result.id == original.id
    assert result.provider_id == original.provider_id
    assert result.date == original.date
    assert result.thumbnail_url == original.thumbnail_url
    assert result.height_cm == original.height_cm
    assert result.width_cm == original.width_cm
    assert result.department == original.department
    assert result.image_url == original.image_url
    assert result.image_zoom_url == original.image_zoom_url
    assert result.source_url == original.source_url


async def test_get_item_preserves_none_for_missing_translatable_fields():
    original = _artwork_with_missing_fields()
    provider = FakeProvider("met", [], {original.id: original})
    translator = FakeTranslator()
    translating = TranslatingProvider(provider, translator)

    result = await translating.get_item(original.id)

    assert result is not None
    assert result.description is None
    assert result.medium is None
    assert result.culture is None
    assert translator.calls == ["Untitled"]


async def test_get_item_returns_none_when_wrapped_provider_returns_none():
    provider = FakeProvider("met", [], {})
    translating = TranslatingProvider(provider, FakeTranslator())

    result = await translating.get_item("does-not-exist")

    assert result is None


async def test_search_preserves_result_count_and_order():
    first = _summary()
    second = ArtworkSummary(
        id="met:2",
        provider_id="met",
        title="Second",
        date=None,
        thumbnail_url=None,
        height_cm=None,
        width_cm=None,
    )
    provider = FakeProvider("met", [first, second], {})
    translating = TranslatingProvider(provider, FakeTranslator())

    results = await translating.search("query", limit=20)

    assert [r.id for r in results] == [first.id, second.id]


async def test_search_translates_each_summary_independently():
    first = ArtworkSummary(
        id="met:1",
        provider_id="met",
        title="First",
        date=None,
        thumbnail_url=None,
        height_cm=None,
        width_cm=None,
    )
    second = ArtworkSummary(
        id="met:2",
        provider_id="met",
        title="Second",
        date=None,
        thumbnail_url=None,
        height_cm=None,
        width_cm=None,
    )
    provider = FakeProvider("met", [first, second], {})
    translating = TranslatingProvider(provider, FakeTranslator())

    results = await translating.search("query", limit=20)

    assert [r.title for r in results] == ["PT::First", "PT::Second"]


async def test_search_only_translates_title_even_for_full_artwork_results():
    # Met/Rijksmuseum's search() returns full Artwork objects (no lightweight summary
    # endpoint exists) — search() must still only translate "title", since that's all
    # ArtworkSummary (its contractual return type) ever exposes.
    original = _full_artwork()
    translator = FakeTranslator()
    provider = FakeProvider("met", [original], {})
    translating = TranslatingProvider(provider, translator)

    results = await translating.search("wheat", limit=20)

    assert results[0].title == f"PT::{original.title}"
    assert results[0].description == original.description  # untouched, not translated
    assert results[0].medium == original.medium
    assert results[0].culture == original.culture
    assert translator.calls == [original.title]  # never called for the other fields


class _QuerySensitiveProvider:
    """Test double whose search() only returns results for exact query strings —
    used to verify TranslatingProvider's query translation."""

    def __init__(self, provider_id: str, results_by_query: dict[str, list[ArtworkSummary]]) -> None:
        self.provider_id = provider_id
        self._results_by_query = results_by_query
        self.search_calls: list[str] = []

    async def search(self, query: str, limit: int = 20) -> list[ArtworkSummary]:
        self.search_calls.append(query)
        return self._results_by_query.get(query, [])

    async def get_item(self, external_id: str) -> Artwork | None:
        raise NotImplementedError


class _MappingTranslator:
    """Test double that translates exact strings via a lookup table, for testing
    query translation (unlike FakeTranslator's fixed prefix)."""

    def __init__(self, mapping: dict[str, str]) -> None:
        self._mapping = mapping

    async def translate(self, text: str) -> str:
        return self._mapping.get(text, text)


def _summary_with_id(external_id: str) -> ArtworkSummary:
    return _summary().model_copy(update={"id": f"met:{external_id}"})


async def test_search_uses_translated_query_even_when_original_has_results():
    # Fuzzy-matching providers return unrelated works for a Portuguese word instead
    # of nothing, so translation can't wait for an empty result.
    relevant = _summary_with_id("1")
    unrelated = _summary_with_id("2")
    provider = _QuerySensitiveProvider("met", {"sunflowers": [relevant], "girassóis": [unrelated]})
    query_translator = _MappingTranslator({"girassóis": "sunflowers"})
    translating = TranslatingProvider(provider, FakeTranslator(), query_translator)

    results = await translating.search("girassóis", limit=1)

    assert provider.search_calls == ["sunflowers"]
    assert [r.id for r in results] == ["met:1"]


async def test_search_tops_up_short_translated_result_with_original_query():
    first = _summary_with_id("1")
    second = _summary_with_id("2")
    provider = _QuerySensitiveProvider("met", {"sunflowers": [first], "girassóis": [first, second]})
    query_translator = _MappingTranslator({"girassóis": "sunflowers"})
    translating = TranslatingProvider(provider, FakeTranslator(), query_translator)

    results = await translating.search("girassóis", limit=20)

    assert provider.search_calls == ["sunflowers", "girassóis"]
    assert [r.id for r in results] == ["met:1", "met:2"]  # translated first, no duplicates


async def test_search_top_up_never_exceeds_limit():
    provider = _QuerySensitiveProvider(
        "met",
        {
            "sunflowers": [_summary_with_id("1")],
            "girassóis": [_summary_with_id("2"), _summary_with_id("3")],
        },
    )
    query_translator = _MappingTranslator({"girassóis": "sunflowers"})
    translating = TranslatingProvider(provider, FakeTranslator(), query_translator)

    results = await translating.search("girassóis", limit=2)

    assert [r.id for r in results] == ["met:1", "met:2"]


async def test_search_runs_once_when_translation_leaves_query_unchanged():
    # English text and proper nouns come back from pt→en unchanged (apart from case).
    provider = _QuerySensitiveProvider("met", {})
    query_translator = _MappingTranslator({"van gogh": "Van Gogh"})
    translating = TranslatingProvider(provider, FakeTranslator(), query_translator)

    await translating.search("van gogh", limit=20)

    assert provider.search_calls == ["van gogh"]


async def test_search_uses_glossary_for_terms_the_model_mistranslates():
    provider = _QuerySensitiveProvider("met", {"still life": [_summary()]})
    query_translator = _MappingTranslator({"natureza morta": "dead nature"})
    translating = TranslatingProvider(provider, FakeTranslator(), query_translator)

    results = await translating.search("  Natureza   Morta ", limit=1)

    assert provider.search_calls == ["still life"]
    assert len(results) == 1


async def test_search_does_not_translate_without_query_translator():
    provider = _QuerySensitiveProvider("met", {})
    translating = TranslatingProvider(provider, FakeTranslator())  # no query_translator

    results = await translating.search("natureza morta", limit=20)

    assert results == []
    assert provider.search_calls == ["natureza morta"]


class _FailingQueryTranslator:
    """Test double whose translate() always raises — for testing that a flaky
    query-translation call degrades to searching as typed instead of a 500."""

    async def translate(self, text: str) -> str:
        raise RuntimeError("backend unavailable")


async def test_search_query_translation_failure_falls_back_to_original_query(caplog):
    provider = _QuerySensitiveProvider("met", {"girassóis": [_summary()]})
    translating = TranslatingProvider(provider, FakeTranslator(), _FailingQueryTranslator())

    with caplog.at_level("WARNING"):
        results = await translating.search("girassóis", limit=20)

    assert len(results) == 1  # not a 500 — searched as typed instead
    assert provider.search_calls == ["girassóis"]
    assert "Query translation failed" in caplog.text


async def test_browse_translates_titles_and_forwards_limit_and_offset():
    first = ArtworkSummary(
        id="met:1",
        provider_id="met",
        title="First",
        date=None,
        thumbnail_url=None,
        height_cm=None,
        width_cm=None,
    )
    second = ArtworkSummary(
        id="met:2",
        provider_id="met",
        title="Second",
        date=None,
        thumbnail_url=None,
        height_cm=None,
        width_cm=None,
    )
    provider = FakeProvider("met", [first, second], {})
    translating = TranslatingProvider(provider, FakeTranslator())

    results = await translating.browse(limit=1, offset=1)

    assert [r.title for r in results] == ["PT::Second"]


async def test_provider_id_delegates_to_wrapped_provider():
    provider = FakeProvider("met", [], {})
    translating = TranslatingProvider(provider, FakeTranslator())

    assert translating.provider_id == provider.provider_id


async def test_translating_provider_satisfies_museum_provider_protocol():
    provider = FakeProvider("met", [], {})
    translating = TranslatingProvider(provider, FakeTranslator())

    assert isinstance(translating, MuseumProvider)


async def test_translate_failure_falls_back_to_original_text(caplog):
    class FailingTranslator:
        async def translate(self, text: str) -> str:
            raise RuntimeError("backend unavailable")

    original = _full_artwork()
    provider = FakeProvider("met", [], {original.id: original})
    translating = TranslatingProvider(provider, FailingTranslator())

    with caplog.at_level("WARNING"):
        result = await translating.get_item(original.id)

    assert result is not None
    assert result.title == original.title  # untranslated, not a 500
    assert result.description == original.description
    assert "Translation failed" in caplog.text


async def test_double_wrapping_composes():
    original = _full_artwork()
    provider = FakeProvider("met", [], {original.id: original})
    inner = TranslatingProvider(provider, FakeTranslator(prefix="INNER::"))
    outer = TranslatingProvider(inner, FakeTranslator(prefix="OUTER::"))

    assert isinstance(outer, MuseumProvider)

    result = await outer.get_item(original.id)

    assert result is not None
    assert result.title == f"OUTER::INNER::{original.title}"


async def test_title_glossary_replaces_whole_title_without_calling_translator():
    summary = _summary().model_copy(update={"title": "  Still   LIFE "})
    translator = FakeTranslator()
    translating = TranslatingProvider(FakeProvider("met", summaries=[summary]), translator)

    results = await translating.search("anything", limit=20)

    assert results[0].title == "Natureza-morta"
    assert translator.calls == []


async def test_title_phrase_fixes_apply_to_title_only():
    artwork = _full_artwork().model_copy(
        update={"title": "Still Life with Fish", "description": "Still life with fish."}
    )
    translator = _MappingTranslator(
        {
            "Still Life with Fish": "Ainda Vida com Peixe",
            "Still life with fish.": "Ainda vida com peixe.",
        }
    )
    translating = TranslatingProvider(FakeProvider("met", items={"x": artwork}), translator)

    result = await translating.get_item("x")

    assert result is not None
    assert result.title == "Natureza-morta com Peixe"
    assert result.description == "Ainda vida com peixe."  # description is untouched
