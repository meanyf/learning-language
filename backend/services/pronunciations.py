import logging
import re
import shutil
import subprocess

from backend.db.pronunciations import PronunciationKey, find_pronunciations, insert_pronunciations

logger = logging.getLogger(__name__)
LANGUAGE_CODE = re.compile(r"[a-z]{2,3}(?:-[a-z0-9]{2,8}){0,3}")
# Оставляем запас до предельного размера записи в индексе PostgreSQL.
MAX_TERM_BYTES = 2048


def _generate_ipa(executable: str, language: str, term: str) -> str | None:
    voice = "en-us" if language == "en" else language
    try:
        result = subprocess.run(
            [executable, "-q", "--ipa", "-v", voice, "--stdin"],
            input=f"{term}\n",
            capture_output=True,
            encoding="utf-8",
            check=True,
            timeout=3,
        )
    except (OSError, UnicodeError, subprocess.SubprocessError) as error:
        logger.warning("eSpeak NG transcription failed for %s (%s)", language, type(error).__name__)
        return None
    return result.stdout.strip() or None


def get_pronunciations(keys: set[PronunciationKey]) -> dict[PronunciationKey, str]:
    """Взять транскрипции из PostgreSQL и заполнить пропуски через eSpeak NG."""
    eligible_keys = {
        (language, term) for language, term in keys
        if language != "und" and LANGUAGE_CODE.fullmatch(language)
        and term and len(term.encode("utf-8")) <= MAX_TERM_BYTES
    }
    cached = find_pronunciations(eligible_keys)
    missing = eligible_keys - cached.keys()
    if not missing:
        return cached

    executable = shutil.which("espeak-ng")
    if not executable:
        logger.warning("eSpeak NG is not installed")
        return cached

    generated = {}
    for language, term in missing:
        ipa = _generate_ipa(executable, language, term)
        if ipa:
            generated[language, term] = ipa
    insert_pronunciations(generated)
    return cached | generated
