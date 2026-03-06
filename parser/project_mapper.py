"""
project_mapper.py
Loads projectIDs.csv and resolves conversation gizmo_id values to
normalized project names.

Special rules (per parseRules.md):
- Both Medicare project IDs map to the single label "Medicare"
- gizmo_id is the authoritative lookup key
- Case-insensitive name matching is available as a fallback only
"""

import csv
import os
from typing import Dict, Optional


def load_project_map(csv_path: str) -> Dict[str, str]:
    """
    Load projectIDs.csv and return a dict mapping:
        base_project_id -> normalized project_name

    The CSV is expected to have columns: base_project_id, project_name
    Multiple rows with the same project_name (e.g. Medicare) are all
    mapped to that single normalized name.
    """
    if not os.path.exists(csv_path):
        raise FileNotFoundError(f"projectIDs.csv not found at: {csv_path}")

    project_map: Dict[str, str] = {}

    with open(csv_path, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            pid = row["base_project_id"].strip()
            name = row["project_name"].strip()
            project_map[pid] = name

    return project_map


def build_name_fallback(project_map: Dict[str, str]) -> Dict[str, str]:
    """
    Build a case-insensitive name -> canonical name lookup for fallback use.
    Used only when gizmo_id is absent.
    """
    return {name.lower(): name for name in project_map.values()}


def resolve_project(
    gizmo_id: Optional[str],
    project_map: Dict[str, str],
    title: str = "",
    name_fallback: Optional[Dict[str, str]] = None,
) -> Optional[str]:
    """
    Resolve a conversation's project to a normalized project name.

    Resolution order (per parseRules.md):
    1. gizmo_id match in project_map (authoritative)
    2. Case-insensitive title-word match against known project names (fallback)
    3. None (conversation is Unassigned)
    """
    # Primary: gizmo_id lookup
    if gizmo_id:
        result = project_map.get(gizmo_id)
        if result:
            return result

    # Fallback: case-insensitive name match against title
    if name_fallback and title:
        title_lower = title.lower()
        for name_lower, canonical in name_fallback.items():
            if name_lower in title_lower:
                return canonical

    return None
