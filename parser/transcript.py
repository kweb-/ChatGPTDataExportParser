"""
transcript.py
Reconstructs the active conversation branch from a ChatGPT mapping tree
and produces a clean prose-style Markdown transcript.

Active branch: walk backwards from current_node to root via parent
pointers, then reverse for chronological order.

Cleaning rules (per parseRules.md):
- system messages: keep only if non-empty content
- tool messages: strip entirely
- empty assistant placeholder nodes: strip
- Normalize whitespace
- Strip HTML tags and decode HTML entities
- Bold role labels: **User:**, **Assistant:**, **System:**
"""

import html
import re
from datetime import datetime
from typing import Dict, List, Optional


# ---------------------------------------------------------------------------
# Timestamp formatting
# ---------------------------------------------------------------------------

def format_timestamp(unix_ts: Optional[float]) -> str:
    """Format a Unix timestamp float as YYYY-MM-DD HH:MM:SS."""
    if not unix_ts:
        return "Unknown"
    return datetime.fromtimestamp(unix_ts).strftime("%Y-%m-%d %H:%M:%S")


# ---------------------------------------------------------------------------
# Active branch reconstruction
# ---------------------------------------------------------------------------

def get_active_path(mapping: Dict, current_node: str) -> List[str]:
    """
    Walk from current_node back to the root via parent pointers,
    then reverse to produce chronological (root-first) order.
    Cycle detection prevents infinite loops on malformed data.
    """
    path = []
    node_id = current_node
    visited: set = set()

    while node_id:
        if node_id in visited:
            break
        visited.add(node_id)
        node = mapping.get(node_id)
        if not node:
            break
        path.append(node_id)
        node_id = node.get("parent")

    return list(reversed(path))


# ---------------------------------------------------------------------------
# Text extraction and cleaning
# ---------------------------------------------------------------------------

def extract_text_from_parts(parts: list) -> str:
    """
    Extract plain text from message content parts.
    Parts may be strings or dicts (for images, code, etc.).
    Only string parts and text-typed dict parts are included.
    """
    segments = []
    for part in parts:
        if isinstance(part, str):
            segments.append(part)
        elif isinstance(part, dict):
            # Some parts are typed objects; extract text where available
            if part.get("content_type") == "text":
                segments.append(part.get("text", ""))
            # Other part types (images, tether, etc.) are silently skipped
    return "".join(segments)


def clean_text(text: str) -> str:
    """
    Clean raw message text:
    1. Decode HTML entities (e.g. &amp; -> &)
    2. Strip HTML tags
    3. Strip ChatGPT citation artifacts (e.g. citeturn4search1turn4search3)
    4. Normalize whitespace (collapse 3+ newlines to 2)
    5. Strip leading/trailing whitespace
    """
    text = html.unescape(text)
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"cite\w+", "", text)
    text = re.sub(r"\ue200[\s\S]*?\ue201", "", text)  # strip full citation blocks
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


# ---------------------------------------------------------------------------
# Role label mapping
# ---------------------------------------------------------------------------

ROLE_LABELS = {
    "user": "**User:**",
    "assistant": "**Assistant:**",
    "system": "**System:**",
}


# ---------------------------------------------------------------------------
# Transcript builder
# ---------------------------------------------------------------------------

def build_transcript(mapping: Dict, current_node: str) -> str:
    """
    Reconstruct the active branch transcript as clean prose-style Markdown.

    Returns a string of alternating role-labelled message blocks separated
    by blank lines, e.g.:

        **User:**
        How do I do X?

        **Assistant:**
        Here is how you do X...
    """
    path = get_active_path(mapping, current_node)
    blocks: List[str] = []

    for node_id in path:
        node = mapping.get(node_id)
        if not node:
            continue

        message = node.get("message")
        if not message:
            continue

        role = message.get("author", {}).get("role", "")

        # Strip tool messages entirely
        if role == "tool":
            continue

        # Only handle known roles
        if role not in ROLE_LABELS:
            continue

        content = message.get("content", {})
        content_type = content.get("content_type", "")
        parts = content.get("parts", [])

        # Only process text-type content
        if content_type != "text":
            continue

        raw_text = extract_text_from_parts(parts)
        text = clean_text(raw_text)

        # Skip empty nodes (placeholders and empty system messages)
        if not text:
            continue

        label = ROLE_LABELS[role]
        blocks.append(f"{label}\n{text}")

    return "\n\n".join(blocks)
