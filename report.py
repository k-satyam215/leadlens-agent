"""Build a portable, offline HTML report from a LeadLens run."""

import json
import sys
from html import escape
from pathlib import Path


def render(row):
    d = escape(row["domain"])
    if row["status"] == "failed":
        return f"<article><h2>{d}</h2>Extraction failed</article>"
    team = ", ".join(p["name"] + " · " + p["role"] for p in row["leadership"])
    usage = row["usage"]
    sources = " ".join(
        f'<a href="{escape(url)}">{i}</a>'
        for i, url in enumerate(row["sources"], 1)
        if url.startswith("https://")
    )
    return f"""<article><small>{escape(usage["model"])}</small>
    <h2>{d}</h2><strong>{row["confidence"]:.0%} confidence</strong>
    <p>{escape(row["overview"])}</p>
    <h3>Target audience</h3>{escape(row["target_audience"])}
    <h3>Public email</h3>{escape(", ".join(row["emails"]) or "None found")}
    <h3>Leadership</h3>{escape(team or "No verified names")}
    <h3>Sources</h3>{sources}
    <footer>{usage["input_tokens"]} input · {usage["output_tokens"]} output tokens</footer></article>"""


if __name__ == "__main__":
    path = Path(sys.argv[1] if len(sys.argv) > 1 else "output.json")
    rows = json.loads(path.read_text("utf8"))
    path.with_suffix(".html").write_text(
        """<!doctype html><meta charset=utf-8>
<title>LeadLens | Company research</title>
<style>
body{background:#101c2a;color:#e8eef6;font:17px/1.5 system-ui;margin:4vw}
h1{font-size:44px;letter-spacing:-2px;margin:0 0 28px}
main{display:grid;grid-template-columns:repeat(auto-fit,minmax(310px,1fr));gap:20px}
article{padding:26px;background:#192b3e;border:1px solid #375068;border-radius:16px;overflow-wrap:anywhere}
h2{margin:6px 0;font-size:30px}h3,small,footer{color:#abc2d8;font-size:14px}
h3{margin:18px 0 4px;text-transform:uppercase;letter-spacing:1px}
strong,a{color:#60e3c0}a{padding:6px 10px;background:#0e2133;border-radius:6px}
footer{margin-top:24px}
</style><small>LEADLENS &nbsp; / &nbsp; COMPANY RESEARCH</small>
<h1>Company profiles</h1><main>"""
        + "".join(map(render, rows))
        + "</main>",
        "utf8",
    )
