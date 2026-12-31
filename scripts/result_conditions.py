"""Opt current cards into synchronized result condition controls."""
from pathlib import Path
from public_assets import publish_asset

def apply(page,site,output,day):
    if day<'20261231':return page
    site=Path(site)
    old='/keirin-lineup2/rider-condition.js?v=20261212-pink'
    if old not in page:return page
    reader=(site/'rider-condition.js').read_text().replace('  paint();\n  load();', "  window.addEventListener('keirin-condition-bindings', paint);\n  paint();\n  load();")
    url=publish_asset(output,'rider-condition-results.js',reader.encode())
    page=page.replace(old,url).replace('<body','<body data-result-conditions="true"',1)
    for name in ('result-conditions.css','result-conditions.js','desktop-view.css','desktop-view.js'):
        url=publish_asset(output,name,(site/name).read_bytes())
        close='</head>' if name.endswith('.css') else '</body>'
        tag=f'<link rel="stylesheet" href="{url}">' if name.endswith('.css') else f'<script src="{url}"></script>'
        page=page.replace(close,tag+close,1)
    return page
