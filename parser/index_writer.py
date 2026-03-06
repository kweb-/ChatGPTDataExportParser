"""
index_writer.py
Writes ProjectMembership.md — a Markdown index that groups all session
files by project, sorted by update_time descending (most recent first).

Format (per parseRules.md):
- One ## header per project
- Bulleted list of sessions under each header
- Session line: YYYY-MM-DD HH:MM:SS | Title | conv_id | rel_path
- ## Unassigned section last for sessions with no project mapping
- Projects with no sessions are omitted
"""

import os
from typing import Dict, List, Optional, Tuple

from transcript import format_timestamp

# Type alias for a session record tuple
# (title, project_name, conv_id, rel_path, update_time)
SessionRecord = Tuple[str, Optional[str], str, str, float]


def write_project_membership(
    sessions: List[SessionRecord],
    output_root: str,
) -> None:
    """
    Write ProjectMembership.md to output_root.

    Args:
        sessions: List of (title, project_name, conv_id, rel_path, update_time)
        output_root: Directory where ProjectMembership.md is written
    """
    # Group sessions by project; use sentinel for Unassigned
    UNASSIGNED = "__Unassigned__"
    groups: Dict[str, List] = {}

    for title, project, conv_id, rel_path, update_time in sessions:
        key = project if project else UNASSIGNED
        groups.setdefault(key, []).append((update_time, title, conv_id, rel_path))

    # Sort each group by update_time descending
    for key in groups:
        groups[key].sort(key=lambda x: x[0], reverse=True)

    # Projects sorted alphabetically; Unassigned always last
    project_keys = sorted(k for k in groups if k != UNASSIGNED)
    if UNASSIGNED in groups:
        project_keys.append(UNASSIGNED)

    lines: List[str] = ["# Project Membership\n"]

    for key in project_keys:
        header = "Unassigned" if key == UNASSIGNED else key
        lines.append(f"## {header}\n")

        for update_time, title, conv_id, rel_path in groups[key]:
            ts = format_timestamp(update_time)
            encoded_path = rel_path.replace(" ", "%20")
            link = f"[{rel_path}]({encoded_path})"
            lines.append(f"- {ts} | {title} | {conv_id} | {link}")

        lines.append("")  # blank line between sections

    output_path = os.path.join(output_root, "ProjectMembership.md")
    with open(output_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    print(f"  Wrote ProjectMembership.md ({len(sessions)} sessions across {len(groups)} project(s))")
