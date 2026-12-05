"""Генерация отчётов. Экранирование обязательное — данные приходят из сети."""
import html
import json
import os
from datetime import datetime

CSS = """
body{background:#0e1116;color:#d7dde5;font:15px/1.5 system-ui,sans-serif;margin:0;padding:32px}
h1{color:#7ee0ff;margin:0 0 4px}h2{margin-top:36px;border-bottom:1px solid #26303c}
.meta{color:#8b97a5;font-size:13px;margin-bottom:24px}
table{width:100%;border-collapse:collapse;margin-top:8px}
th,td{text-align:left;padding:8px 10px;border-bottom:1px solid #1e2731;vertical-align:top;font-size:13px}
th{color:#8b97a5;text-transform:uppercase;font-size:11px;letter-spacing:.06em}
.sev{font-weight:700;white-space:nowrap}
.critical{color:#ff5c8a}.high{color:#ff8a4c}.medium{color:#ffd166}
.low{color:#8be9a0}.info{color:#7aa2f7}
pre{background:#141a22;padding:8px;border-radius:6px;white-space:pre-wrap;margin:0}
.cards{display:flex;gap:12px;flex-wrap:wrap}
.card{background:#141a22;border-radius:8px;padding:14px 22px;min-width:110px}
.card b{display:block;font-size:26px}
"""


def _e(v):
    return html.escape(str(v))


def write_report(result, out_dir, formats=("html", "json", "md")):
    os.makedirs(out_dir, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    base = os.path.join(out_dir, f"report-{stamp}")
    result.finished = datetime.now().isoformat(timespec="seconds")
    paths = []

    if "json" in formats:
        p = base + ".json"
        with open(p, "w") as f:
            json.dump({
                "target": result.target, "started": result.started,
                "finished": result.finished, "counts": result.counts(),
                "commands": result.commands,
                "findings": [vars(x) for x in result.sorted_findings()],
            }, f, ensure_ascii=False, indent=2)
        paths.append(p)

    if "md" in formats:
        p = base + ".md"
        with open(p, "w") as f:
            f.write(f"# Отчёт: {result.target}\n\n{result.started} → {result.finished}\n\n")
            f.write("| Severity | Порт | Находка |\n|---|---|---|\n")
            for x in result.sorted_findings():
                f.write(f"| {x.severity} | {x.port} | {x.title} |\n")
        paths.append(p)

    if "html" in formats:
        p = base + ".html"
        c = result.counts()
        rows = "\n".join(
            f"<tr><td class='sev {x.severity}'>{x.severity.upper()}</td>"
            f"<td>{_e(x.port)}</td><td>{_e(x.service)}</td>"
            f"<td>{_e(x.title)}<pre>{_e(x.detail)}</pre>"
            f"<small>{_e(x.source)}</small></td></tr>"
            for x in result.sorted_findings())
        cards = "".join(f"<div class='card'><b class='sev {k}'>{v}</b>{k}</div>"
                        for k, v in c.items())
        with open(p, "w") as f:
            f.write(f"""<!doctype html><html lang="ru"><meta charset="utf-8">
<title>Отчёт {_e(result.target)}</title><style>{CSS}</style>
<h1>Website-Securite-holes-checker</h1>
<div class="meta">Цель: {_e(result.target)} · {_e(result.started)} → {_e(result.finished)}</div>
<div class="cards">{cards}</div>
<h2>Находки</h2>
<table><tr><th>Severity</th><th>Порт</th><th>Сервис</th><th>Детали</th></tr>
{rows or '<tr><td colspan=4>Ничего не найдено</td></tr>'}</table>
<h2>Выполненные команды</h2><pre>{_e(chr(10).join(result.commands))}</pre>
</html>""")
        paths.append(p)

    return paths
