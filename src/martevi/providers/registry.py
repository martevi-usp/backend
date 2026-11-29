import os

import httpx

from martevi.providers.adapters import (
    AicProvider,
    ClevelandProvider,
    HarvardProvider,
    MetProvider,
    RijksmuseumProvider,
    SmithsonianProvider,
    VamProvider,
)
from martevi.providers.base import MuseumProvider
from martevi.providers.translating import TranslatingProvider
from martevi.translation import ArgosTranslator


def build_registry(client: httpx.AsyncClient) -> dict[str, MuseumProvider]:
    translator = ArgosTranslator("en", "pb", fallback_target="pt")
    query_translator = ArgosTranslator("pt", "en")  # inbound queries
    # Harvard rejects every request without a key (401), so without one it would
    # only add a guaranteed failure to each cross-museum search.
    harvard_api_key = os.environ.get("HARVARD_API_KEY", "").strip()
    adapters: list[MuseumProvider] = [
        MetProvider(client),
        AicProvider(client),
        ClevelandProvider(client),
        *([HarvardProvider(client, api_key=harvard_api_key)] if harvard_api_key else []),
        RijksmuseumProvider(client),
        SmithsonianProvider(client, api_key=os.environ.get("SMITHSONIAN_API_KEY") or "DEMO_KEY"),
        VamProvider(client),
    ]
    return {
        adapter.provider_id: TranslatingProvider(adapter, translator, query_translator)
        for adapter in adapters
    }
