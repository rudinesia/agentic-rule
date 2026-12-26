"""Evidence of a run -> steps.json -> index.html (full) + summary.html (client), PDF when Chrome exists."""
import html
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

import verify as core

TEXT = {
    "id": {"scenario": "Skenario", "step": "Langkah", "tests": "Yang diuji", "data": "Data", "before": "Sebelum",
           "after": "Sesudah", "empty": "(0 baris)"},
    "en": {"scenario": "Scenario", "step": "Step", "tests": "What is tested", "data": "Data", "before": "Before",
           "after": "After", "empty": "(0 rows)"},
}
CSS = """
@page { size: A4; margin: 14mm 13mm; }
body { font: 10.5pt/1.45 system-ui, "Helvetica Neue", Arial, sans-serif; color: #1f2328; max-width: 900px; margin: auto; padding: 0 16px; }
h1 { font-size: 22pt; margin: 0 0 2px; } h1 + p { color: #57606a; margin: 0 0 10px; }
h2 { font-size: 13.5pt; margin: 22px 0 6px; padding-left: 8px; border-left: 4px solid #2f6db5; break-after: avoid; }
h3 { font-size: 11pt; margin: 14px 0 4px; break-after: avoid; } p { margin: 4px 0; }
table { border-collapse: collapse; margin: 8px 0; font-size: 9.5pt; width: 100%; }
th, td { border: 1px solid #d0d7de; padding: 4px 7px; vertical-align: top; text-align: left; overflow-wrap: anywhere; } th { background: #f6f8fa; }
tr, figure { break-inside: avoid; }
pre { background: #f6f8fa; border: 1px solid #d0d7de; border-radius: 4px; padding: 8px 10px; font-size: 9pt; white-space: pre-wrap; overflow-wrap: anywhere; }
.pair { display: flex; gap: 10px; } .pair figure { width: calc(50% - 5px); } figure { margin: 8px 0; }
img { max-width: 100%; max-height: 520px; border: 1px solid #d0d7de; border-radius: 4px; display: block; }
figcaption { font-size: 8.5pt; color: #57606a; margin-top: 2px; }
.ok { color: #1a7f37; } .bad { color: #cf222e; }
"""


def collect(run_dir, out, title, force=False):
    flows = [json.loads(f.read_text()) | {"_dir": f.parent} for f in run_dir.glob("*/steps.partial.json")]
    if not flows:
        raise core.VerifyError(f"no evidence in {run_dir}")
    target = out / "steps.json"
    if target.exists() and not force:
        raise core.VerifyError(f"{target} exists (it may hold edited sentences); render it with: report {out}, or use --force")
    flows.sort(key=lambda f: f["started_at"])
    scenarios = []
    for f in flows:
        steps = f["steps"]
        for s in steps:
            if s.get("img"):
                rel = f"img/{f['flow']}/{Path(s['img']).name}"
                (out / rel).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(f["_dir"] / s["img"], out / rel)
                s["img"] = rel
        scenarios.append({"title": f["title"], "tests": f["tests"], "data": f["data"], "steps": steps})
    revs = ", ".join(f"{k} {v}" for k, v in flows[0]["revisions"].items())
    out.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps({
        "lang": "id", "title": title, "subtitle": f"{flows[0]['started_at'][:10]} · {flows[0]['profile']} · {revs}",
        "intro": "", "summary_intro": "", "scenarios": scenarios}, indent=2, ensure_ascii=False))
    print(f"report OK   {target} ({len(scenarios)} scenarios)")


def t(s):
    return re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", html.escape(str(s or "")))


def figure(src, caption=""):
    return f'<figure><img src="{html.escape(src)}" alt="{html.escape(caption or src)}"><figcaption>{t(caption)}</figcaption></figure>' if src else ""


def table(rows, L):
    if not rows:
        return f"<p>{L['empty']}</p>"
    cols = list(rows[0])
    body = "".join("<tr>" + "".join(f"<td>{html.escape(str(r.get(c, '')))}</td>" for c in cols) + "</tr>" for r in rows)
    return "<table><tr>" + "".join(f"<th>{html.escape(c)}</th>" for c in cols) + f"</tr>{body}</table>"


def full(r, L):
    out = [f"<p>{t(r.get('intro'))}</p>"]
    for i, sc in enumerate(r["scenarios"], 1):
        out.append(f"<h2>{L['scenario']} {i}: {t(sc['title'])}</h2>")
        out += [f"<p><strong>{L[k]}.</strong> {t(sc[k])}</p>" for k in ("tests", "data") if sc.get(k)]
        for j, st in enumerate(sc["steps"], 1):
            res = st.get("result", "")
            out.append(f"<h3>{L['step']} {j}. {t(st['text'])} <span class={'ok' if res == 'OK' else 'bad'}>{html.escape(res)}</span></h3>")
            out.append(figure(st.get("img"), st.get("caption", "")))
            out += [f"<pre>{html.escape(c['src'].strip())}</pre>" for c in st.get("code", [])]
            if "rows" in st:
                out.append(table(st["rows"], L))
            if st.get("note"):
                out.append(f"<p>{t(st['note'])}</p>")
    return out


def summary(r, L):
    out = [f"<p>{t(r.get('summary_intro') or r.get('intro'))}</p>"]
    for sc in r["scenarios"]:
        s = sc.get("summary")
        if s:
            out.append(f"<h2>{t(s.get('title') or sc['title'])}</h2><p>{t(s['text'])}</p><div class=pair>")
            out += [figure(s.get(k), s.get(k + "_caption", L[k])) for k in ("before", "after")]
            out.append("</div>")
    return out


def render(d, chrome):
    try:
        r = json.loads((d / "steps.json").read_text())
    except FileNotFoundError:
        raise core.VerifyError(f"{d}/steps.json not found")
    lang = r.get("lang", "id")
    L = TEXT.get(lang, TEXT["en"])
    pages = {"index": full(r, L)}
    if any(sc.get("summary") for sc in r["scenarios"]):
        pages["summary"] = summary(r, L)
    else:
        print("report SKIP summary: no scenario in steps.json has a 'summary'")
    missing = [s["img"] for sc in r["scenarios"] for s in sc["steps"] if s.get("img") and not (d / s["img"]).is_file()]
    if missing:
        raise core.VerifyError(f"images missing in {d}: {', '.join(missing)}")
    for name, parts in pages.items():
        path, sub = d / f"{name}.html", r.get("subtitle") if name == "index" else r.get("summary_subtitle")
        path.write_text(f'<!doctype html><html lang="{html.escape(lang)}"><meta charset="utf-8"><meta name="viewport" content="width=device-width">'
                        f"<title>{html.escape(r['title'])}</title><style>{CSS}</style><body><h1>{t(r['title'])}</h1><p>{t(sub)}</p>{''.join(parts)}</body></html>")
        print(f"report OK   {path}")
        if not chrome:
            print("report SKIP PDF: no Chrome")
            continue
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as prof:
            pdf = d / f"{name}.pdf"
            try:
                subprocess.run([chrome, "--headless=new", "--disable-gpu", "--no-first-run", f"--user-data-dir={prof}",
                                "--no-pdf-header-footer", f"--print-to-pdf={pdf}", path.as_uri()],
                               check=True, capture_output=True, timeout=120)
            except (subprocess.SubprocessError, OSError) as e:
                raise core.VerifyError(f"PDF failed: {e}")
            print(f"report OK   {pdf}")
