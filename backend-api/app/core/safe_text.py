"""Small Unicode boundary for experimental agent text, not a privacy filter."""


def ensure_safe_unicode(value: str) -> str:
    """Reject invalid scalar values, hidden bidi controls and unsafe control characters.

    Tabs, newlines, joiners and normal multilingual text remain allowed. This is
    not redaction, prompt-injection prevention, content moderation or authorization.
    """
    for char in value:
        code = ord(char)
        if (0xD800 <= code <= 0xDFFF
                or (code < 0x20 and char not in "\n\t")
                or 0x7F <= code <= 0x9F
                or code in (0x061C, 0x200E, 0x200F)
                or 0x202A <= code <= 0x202E
                or 0x2066 <= code <= 0x2069):
            raise ValueError("Unsupported text")
    return value
