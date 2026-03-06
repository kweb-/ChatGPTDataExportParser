"""
parse.py
Main entry point for the ChatGPT data export parser.

Usage:
    python parse.py <export_dir> [--output-dir <output_dir>]

Arguments:
    export_dir         Path to the ChatGPT data export directory.
                       Must contain conversations-*.json files and projectIDs.csv.

Options:
    --output-dir DIR   Directory where output files are written.
                       Defaults to the current working directory.
                       Created automatically if it does not exist.

Output:
    Session .md files are written to the output directory,
    organized into per-project subdirectories.
    ProjectMembership.md is written to the output directory root.
"""

import argparse
import os
import sys
from typing import List

from loader import load_conversations
from project_mapper import build_name_fallback, load_project_map, resolve_project
from session_writer import write_session
from index_writer import write_project_membership, SessionRecord


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Parse a ChatGPT data export into Markdown session files.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument(
        "export_dir",
        help="Path to the ChatGPT data export directory",
    )
    parser.add_argument(
        "--output-dir",
        default=None,
        metavar="DIR",
        help="Directory where output files are written (default: current working directory)",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    export_dir = os.path.abspath(args.export_dir)
    output_root = os.path.abspath(args.output_dir) if args.output_dir else os.getcwd()

    if args.output_dir:
        os.makedirs(output_root, exist_ok=True)

    print(f"Export directory : {export_dir}")
    print(f"Output directory : {output_root}")
    print()

    # ------------------------------------------------------------------
    # Load project mappings
    # ------------------------------------------------------------------
    csv_path = os.path.join(export_dir, "projectIDs.csv")
    try:
        project_map = load_project_map(csv_path)
    except FileNotFoundError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

    name_fallback = build_name_fallback(project_map)
    print(f"Loaded {len(project_map)} project ID mappings\n")

    # ------------------------------------------------------------------
    # Load conversations
    # ------------------------------------------------------------------
    try:
        conversations = load_conversations(export_dir)
    except FileNotFoundError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

    print(f"\nTotal conversations: {len(conversations)}\n")

    # ------------------------------------------------------------------
    # Process each conversation
    # ------------------------------------------------------------------
    slug_registry: dict = {}
    session_records: List[SessionRecord] = []
    errors: List[str] = []

    for i, conv in enumerate(conversations):
        conv_id = conv.get("id", f"unknown-{i}")
        title = conv.get("title", "Untitled")
        gizmo_id = conv.get("gizmo_id")

        project_name = resolve_project(
            gizmo_id,
            project_map,
            title=title,
            name_fallback=name_fallback,
        )

        try:
            rel_path = write_session(conv, project_name, output_root, slug_registry)
            update_time = conv.get("update_time") or 0.0
            session_records.append((title, project_name, conv_id, rel_path, update_time))
        except Exception as e:
            msg = f"  [WARN] Skipped {conv_id[:8]} ({title[:40]}): {e}"
            print(msg, file=sys.stderr)
            errors.append(msg)

        if (i + 1) % 100 == 0:
            print(f"  Processed {i + 1}/{len(conversations)} conversations...")

    print(f"\nSession files written: {len(session_records)}")
    if errors:
        print(f"Skipped (errors)     : {len(errors)}")

    # ------------------------------------------------------------------
    # Write membership index
    # ------------------------------------------------------------------
    print()
    write_project_membership(session_records, output_root)

    print(f"\nDone.")


if __name__ == "__main__":
    main()
