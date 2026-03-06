"""
slugify.py
Filename-safe slug generation from conversation titles.
"""

import re
import unicodedata


def slugify(value: str) -> str:
    """
    Convert a string to a filename-safe slug.
    - Unicode-normalized to ASCII
    - Lowercased
    - Non-alphanumeric characters replaced with hyphens
    - Leading/trailing hyphens stripped
    """
    value = unicodedata.normalize("NFKD", value)
    value = value.encode("ascii", "ignore").decode("ascii")
    value = value.lower()
    value = re.sub(r"[^\w\s-]", "", value)
    value = re.sub(r"[-\s]+", "-", value)
    return value.strip("-")
