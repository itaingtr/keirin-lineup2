"""Use the verified public directory and K Dreams; no legacy provider retry."""
from pathlib import Path
import subprocess
root=Path(__file__).resolve().parents[1]
for command in (['node','scripts/collect_promotions_alpha.cjs'],['python3','scripts/promotion_scores_kdreams.py','/tmp/verified-promotions.json'],['python3','scripts/import_promotions.py','/tmp/verified-promotions.json']):
    subprocess.run(command,cwd=root,check=True)
