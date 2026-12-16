"""Serialize display records consistently for storage and checksum verification."""
import json


def encode(value):
    """Return compact UTF-8 JSON text with a trailing newline."""
    return json.dumps(value, ensure_ascii=False, separators=(',', ':'), allow_nan=False) + '\n'
