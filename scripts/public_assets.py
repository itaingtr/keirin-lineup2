"""Write shared browser assets with URLs tied to their published bytes."""
from hashlib import sha256
from pathlib import Path

BASE = '/keirin-lineup2/'


def asset_version(content):
    return sha256(content).hexdigest()[:12]


def publish_asset(output, name, content):
    (Path(output) / name).write_bytes(content)
    return f'{BASE}{name}?v={asset_version(content)}'
