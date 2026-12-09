# ABOUTME: Classifies an analyst query as prose or a raw log/console string so
# ABOUTME: retrieval can be tuned per type (DR-1), not only in aggregate.
import re

PROSE = "prose"
RAW_STRING = "raw_string"

# A base64-ish or otherwise opaque token (encoded command blobs, hashes).
_OPAQUE_TOKEN = re.compile(r"[A-Za-z0-9+/]{16,}={0,2}")
# A command-line style flag, e.g. "-enc", "--hidden".
_CLI_FLAG = re.compile(r"(?:^|\s)-{1,2}[A-Za-z]")
_SENTENCE_END = (".", "?", "!")
_SHORT_FRAGMENT_MAX_WORDS = 5


def classify_query_type(query: str) -> str:
    """Prose vs. raw string.

    Prose: a described behaviour or a question — full sentences, usually
    punctuated, several words long. Raw string: something pasted from a log or
    console — a registry/file path, an encoded command line, or a terse log
    fragment with no sentence structure. These respond to different retrieval
    weightings, so the assistant measures and tunes them separately.
    """
    text = query.strip()
    if not text:
        return PROSE

    # A trailing sentence terminator is a strong signal of described prose.
    if text.endswith(_SENTENCE_END):
        return PROSE

    # Paths (registry keys, file paths) are raw strings.
    if "\\" in text or "/" in text:
        return RAW_STRING

    # Encoded blobs or command-line flags are raw console output.
    if _CLI_FLAG.search(text) or _OPAQUE_TOKEN.search(text):
        return RAW_STRING

    # Otherwise fall back to length: a terse fragment is a raw log line, a
    # longer run of words is a prose description even without punctuation.
    if len(text.split()) <= _SHORT_FRAGMENT_MAX_WORDS:
        return RAW_STRING
    return PROSE
