import json
import logging
from urllib.error import HTTPError
from urllib.parse import quote
from urllib.request import Request, urlopen

from backend.db.pronunciations import PronunciationKey, find_pronunciations, insert_pronunciations

logger = logging.getLogger(__name__)
DICTIONARY_URL = "https://api.opendictionary.dev/api/v3/entries/en"
# Оставляем запас до предельного размера записи в индексе PostgreSQL.
MAX_TERM_BYTES = 2048


def _lookup_ipa(term: str) -> str | None:
    """Получить IPA из данных Wiktionary (CC BY-SA 4.0) через Open Dictionary API."""
    request = Request(f"{DICTIONARY_URL}/{quote(term, safe='')}", headers={"User-Agent": "Word Click"})
    try:
        with urlopen(request, timeout=3) as response:
            data = json.load(response)
    except HTTPError as error:
        if error.code == 404:
            return None
        raise

    entries = data["entries"]
    if not isinstance(entries, list):
        raise ValueError("Invalid dictionary entries")

    fallback = None
    for entry in entries:
        for pronunciation in entry.get("pronunciations", []):
            ipa = pronunciation.get("ipa")
            if not isinstance(ipa, str):
                continue
            ipa = ipa.strip().strip("/[]").strip()
            if not ipa:
                continue
            if "US" in pronunciation.get("accents", []):
                return ipa
            if fallback is None:
                fallback = ipa
    return fallback


def get_pronunciations(keys: set[PronunciationKey]) -> dict[PronunciationKey, str | None]:
    """Получить английские транскрипции из PostgreSQL или словаря."""
    lookup_keys = {}
    for language, term in keys:
        if language.partition("-")[0] != "en":
            continue
        normalized_term = " ".join(term.lower().replace("’", "'").split())
        if not normalized_term or normalized_term in (".", "..") or len(normalized_term.encode("utf-8")) > MAX_TERM_BYTES:
            continue
        lookup_keys[language, term] = ("en", normalized_term)

    unique_keys = set(lookup_keys.values())
    cached = find_pronunciations(unique_keys)
    fetched = {}
    for key in sorted(unique_keys - cached.keys()):
        try:
            fetched[key] = _lookup_ipa(key[1])
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
            logger.warning("Dictionary pronunciation lookup failed (%s)", type(error).__name__)
            break
    insert_pronunciations(fetched)
    pronunciations = cached | fetched
    return {key: pronunciations.get(lookup_key) for key, lookup_key in lookup_keys.items()}
