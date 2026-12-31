"""Collect class-transition metadata from public private-operator profiles."""
import argparse
from pathlib import Path
from promotions import collect
from published_card import parse_page
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--site',type=Path,default=Path('site'));args=p.parse_args()
collect(args.site,parse_page((args.site/'index.html').read_text()))
