import asyncio
import logging
from typing import TypeVar

from martevi.providers._internal.concurrency import gather_ordered
from martevi.providers._internal.titles import (
    TITLE_TRANSLATIONS,
    fix_translated_title,
    normalized,
)
from martevi.providers.base import MuseumProvider
from martevi.schema import Artwork, ArtworkSummary
from martevi.translation.base import Translator

logger = logging.getLogger(__name__)

TRANSLATABLE_FIELDS: tuple[str, ...] = ("title", "description", "medium", "culture")

# Exact medium labels keep art terminology consistent without changing titles
# or matching parts of longer labels whose additional details must be preserved.
MEDIUM_TRANSLATIONS = {
    "cast in bronze": "fundido em bronze",
    "etching": "água-forte",
    "graphite on paper": "grafite sobre papel",
    "ink on paper": "tinta sobre papel",
    "oil on canvas": "óleo sobre tela",
    "oil on panel": "óleo sobre painel",
    "watercolor on paper": "aquarela sobre papel",
    "watercolour on paper": "aquarela sobre papel",
    "woodcut": "xilogravura",
}

# Exact pt→en search terms the pt→en model gets wrong in ways that break a museum
# search (e.g. "natureza morta" -> "dead nature" instead of "still life").
QUERY_TRANSLATIONS = {
    "água-forte": "etching",
    "bordado": "embroidery",
    "cena de gênero": "genre scene",
    "madona": "madonna",
    "natureza morta": "still life",
    "natureza-morta": "still life",
    "naturezas mortas": "still life",
    "nu": "nude",
    "nu feminino": "female nude",
    "santa ceia": "last supper",
    "virgem e o menino": "virgin and child",
    "xilogravura": "woodcut",
}

T = TypeVar("T", bound=ArtworkSummary)


def _normalized(text: str) -> str:
    return " ".join(text.casefold().split())


class TranslatingProvider:
    """Decorates a MuseumProvider, translating only allowlisted free-text fields (GoF Decorator)."""

    def __init__(
        self,
        provider: MuseumProvider,
        translator: Translator,
        query_translator: Translator | None = None,
    ) -> None:
        self._provider = provider
        self._translator = translator
        # Optional reverse-direction (target->source) translator for search queries —
        # see search(). None means query translation is disabled, matching every
        # existing two-arg construction of this class.
        self._query_translator = query_translator
        self.provider_id = provider.provider_id

    async def search(self, query: str, limit: int = 20) -> list[ArtworkSummary]:
        # Every query goes through pt→en first. English text and proper nouns come
        # back unchanged ("Van Gogh", "teapot"), so those still cost one search as
        # typed. A query that does change is searched translated first: providers
        # with fuzzy matching (AIC, Met) return unrelated works for Portuguese words
        # rather than nothing, so waiting for an empty result before translating
        # rarely triggered. The query as typed only tops up a short translated
        # result — sequentially, not concurrently, because Met and Rijksmuseum
        # spend one request per result and Met blocks clients that send too many.
        translated_query = await self._translate_query(query)
        if _normalized(translated_query) == _normalized(query):
            summaries = await self._provider.search(query, limit)
        else:
            summaries = await self._provider.search(translated_query, limit)
            if len(summaries) < limit:
                seen = {summary.id for summary in summaries}
                extra = await self._provider.search(query, limit)
                summaries += [summary for summary in extra if summary.id not in seen]
                summaries = summaries[:limit]
        # Only "title" ever reaches the frontend from search() (ArtworkSummary has no
        # description/medium/culture) — a couple of adapters (Met, Rijksmuseum) return
        # full Artwork objects internally since they have no lightweight summary
        # endpoint of their own, which would otherwise translate 3 fields per result
        # nobody's going to see. Given MyMemory's real-world 5 req/s cap, that's not
        # free — restrict to what search results actually use.
        return await gather_ordered(
            (self._translate(summary, fields=("title",)) for summary in summaries),
            max_concurrency=10,
        )

    async def _translate_query(self, query: str) -> str:
        if self._query_translator is None:
            return query
        term = QUERY_TRANSLATIONS.get(_normalized(query))
        if term is not None:
            return term
        try:
            return await self._query_translator.translate(query)
        except Exception as exc:
            # Same reasoning as _translate_field below: the translation backend is
            # an unofficial, no-SLA dependency — one flaky call must not 500 the
            # whole search. Search with the query as typed instead.
            logger.warning(
                "Query translation failed for %r (provider=%r): %s: %s; using original query.",
                query,
                self.provider_id,
                type(exc).__name__,
                exc,
            )
            return query

    async def browse(self, limit: int = 20, offset: int = 0) -> list[ArtworkSummary]:
        summaries = await self._provider.browse(limit, offset)
        return await gather_ordered(
            (self._translate(summary, fields=("title",)) for summary in summaries),
            max_concurrency=10,
        )

    async def get_item(self, external_id: str) -> Artwork | None:
        artwork = await self._provider.get_item(external_id)
        if artwork is None:
            return None
        return await self._translate(artwork)

    async def _translate(self, model: T, fields: tuple[str, ...] = TRANSLATABLE_FIELDS) -> T:
        applicable = [field for field in fields if field in type(model).model_fields]
        updates = dict(
            await asyncio.gather(*(self._translate_field(model, field) for field in applicable))
        )
        return model.model_copy(update=updates)

    async def _translate_field(self, model: T, field: str) -> tuple[str, str | None]:
        value = getattr(model, field)
        if value is None:
            return field, None
        if field == "medium":
            term = MEDIUM_TRANSLATIONS.get(_normalized(value))
            if term is not None:
                return field, term
        if field == "title":
            term = TITLE_TRANSLATIONS.get(normalized(value))
            if term is not None:
                return field, term
        try:
            translated = await self._translator.translate(value)
            if field == "title":
                translated = fix_translated_title(value, translated)
            return field, translated
        except Exception as exc:
            # The translation backend is an unofficial, no-SLA dependency (see
            # CHANGELOG.md) — one flaky call must not 500 the whole request. Fall
            # back to the original, untranslated text instead.
            logger.warning(
                "Translation failed for field %r on %r (provider=%r): %s: %s; using original text.",
                field,
                model.id,
                self.provider_id,
                type(exc).__name__,
                exc,
            )
            return field, value
