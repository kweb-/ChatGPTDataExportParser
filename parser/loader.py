"""
loader.py
Loads all conversations-*.json shards from a ChatGPT data export directory.
"""

import glob
import json
import os
from typing import List, Dict


def load_conversations(export_dir: str) -> List[Dict]:
    """
    Load and combine all conversations-*.json shards from export_dir.
    Returns a flat list of conversation dicts, preserving shard order.
    Raises FileNotFoundError if no shard files are found.
    """
    pattern = os.path.join(export_dir, "conversations-*.json")
    shard_files = sorted(glob.glob(pattern))

    if not shard_files:
        raise FileNotFoundError(
            f"No conversations-*.json files found in: {export_dir}"
        )

    conversations = []
    for path in shard_files:
        shard_name = os.path.basename(path)
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, list):
            raise ValueError(f"Expected a JSON array in {shard_name}, got {type(data)}")
        conversations.extend(data)
        print(f"  Loaded {len(data):>5} conversations from {shard_name}")

    return conversations
