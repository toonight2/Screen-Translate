import html
import re

import requests

from config import LANG_CODES

_CACHE = {}
_SEPARATOR = " ||| "
_MAX_CHARS = 450
_TIMEOUT = 10
_SPLIT = re.compile(r"\s*\|\|\|\s*")


def detect_language(text: str) -> str:
    cyrillic = sum("\u0400" <= char <= "\u04ff" for char in text)
    latin = sum(("A" <= char <= "Z") or ("a" <= char <= "z") for char in text)
    return "uk" if cyrillic >= latin else "en"


def _chunks(texts: list[str]):
    group = []
    size = 0
    for text in texts:
        addition = len(text) + len(_SEPARATOR)
        if group and size + addition > _MAX_CHARS:
            yield group
            group = []
            size = 0
        group.append(text)
        size += addition
    if group:
        yield group


def _request_mymemory(text: str, source: str, destination: str) -> str:
    response = requests.get(
        "https://api.mymemory.translated.net/get",
        params={"q": text, "langpair": f"{source}|{destination}"},
        timeout=_TIMEOUT,
    )
    response.raise_for_status()
    value = response.json().get("responseData", {}).get("translatedText")
    if not value:
        raise ValueError("empty translation")
    return html.unescape(value)


def _request_google(text: str, source: str, destination: str) -> str:
    response = requests.get(
        "https://translate.googleapis.com/translate_a/single",
        params={
            "client": "gtx",
            "sl": source,
            "tl": destination,
            "dt": "t",
            "q": text,
        },
        timeout=_TIMEOUT,
    )
    response.raise_for_status()
    data = response.json()
    return "".join(part[0] for part in data[0])


def _translate_batch(texts: list[str], source: str, destination: str) -> list[str]:
    result = []
    for chunk in _chunks(texts):
        joined = _SEPARATOR.join(chunk)
        try:
            translated = _request_mymemory(
                joined, LANG_CODES[source], LANG_CODES[destination]
            )
        except Exception:
            try:
                translated = _request_google(joined, source, destination)
            except Exception:
                translated = joined
        parts = _SPLIT.split(translated)
        if len(parts) != len(chunk):
            parts = list(chunk)
        result.extend(value.strip() for value in parts)
    return result


def translate_texts(texts: list[str], target: str = "auto") -> tuple[list[str], str]:
    if not texts:
        return [], target
    jobs = []
    for text in texts:
        if target == "auto":
            source = "uk" if detect_language(text) == "uk" else "en"
            destination = "en" if source == "uk" else "uk"
        else:
            destination = target
            source = "en" if destination == "uk" else "uk"
        jobs.append((text, source, destination))

    pending = {}
    for text, source, destination in jobs:
        key = (source, destination, text)
        if key not in _CACHE:
            pending.setdefault((source, destination), []).append((key, text))
    for (source, destination), items in pending.items():
        translated = _translate_batch([text for _, text in items], source, destination)
        for (key, _), value in zip(items, translated):
            _CACHE[key] = value

    return [
        _CACHE[(source, destination, text)] for text, source, destination in jobs
    ], target
