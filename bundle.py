"""Export a complete Cloudflare dashboard module to stdout."""
import json
from pathlib import Path

root = Path(__file__).parent
source = (root / 'worker.mjs').read_text()
html = (root / 'index.html').read_text()
print(source.replace("import html from './index.html';", "const html=" + json.dumps(html) + ";"))
