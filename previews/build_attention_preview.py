"""Generate an isolated UI concept using the current template and synthetic data."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
snapshot = json.loads((ROOT / "demo.json").read_text(encoding="utf-8"))
snapshot.update(title="CommitandSee", live=False, demo=True)
payload = json.dumps(snapshot, ensure_ascii=True).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
html = (ROOT / "dashboard.html").read_text(encoding="utf-8")
assert html.count("__GIT_DASHBOARD_DATA__") == 1
html = html.replace("__GIT_DASHBOARD_DATA__", payload)
html = html.replace("</head>", "<style>" + (HERE / "attention-preview.css").read_text(encoding="utf-8") + "</style></head>")
html = html.replace("</body>", "<script>" + (HERE / "attention-preview.js").read_text(encoding="utf-8") + "</script></body>")
target = HERE / "attention-preview.html"
target.write_text(html, encoding="utf-8")
print(target)
