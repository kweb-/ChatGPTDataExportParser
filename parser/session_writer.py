"""
session_writer.py
Writes individual session Markdown files.

Output format (per parseRules.md):
- Metadata table (ID, Title, Project, Created, Updated)
- Horizontal rule
- Prose-style transcript (role-labelled blocks)

Filename:
- Slugified title
- Collision: append first 8 chars of conversation ID
- Written to <output_root>/<ProjectName>/<slug>.md
- Unassigned sessions go to <output_root>/Unassigned/<slug>.md
"""

import os
from typing import Dict, Optional

from slugify import slugify
from transcript import build_transcript, format_timestamp


# ---------------------------------------------------------------------------
# Slug registry helpers
# ---------------------------------------------------------------------------

def _resolve_slug(title: str, conv_id: str, slug_registry: Dict[str, str]) -> str:
    """
    Generate a unique slug for a session filename.
    If the base slug already belongs to a different conversation, append
    the first 8 characters of the conversation ID to disambiguate.
    """
    base_slug = slugify(title) or conv_id[:8]

    if base_slug in slug_registry:
        if slug_registry[base_slug] != conv_id:
            # Collision with a different conversation
            return f"{base_slug}-{conv_id[:8]}"
        # Same conversation seen again (re-run): reuse slug
        return base_slug

    # Register and return
    slug_registry[base_slug] = conv_id
    return base_slug


# ---------------------------------------------------------------------------
# Markdown content builder
# ---------------------------------------------------------------------------

def build_session_markdown(
    conversation: Dict,
    project_name: Optional[str],
) -> str:
    """
    Build the full Markdown content for a session file:

        | Field   | Value |
        |---------|-------|
        | ID      | ...   |
        ...

        ---

        **User:**
        ...

        **Assistant:**
        ...
    """
    title = conversation.get("title", "Untitled")
    conv_id = conversation.get("id", "")
    created = format_timestamp(conversation.get("create_time"))
    updated = format_timestamp(conversation.get("update_time"))
    project_display = project_name if project_name else "None"

    mapping = conversation.get("mapping", {})
    current_node = conversation.get("current_node", "")

    transcript = build_transcript(mapping, current_node)

    metadata = (
        f"| Field   | Value |\n"
        f"|---------|-------|\n"
        f"| ID      | {conv_id} |\n"
        f"| Title   | {title} |\n"
        f"| Project | {project_display} |\n"
        f"| Created | {created} |\n"
        f"| Updated | {updated} |\n"
    )

    return f"{metadata}\n---\n\n{transcript}\n"


# ---------------------------------------------------------------------------
# File path resolution
# ---------------------------------------------------------------------------

def resolve_output_path(
    conversation: Dict,
    project_name: Optional[str],
    output_root: str,
    slug_registry: Dict[str, str],
) -> str:
    """
    Determine and return the absolute output path for a session file.
    Creates the project subdirectory if it does not exist.
    """
    title = conversation.get("title", "Untitled")
    conv_id = conversation.get("id", "")

    slug = _resolve_slug(title, conv_id, slug_registry)
    subdir = project_name if project_name else "Unassigned"

    dir_path = os.path.join(output_root, subdir)
    os.makedirs(dir_path, exist_ok=True)

    return os.path.join(dir_path, f"{slug}.md")


# ---------------------------------------------------------------------------
# Public write function
# ---------------------------------------------------------------------------

def write_session(
    conversation: Dict,
    project_name: Optional[str],
    output_root: str,
    slug_registry: Dict[str, str],
) -> str:
    """
    Write a session Markdown file to disk.
    Returns the path relative to output_root (used in ProjectMembership.md).
    """
    abs_path = resolve_output_path(
        conversation, project_name, output_root, slug_registry
    )
    content = build_session_markdown(conversation, project_name)

    with open(abs_path, "w", encoding="utf-8") as f:
        f.write(content)

    return os.path.relpath(abs_path, output_root)
