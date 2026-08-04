#!/usr/bin/env python3
"""
Rebuild index.html for the conference-trends research presentation.
Design: "Research Console" — dark archival interface with amber accents,
Space Grotesk display + Inter body + JetBrains Mono data, persistent Insight Console.
"""
import csv
import json
import html
from pathlib import Path
from urllib.parse import quote

try:
    import pyarrow.parquet as pq
except ImportError:
    pq = None

ROOT = Path(__file__).parent
OUT = ROOT / "index.html"


def read_csv(name):
    path = ROOT / name
    with path.open("r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        return [row for row in reader]


def fmt_share(v):
    try:
        return f"{float(v) * 100:.1f}%"
    except (TypeError, ValueError):
        return v


def fmt_delta(v):
    try:
        d = float(v)
        sign = "+" if d >= 0 else ""
        ad = abs(d) * 100
        if ad < 0.005:
            return "<0.01 pp"
        prec = 2 if ad < 0.1 else 1
        return f"{sign}{d * 100:.{prec}f} pp"
    except (TypeError, ValueError):
        return v


def fmt_int(v):
    try:
        return f"{int(float(v)):,}"
    except (TypeError, ValueError):
        return v


def venue_color(venue):
    return {"ACL": "#EFECE3", "CVPR": "#8FABD4", "ICML": "#4A70A9", "NeurIPS": "#8FABD4"}.get(venue, "#8FABD4")


def esc(s):
    return html.escape(str(s))


def build():
    categories = read_csv("categories.csv")
    problems = read_csv("problems.csv")
    cat_trends = read_csv("trend_category_overall.csv")
    prob_trends = read_csv("trend_problem_overall.csv")
    venue_trends = read_csv("trend_category_by_venue.csv")
    convergence = read_csv("venue_convergence.csv")

    # Normalize numeric keys for JS
    cat_trends_js = []
    for r in cat_trends:
        cat_trends_js.append({
            "name": r["name"],
            "n": int(float(r["n"])),
            "share_2015_18": float(r["share_2015_18"]),
            "share_2023_26": float(r["share_2023_26"]),
            "delta": float(r["delta"]),
            "ratio": float(r["ratio"]),
            "peak_year": int(float(r["peak_year"])) if r["peak_year"] else None,
            "peak_share": float(r["peak_share"]) if r["peak_share"] else 0,
            "emergence_year": int(float(r["emergence_year"])) if r["emergence_year"] else None,
            "papers_2024_26": int(float(r["papers_2024_26"])) if r["papers_2024_26"] else 0,
        })

    problems_js = []
    for r in problems:
        problems_js.append({
            "problem_id": int(r["problem_id"]),
            "problem": r["problem"],
            "parent_category": r["parent_category"],
            "n_papers": int(r["n_papers"]),
            "problem_statement": r["problem_statement"],
            "why_hard": r["why_hard"],
            "evaluation": r["evaluation"],
            "scope_note": r["scope_note"],
            "exemplars": r["exemplars"],
            "venue_mix": r["venue_mix"],
            "median_year": int(float(r["median_year"])) if r["median_year"] else None,
            "first_year": int(float(r["first_year"])) if r["first_year"] else None,
            "coherence": float(r["coherence"]) if r["coherence"] else 0,
            "share_2015_18": float(r["share_2015_18"]) if r["share_2015_18"] else 0,
            "share_2023_26": float(r["share_2023_26"]) if r["share_2023_26"] else 0,
            "delta": float(r["delta"]) if r["delta"] else 0,
            "emergence_year": int(float(r["emergence_year"])) if r["emergence_year"] else None,
        })

    venue_trends_js = []
    for r in venue_trends:
        venue_trends_js.append({
            "venue": r["venue"],
            "year": int(r["year"]),
            "cat_name": r["cat_name"],
            "n": int(r["n"]),
            "tot": int(r["tot"]),
            "share": float(r["share"]),
        })

    convergence_js = []
    for r in convergence:
        convergence_js.append({
            "year": int(r["year"]),
            "pair": r["pair"],
            "cos": float(r["cos"]),
        })

    # Pre-compute headline stats
    total_papers = sum(int(float(c["n_papers"])) for c in categories)
    top_riser = max(cat_trends_js, key=lambda x: x["delta"])
    top_faller = min(cat_trends_js, key=lambda x: x["delta"])
    llm_cats = [c for c in cat_trends_js if "LLM" in c["name"]]
    llm_share_15_18 = sum(c["share_2015_18"] for c in llm_cats)
    llm_share_23_26 = sum(c["share_2023_26"] for c in llm_cats)

    # Venue totals from categories.csv venue_mix strings
    venue_totals = {"ACL": 18173, "CVPR": 17818, "ICML": 15350, "NeurIPS": 23513}

    # Export lightweight paper list for the topic browser
    papers_path = ROOT / "papers_labeled.parquet"
    if pq is not None and papers_path.exists():
        paper_table = pq.read_table(str(papers_path), columns=["pid", "venue", "year", "title", "category", "problem"])
        papers_json = []
        cols = {n: paper_table.column(n).to_pylist() for n in paper_table.column_names}
        for i in range(paper_table.num_rows):
            papers_json.append({
                "pid": cols["pid"][i],
                "venue": cols["venue"][i],
                "year": int(cols["year"][i]),
                "title": cols["title"][i],
                "category": cols["category"][i],
                "problem": cols["problem"][i],
            })
        (ROOT / "papers.json").write_text(json.dumps(papers_json, ensure_ascii=False), encoding="utf-8")
        data_json_papers = papers_json
    else:
        data_json_papers = []

    data_json = {
        "categories": categories,
        "problems": problems_js,
        "catTrends": cat_trends_js,
        "venueTrends": venue_trends_js,
        "convergence": convergence_js,
        "venueTotals": venue_totals,
    }

    css = """
:root {
  --bg: #000000;
  --surface: #000000;
  --elevated: #0d111c;
  --border: #4A70A9;
  --text: #EFECE3;
  --muted: #8FABD4;
  --accent: #EFECE3;
  --accent-dim: #8FABD4;
  --rise: #8FABD4;
  --fall: #4A70A9;
  --info: #8FABD4;
  --acl: #EFECE3;
  --cvpr: #8FABD4;
  --icml: #4A70A9;
  --neurips: #8FABD4;
  --radius: 10px;
  --shadow: 0 24px 60px rgba(0,0,0,.45);
  --font-display: 'Space Grotesk', sans-serif;
  --font-body: 'Inter', sans-serif;
  --font-mono: 'JetBrains Mono', monospace;
}

@media (prefers-reduced-motion: reduce) {
  * { animation: none !important; transition: none !important; }
}

* { box-sizing: border-box; }
html { scroll-behavior: smooth; scroll-padding-top: 80px; }
body {
  margin: 0;
  font-family: var(--font-body);
  background: var(--bg);
  color: var(--text);
  line-height: 1.55;
  font-size: 15px;
  -webkit-font-smoothing: antialiased;
  padding-bottom: 80px;
}

:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }

a { color: var(--accent); text-decoration: none; }
a:hover { text-decoration: underline; }

/* Command bar */
.command-bar {
  position: fixed;
  top: 0; left: 0; right: 0;
  z-index: 100;
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 10px max(18px, calc(50vw - 640px));
  background: rgba(0,0,0,.92);
  backdrop-filter: blur(14px);
  border-bottom: 1px solid var(--border);
}
.command-bar .brand {
  font-family: var(--font-display);
  font-weight: 700;
  letter-spacing: -0.02em;
  font-size: 1.05rem;
  white-space: nowrap;
}
.command-bar .brand span { color: var(--accent); }
.command-bar nav { display: flex; gap: 4px; overflow-x: auto; scrollbar-width: none; }
.command-bar nav::-webkit-scrollbar { display: none; }
.command-bar a {
  color: var(--muted);
  font-size: .78rem;
  font-weight: 500;
  padding: 6px 10px;
  border-radius: 6px;
  white-space: nowrap;
}
.command-bar a:hover { color: var(--text); background: var(--elevated); text-decoration: none; }
.command-bar .console-toggle {
  margin-left: auto;
  background: var(--elevated);
  border: 1px solid var(--border);
  color: var(--accent);
  font-family: var(--font-mono);
  font-size: .75rem;
  padding: 7px 12px;
  border-radius: 6px;
  cursor: pointer;
}
.command-bar .console-toggle:hover { background: var(--border); }

/* Hero */
.hero {
  min-height: 92vh;
  display: flex;
  flex-direction: column;
  justify-content: center;
  padding: 120px max(18px, calc(50vw - 640px)) 80px;
  position: relative;
  overflow: hidden;
}
.hero::before {
  content: "";
  position: absolute;
  inset: 0;
  background:
    radial-gradient(circle at 80% 20%, rgba(143,171,212,.10), transparent 35%),
    radial-gradient(circle at 20% 90%, rgba(239,236,227,.06), transparent 30%);
  pointer-events: none;
}
.hero .eyebrow {
  font-family: var(--font-mono);
  color: var(--accent);
  font-size: .75rem;
  text-transform: uppercase;
  letter-spacing: .12em;
  margin-bottom: 18px;
}
.hero h1 {
  font-family: var(--font-display);
  font-size: clamp(2.4rem, 6.5vw, 5.6rem);
  line-height: .98;
  letter-spacing: -0.04em;
  margin: 0 0 26px;
  max-width: 900px;
}
.hero p.lead {
  font-size: clamp(1.05rem, 1.8vw, 1.35rem);
  color: var(--muted);
  max-width: 640px;
  margin: 0 0 38px;
}
.hero .live-stats {
  display: flex;
  gap: 28px;
  flex-wrap: wrap;
}
.hero .stat {
  border-left: 2px solid var(--border);
  padding-left: 16px;
}
.hero .stat .num {
  font-family: var(--font-display);
  font-size: 2.2rem;
  font-weight: 700;
  letter-spacing: -0.03em;
  color: var(--text);
}
.hero .stat .label {
  font-size: .72rem;
  text-transform: uppercase;
  letter-spacing: .1em;
  color: var(--muted);
}
.hero .scroll-hint {
  position: absolute;
  bottom: 28px;
  left: 50%;
  transform: translateX(-50%);
  color: var(--muted);
  font-size: .7rem;
  text-transform: uppercase;
  letter-spacing: .12em;
  animation: bounce 2.5s infinite ease-in-out;
}
@keyframes bounce { 0%,100%{transform:translateX(-50%) translateY(0)} 50%{transform:translateX(-50%) translateY(8px)} }

/* Layout */
main { padding: 0 max(18px, calc(50vw - 640px)) 120px; }
section { margin-top: 90px; }
.section-head {
  display: flex;
  align-items: baseline;
  gap: 14px;
  margin-bottom: 24px;
  flex-wrap: wrap;
}
.section-head h2 {
  font-family: var(--font-display);
  font-size: clamp(1.6rem, 3vw, 2.4rem);
  letter-spacing: -0.03em;
  margin: 0;
}
.section-head .count {
  font-family: var(--font-mono);
  color: var(--muted);
  font-size: .8rem;
  text-transform: uppercase;
  letter-spacing: .08em;
}

/* Cards */
.card-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
  gap: 16px;
}
.card {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 22px;
  transition: transform .18s ease, border-color .18s ease, box-shadow .18s ease;
}
.card:hover { transform: translateY(-3px); border-color: var(--border); box-shadow: var(--shadow); }
.card h3 { font-family: var(--font-display); margin: 0 0 8px; font-size: 1.25rem; }
.card .meta { color: var(--muted); font-size: .8rem; font-family: var(--font-mono); }
.card p { color: var(--muted); margin: 12px 0 0; font-size: .92rem; }

/* Venue cards */
.venue-card { position: relative; overflow: hidden; }
.venue-card::before {
  content: "";
  position: absolute;
  top: 0; left: 0; right: 0; height: 3px;
}
.venue-card.acl::before { background: var(--acl); }
.venue-card.cvpr::before { background: var(--cvpr); }
.venue-card.icml::before { background: var(--icml); }
.venue-card.neurips::before { background: var(--neurips); }
.venue-card .badge {
  display: inline-block;
  font-family: var(--font-mono);
  font-size: .65rem;
  text-transform: uppercase;
  letter-spacing: .1em;
  padding: 3px 7px;
  border-radius: 4px;
  background: var(--elevated);
  color: var(--text);
  margin-bottom: 10px;
}

/* Findings bento */
.bento {
  display: grid;
  grid-template-columns: repeat(12, 1fr);
  gap: 16px;
}
.bento .tile {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 22px;
}
.bento .tile.w-6 { grid-column: span 12; }
.bento .tile.w-4 { grid-column: span 12; }
.bento .tile.w-3 { grid-column: span 12; }
@media (min-width: 700px) {
  .bento .tile.w-6 { grid-column: span 6; }
  .bento .tile.w-4 { grid-column: span 6; }
  .bento .tile.w-3 { grid-column: span 6; }
}
@media (min-width: 1024px) {
  .bento .tile.w-4 { grid-column: span 4; }
  .bento .tile.w-3 { grid-column: span 3; }
}
.tile .big {
  font-family: var(--font-display);
  font-size: 2.2rem;
  font-weight: 700;
  letter-spacing: -0.03em;
  margin: 0 0 4px;
}
.tile .big.up { color: var(--rise); }
.tile .big.down { color: var(--fall); }
.tile .tile-label { color: var(--muted); font-size: .82rem; }

/* Tabs */
.tabs { display: flex; gap: 8px; flex-wrap: wrap; margin-bottom: 18px; }
.tab {
  background: var(--surface);
  border: 1px solid var(--border);
  color: var(--muted);
  padding: 8px 14px;
  border-radius: 6px;
  font-family: var(--font-mono);
  font-size: .78rem;
  cursor: pointer;
}
.tab.active { color: var(--text); border-color: var(--accent); background: var(--elevated); }
.tab:hover { color: var(--text); }
.tab-panel { display: none; }
.tab-panel.active { display: block; }

/* Shift panel */
.shift-panel { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
.shift-panel .col { background: var(--surface); border: 1px solid var(--border); border-radius: var(--radius); padding: 18px; }
.shift-panel h4 { margin: 0 0 12px; font-family: var(--font-display); font-size: 1rem; }
.shift-panel h4.rise { color: var(--rise); }
.shift-panel h4.fall { color: var(--fall); }
.shift-panel ul { list-style: none; margin: 0; padding: 0; }
.shift-panel li { display: flex; justify-content: space-between; gap: 12px; padding: 8px 0; border-bottom: 1px solid var(--border); font-size: .9rem; }
.shift-panel li:last-child { border-bottom: none; }
.shift-panel .trend { font-family: var(--font-mono); font-size: .8rem; white-space: nowrap; }
@media (max-width: 700px) { .shift-panel { grid-template-columns: 1fr; } }

/* Figures gallery */
.figure-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 18px; }
.figure {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  overflow: hidden;
}
.figure img { width: 100%; height: auto; display: block; }
.figure figcaption { padding: 12px 16px; color: var(--muted); font-size: .8rem; font-family: var(--font-mono); }

/* Console */
.insight-console {
  position: fixed;
  bottom: 0; left: 0; right: 0;
  z-index: 90;
  background: rgba(0,0,0,.96);
  backdrop-filter: blur(16px);
  border-top: 1px solid var(--border);
  transform: translateY(calc(100% - 56px));
  transition: transform .25s ease;
}
.insight-console.open { transform: translateY(0); }
.console-bar {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px max(18px, calc(50vw - 640px));
  cursor: pointer;
}
.console-bar .prompt {
  font-family: var(--font-mono);
  color: var(--accent);
  font-size: .9rem;
}
.console-bar input {
  flex: 1;
  background: transparent;
  border: none;
  color: var(--text);
  font-family: var(--font-mono);
  font-size: .9rem;
  outline: none;
}
.console-bar input::placeholder { color: var(--muted); }
.console-body {
  max-height: 45vh;
  overflow-y: auto;
  padding: 0 max(18px, calc(50vw - 640px)) 18px;
  border-top: 1px solid var(--border);
}
.console-results { display: grid; gap: 8px; }
.console-result {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  padding: 10px 12px;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 6px;
  cursor: pointer;
}
.console-result:hover { border-color: var(--accent); }
.console-result .kind { font-family: var(--font-mono); font-size: .65rem; color: var(--accent); text-transform: uppercase; }
.console-result .title { font-size: .88rem; }
.console-result .meta { font-family: var(--font-mono); font-size: .75rem; color: var(--muted); white-space: nowrap; }

/* Controls */
.controls {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
  margin-bottom: 18px;
}
.controls input, .controls select {
  background: var(--surface);
  border: 1px solid var(--border);
  color: var(--text);
  padding: 9px 12px;
  border-radius: 6px;
  font-family: var(--font-body);
  font-size: .85rem;
}
.controls input { min-width: 220px; }

/* Category grid */
.category-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
  gap: 14px;
}
.cat-card {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  overflow: hidden;
}
.cat-card summary {
  padding: 18px;
  cursor: pointer;
  list-style: none;
}
.cat-card summary::-webkit-details-marker { display: none; }
.cat-card summary:hover { background: var(--elevated); }
.cat-card:hover { border-color: var(--accent); }
.cat-card header { display: flex; justify-content: space-between; gap: 10px; margin-bottom: 8px; }
.cat-card h4 { margin: 0; font-family: var(--font-display); font-size: 1.05rem; }
.cat-card .n { font-family: var(--font-mono); color: var(--muted); font-size: .78rem; }
.cat-card .delta { font-family: var(--font-mono); font-size: .8rem; }
.cat-card .delta.up { color: var(--rise); }
.cat-card .delta.down { color: var(--fall); }
.cat-card p { color: var(--muted); font-size: .85rem; margin: 0 0 10px; line-height: 1.5; }
.cat-card .methods {
  font-size: .75rem;
  color: var(--muted);
  border-top: 1px solid var(--border);
  padding-top: 10px;
}
.cat-card .cat-body {
  padding: 0 18px 18px;
  border-top: 1px solid var(--border);
  color: var(--muted);
  font-size: .87rem;
  line-height: 1.55;
}
.cat-card .cat-body p { margin: 12px 0 0; }
.cat-card .cat-body b { color: var(--text); }

/* Problem list */
.problem-list { display: grid; gap: 10px; }
.problem-row {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  overflow: hidden;
}
.problem-row summary {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 14px 16px;
  cursor: pointer;
  list-style: none;
}
.problem-row summary::-webkit-details-marker { display: none; }
.problem-row summary .name { flex: 1; font-size: .95rem; }
.problem-row summary .cat { font-family: var(--font-mono); font-size: .7rem; color: var(--accent); text-transform: uppercase; }
.problem-row summary .n { font-family: var(--font-mono); font-size: .8rem; color: var(--muted); }
.problem-row summary .delta { font-family: var(--font-mono); font-size: .75rem; }
.problem-row summary .delta.up { color: var(--rise); }
.problem-row summary .delta.down { color: var(--fall); }
.problem-row .body {
  padding: 0 16px 16px;
  color: var(--muted);
  font-size: .88rem;
  border-top: 1px solid var(--border);
}
.problem-row .body p { margin: 12px 0 0; }
.problem-row .body b { color: var(--text); }

/* Convergence chart */
.chart-wrap {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 18px;
  overflow-x: auto;
}
#convergenceChart { width: 100%; min-width: 600px; height: 300px; }

/* Prose */
.prose { max-width: 720px; color: var(--muted); }
.prose p { margin: 0 0 14px; }
.prose b { color: var(--text); }
.prose code {
  font-family: var(--font-mono);
  background: var(--elevated);
  padding: 2px 5px;
  border-radius: 4px;
  font-size: .85em;
}
.prose ul { padding-left: 20px; }
.prose li { margin-bottom: 8px; }

/* Footer */
footer {
  border-top: 1px solid var(--border);
  padding: 40px max(18px, calc(50vw - 640px));
  color: var(--muted);
  font-size: .85rem;
  margin-bottom: 56px;
}

.hidden { display: none !important; }

@media (max-width: 600px) {
  .command-bar nav { display: none; }
  .hero h1 { font-size: 2.2rem; }
}

/* Method tiles */
.method-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 16px; }
.method-tile {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 22px;
  transition: transform .18s ease, border-color .18s ease, box-shadow .18s ease;
}
.method-tile:hover { transform: translateY(-3px); border-color: var(--accent); box-shadow: var(--shadow); }
.method-tile h3 { font-family: var(--font-display); margin: 0 0 8px; font-size: 1.1rem; color: var(--text); }
.method-tile p { color: var(--muted); margin: 0; font-size: .9rem; line-height: 1.55; }
.method-tile .icon { font-size: 1.5rem; margin-bottom: 10px; display: block; }

/* Percentage-point tooltip */
.pp-hint {
  display: inline-flex; align-items: center; gap: 4px;
  border-bottom: 1px dashed var(--muted); cursor: help; position: relative;
}
.pp-hint::after {
  content: "pp = percentage points (the arithmetic difference between two percentages).";
  position: absolute; bottom: 120%; left: 50%; transform: translateX(-50%);
  width: 260px; padding: 8px 10px; background: var(--elevated);
  border: 1px solid var(--border); border-radius: 6px;
  color: var(--text); font-size: .78rem; line-height: 1.4;
  opacity: 0; pointer-events: none; transition: opacity .15s ease; z-index: 10;
}
.pp-hint:hover::after { opacity: 1; }

/* Clickable shift topics */
.shift-panel li a.topic-link {
  color: var(--text); text-decoration: none; border-bottom: 1px dotted var(--muted);
}
.shift-panel li a.topic-link:hover { color: var(--accent); border-color: var(--accent); }

/* Inline figures */
.figure-inline { margin: 24px 0; }
.figure-inline img { width: 100%; height: auto; display: block; border-radius: var(--radius); border: 1px solid var(--border); }
.figure-inline figcaption { padding: 10px 0 0; color: var(--muted); font-size: .8rem; font-family: var(--font-mono); }

/* Paper browser */
#papers { min-height: 60vh; }
.paper-browser { background: var(--surface); border: 1px solid var(--border); border-radius: var(--radius); padding: 20px; }
.paper-browser .browser-head { display: flex; gap: 12px; flex-wrap: wrap; align-items: center; margin-bottom: 16px; }
.paper-browser input, .paper-browser select {
  background: var(--bg); border: 1px solid var(--border); color: var(--text);
  padding: 9px 12px; border-radius: 6px; font-family: var(--font-body); font-size: .85rem;
}
.paper-browser input { flex: 1; min-width: 220px; }
.paper-browser .count { font-family: var(--font-mono); color: var(--muted); font-size: .8rem; margin-left: auto; }
.paper-browser .active-filter {
  display: inline-flex; align-items: center; gap: 8px;
  background: var(--elevated); border: 1px solid var(--border);
  color: var(--accent); padding: 5px 10px; border-radius: 6px;
  font-size: .8rem; margin-bottom: 12px; cursor: pointer;
}
.paper-list { display: grid; gap: 8px; max-height: 70vh; overflow-y: auto; padding-right: 4px; }
.paper-row {
  display: grid; grid-template-columns: 70px 60px 1fr 140px; gap: 12px; align-items: center;
  padding: 10px 12px; background: var(--bg); border: 1px solid var(--border); border-radius: 6px;
}
.paper-row .yr { font-family: var(--font-mono); color: var(--muted); font-size: .8rem; }
.paper-row .venue { font-family: var(--font-mono); font-size: .7rem; text-transform: uppercase; letter-spacing: .05em; }
.paper-row .title { font-size: .9rem; color: var(--text); }
.paper-row .problem { font-family: var(--font-mono); color: var(--muted); font-size: .75rem; text-align: right; }
.paper-row:hover { border-color: var(--accent); }
.empty-state { color: var(--muted); font-size: .9rem; padding: 20px 0; text-align: center; }
@media (max-width: 700px) {
  .paper-row { grid-template-columns: 1fr; gap: 4px; }
  .paper-row .problem { text-align: left; }
}
"""

    js = """
const DATA = """ + json.dumps(data_json) + """;
const VENUE_ORDER = ['ACL','CVPR','ICML','NeurIPS'];

function $(s){return document.querySelector(s);}
function $$(s){return Array.from(document.querySelectorAll(s));}

// Tab switching
function initTabs(){
  $$('.tabs').forEach(tabset=>{
    const buttons = tabset.querySelectorAll('.tab');
    const panels = tabset.parentElement.querySelectorAll('.tab-panel');
    buttons.forEach((btn,i)=>{
      btn.addEventListener('click',()=>{
        buttons.forEach(b=>b.classList.remove('active'));
        panels.forEach(p=>p.classList.remove('active'));
        btn.classList.add('active');
        panels[i].classList.add('active');
      });
    });
  });
}

// Insight console
function initConsole(){
  const bar = $('.console-bar');
  const consoleEl = $('.insight-console');
  const input = $('#consoleInput');
  const results = $('#consoleResults');
  const toggle = $('#consoleToggle');
  bar.addEventListener('click', e=>{
    if(e.target!==input){ consoleEl.classList.toggle('open'); input.focus(); }
  });
  toggle.addEventListener('click', ()=>{ consoleEl.classList.toggle('open'); input.focus(); });
  input.addEventListener('focus',()=>consoleEl.classList.add('open'));
  input.addEventListener('input', renderConsole);
  document.addEventListener('keydown', e=>{
    if(e.key==='Escape') consoleEl.classList.remove('open');
    if((e.metaKey||e.ctrlKey)&&e.key==='k'){
      e.preventDefault(); consoleEl.classList.add('open'); input.focus();
    }
  });

  function renderConsole(){
    const q = input.value.trim().toLowerCase();
    results.innerHTML = '';
    if(!q){ return; }
    const matches = [];
    DATA.catTrends.forEach(c=>{
      if(c.name.toLowerCase().includes(q)) matches.push({kind:'Category', title:c.name, meta:fmtPct(c.share_2023_26)+' · '+fmtDelta(c.delta), id:'cat-'+slug(c.name)});
    });
    DATA.problems.forEach(p=>{
      if(p.problem.toLowerCase().includes(q) || p.parent_category.toLowerCase().includes(q))
        matches.push({kind:'Problem', title:p.problem, meta:p.parent_category+' · '+p.n_papers+' papers', id:'prob-'+p.problem_id});
    });
    matches.slice(0,12).forEach(m=>{
      const div = document.createElement('div');
      div.className='console-result';
      div.innerHTML = `<div><span class="kind">${m.kind}</span><div class="title">${esc(m.title)}</div></div><div class="meta">${esc(m.meta)}</div>`;
      div.addEventListener('click',()=>{
        const el = document.getElementById(m.id);
        if(el){ el.scrollIntoView({behavior:'smooth',block:'center'}); el.classList.add('highlight'); setTimeout(()=>el.classList.remove('highlight'),1500); }
        consoleEl.classList.remove('open');
      });
      results.appendChild(div);
    });
    if(matches.length===0) results.innerHTML='<div style="color:var(--muted);font-size:.85rem;padding:8px 0">No matches found.</div>';
  }
}

function fmtPct(n){return (n*100).toFixed(1)+'%';}
function fmtDelta(n){const s=n>=0?'+':''; return s+(n*100).toFixed(1)+' pp';}
function slug(s){return s.toLowerCase().replace(/[^a-z0-9]+/g,'-');}
function esc(s){const d=document.createElement('div'); d.textContent=s; return d.innerHTML;}

// Render convergence chart with SVG
function renderConvergence(){
  const svg = $('#convergenceChart');
  const series = {};
  DATA.convergence.forEach(r=>{ (series[r.pair]=series[r.pair]||[]).push(r); });
  const years = [...new Set(DATA.convergence.map(r=>r.year))].sort((a,b)=>a-b);
  const width=svg.clientWidth||800, height=300, pad={top:20,right:20,bottom:30,left:40};
  const W=width-pad.left-pad.right, H=height-pad.top-pad.bottom;
  const minY=0, maxY=1;
  const x=y=>(y-years[0])/(years[years.length-1]-years[0])*W+pad.left;
  const yv=v=>height-pad.bottom-(v-minY)/(maxY-minY)*H;
  const colors = {'ACL-CVPR':'#EFECE3','ACL-ICML':'#8FABD4','ACL-NeurIPS':'#4A70A9','CVPR-ICML':'#8FABD4','CVPR-NeurIPS':'#EFECE3','ICML-NeurIPS':'#4A70A9'};
  let paths='', points='', labels='';
  Object.entries(series).forEach(([pair,pts])=>{
    const d = pts.map((p,i)=>`${i?'L':'M'} ${x(p.year)} ${yv(p.cos)}`).join(' ');
    paths += `<path d="${d}" fill="none" stroke="${colors[pair]}" stroke-width="2"/>`;
    const last = pts[pts.length-1];
    labels += `<text x="${x(last.year)+6}" y="${yv(last.cos)+4}" fill="${colors[pair]}" font-size="11" font-family="JetBrains Mono">${pair}</text>`;
  });
  // axes
  let axes = `<line x1="${pad.left}" y1="${height-pad.bottom}" x2="${width-pad.right}" y2="${height-pad.bottom}" stroke="#4A70A9"/>`;
  axes += `<line x1="${pad.left}" y1="${pad.top}" x2="${pad.left}" y2="${height-pad.bottom}" stroke="#4A70A9"/>`;
  years.filter((y,i)=>i%4===0).forEach(y=>{
    axes += `<text x="${x(y)}" y="${height-pad.bottom+16}" fill="#8FABD4" font-size="10" text-anchor="middle" font-family="JetBrains Mono">${y}</text>`;
  });
  [0,.25,.5,.75,1].forEach(v=>{
    axes += `<text x="${pad.left-8}" y="${yv(v)+4}" fill="#8FABD4" font-size="10" text-anchor="end" font-family="JetBrains Mono">${v}</text>`;
  });
  svg.setAttribute('viewBox',`0 0 ${width} ${height}`);
  svg.innerHTML = axes+paths+labels;
}

// Problem search/filter
function initProblemFilter(){
  const input=$('#problemSearch'), sort=$('#problemSort'), list=$('#problemList');
  const rows=[...list.children];
  function filter(){
    const q=input.value.toLowerCase();
    const s=sort.value;
    let visible=rows.filter(r=>{
      const text=(r.dataset.search||'').toLowerCase();
      return text.includes(q);
    });
    visible.sort((a,b)=>{
      if(s==='deltaDesc') return parseFloat(b.dataset.delta)-parseFloat(a.dataset.delta);
      if(s==='deltaAsc') return parseFloat(a.dataset.delta)-parseFloat(b.dataset.delta);
      if(s==='papers') return parseInt(b.dataset.papers)-parseInt(a.dataset.papers);
      return parseInt(a.dataset.id)-parseInt(b.dataset.id);
    });
    list.innerHTML='';
    visible.forEach(r=>list.appendChild(r));
  }
  input.addEventListener('input',filter);
  sort.addEventListener('change',filter);
}

// Category filter
function initCategoryFilter(){
  const input=$('#categorySearch');
  const grid=$('#categoryGrid');
  input.addEventListener('input',()=>{
    const q=input.value.toLowerCase();
    [...grid.children].forEach(card=>{
      const text=(card.dataset.search||'').toLowerCase();
      card.classList.toggle('hidden', !text.includes(q));
    });
  });
}

// Count-up animation for hero stats
function animateStats(){
  $$('[data-count]').forEach(el=>{
    const target=parseInt(el.dataset.count);
    const dur=1500; const start=performance.now();
    function step(now){
      const p=Math.min((now-start)/dur,1);
      const ease=1-Math.pow(1-p,3);
      el.textContent=Math.round(target*ease).toLocaleString();
      if(p<1) requestAnimationFrame(step);
    }
    requestAnimationFrame(step);
  });
}

document.addEventListener('DOMContentLoaded',()=>{
  initTabs();
  initConsole();
  renderConvergence();
  initProblemFilter();
  initCategoryFilter();
  animateStats();
  initPaperBrowser();
});

// Paper browser via React (loaded from CDN)
function initPaperBrowser(){
  const mount = document.getElementById('paperBrowserRoot');
  if(!mount || typeof React==='undefined' || typeof ReactDOM==='undefined') return;

  const { useState, useEffect, useMemo } = React;

  function parseHash(){
    const h = window.location.hash.slice(1);
    const q = h.indexOf('?');
    if(q===-1) return {};
    const params = new URLSearchParams(h.slice(q+1));
    return Object.fromEntries(params.entries());
  }

  function setHashParam(key, value){
    const h = window.location.hash.slice(1);
    const q = h.indexOf('?');
    let path = q===-1 ? h : h.slice(0,q);
    const params = new URLSearchParams(q===-1 ? '' : h.slice(q+1));
    if(value){ params.set(key, value); } else { params.delete(key); }
    const qs = params.toString();
    window.location.hash = path + (qs ? '?' + qs : '');
  }

  function PaperBrowser(){
    const [papers, setPapers] = useState([]);
    const [loading, setLoading] = useState(true);
    const [query, setQuery] = useState('');
    const [sort, setSort] = useState('yearDesc');
    const [hashParams, setHashParams] = useState(parseHash());

    useEffect(()=>{
      fetch('papers.json')
        .then(r=>r.json())
        .then(d=>{ setPapers(d); setLoading(false); })
        .catch(e=>{ console.error(e); setLoading(false); });
    }, []);

    useEffect(()=>{
      const onHash = ()=>{
        const next = parseHash();
        setHashParams(next);
        if(next.category){
          const el = document.getElementById('papers');
          if(el) el.scrollIntoView({behavior:'smooth', block:'start'});
        }
      };
      window.addEventListener('hashchange', onHash);
      return ()=> window.removeEventListener('hashchange', onHash);
    }, []);

    // Scroll on direct load with a category filter
    useEffect(()=>{
      if(hashParams.category){
        const el = document.getElementById('papers');
        if(el) el.scrollIntoView({behavior:'smooth', block:'start'});
      }
    }, [hashParams.category]);

    const activeCategory = hashParams.category || '';

    const filtered = useMemo(()=>{
      const q = query.trim().toLowerCase();
      let rows = papers;
      if(activeCategory) rows = rows.filter(p => p.category === activeCategory);
      if(q) rows = rows.filter(p =>
        (p.title||'').toLowerCase().includes(q) ||
        (p.venue||'').toLowerCase().includes(q) ||
        (p.problem||'').toLowerCase().includes(q) ||
        String(p.year).includes(q)
      );
      rows = [...rows];
      if(sort==='yearDesc') rows.sort((a,b)=>b.year-a.year || a.title.localeCompare(b.title));
      if(sort==='yearAsc') rows.sort((a,b)=>a.year-b.year || a.title.localeCompare(b.title));
      if(sort==='title') rows.sort((a,b)=>a.title.localeCompare(b.title));
      return rows;
    }, [papers, activeCategory, query, sort]);

    const venueColor = v => ({ACL:'var(--acl)',CVPR:'var(--cvpr)',ICML:'var(--icml)',NeurIPS:'var(--neurips)'}[v] || 'var(--muted)');

    return React.createElement('div', {className:'paper-browser'},
      React.createElement('div', {className:'browser-head'},
        React.createElement('input', {
          type:'search', placeholder:'Search papers by title, venue, year, problem...',
          value: query, onChange: e=> setQuery(e.target.value), 'aria-label':'Search papers'
        }),
        React.createElement('select', {value: sort, onChange: e=> setSort(e.target.value), 'aria-label':'Sort papers'},
          React.createElement('option',{value:'yearDesc'},'Newest first'),
          React.createElement('option',{value:'yearAsc'},'Oldest first'),
          React.createElement('option',{value:'title'},'Title A-Z')
        ),
        React.createElement('span', {className:'count'}, loading ? 'Loading…' : `${filtered.length.toLocaleString()} paper${filtered.length===1?'':'s'}`)
      ),
      activeCategory && React.createElement('button', {
        className:'active-filter', onClick: ()=> setHashParam('category',''), title:'Clear topic filter'
      }, `Topic: ${activeCategory} ✕`),
      loading
        ? React.createElement('div', {className:'empty-state'}, 'Loading paper index…')
        : filtered.length === 0
          ? React.createElement('div', {className:'empty-state'}, 'No papers match the current filters.')
          : React.createElement('div', {className:'paper-list'},
              filtered.slice(0, 500).map(p =>
                React.createElement('a', {
                  key: p.pid,
                  className:'paper-row',
                  href: `https://scholar.google.com/scholar?q=${encodeURIComponent(p.title)}`,
                  target:'_blank', rel:'noopener noreferrer'
                },
                  React.createElement('span', {className:'yr'}, p.year),
                  React.createElement('span', {className:'venue', style:{color:venueColor(p.venue)}}, p.venue),
                  React.createElement('span', {className:'title'}, p.title),
                  React.createElement('span', {className:'problem'}, p.problem)
                )
              )
            )
    );
  }

  ReactDOM.createRoot(mount).render(React.createElement(PaperBrowser));
}
"""

    # Build HTML sections
    venues_html = "".join([
        f"""<div class="card venue-card {v['id']}">
          <span class="badge">{v['years']}</span>
          <h3>{v['name']}</h3>
          <div class="meta">{v['full']} · {v['papers']:,} papers</div>
          <p>{v['desc']}</p>
        </div>"""
        for v in [
            {"id":"acl","name":"ACL","full":"Annual Meeting of the Association for Computational Linguistics · est. 1962","papers":18173,"years":"2000–2026","desc":"The flagship conference for NLP and computational linguistics — the primary home of language understanding, translation, dialogue and, since 2019, large language models."},
            {"id":"cvpr","name":"CVPR","full":"IEEE/CVF Conference on Computer Vision and Pattern Recognition · est. 1983","papers":17818,"years":"2005–2025","desc":"The premier computer-vision conference and one of the most cited venues in computer science — covering recognition, 3D reconstruction, image generation and vision-language models."},
            {"id":"icml","name":"ICML","full":"International Conference on Machine Learning · est. 1980","papers":15350,"years":"2004–2026","desc":"A flagship general ML conference with a strong tradition in learning theory, optimization and statistical methods alongside modern deep learning."},
            {"id":"neurips","name":"NeurIPS","full":"Conference on Neural Information Processing Systems · est. 1987","papers":23513,"years":"2001–2026","desc":"The largest ML conference, with roots in computational neuroscience; today it spans the full breadth of ML from theory to applications — the biggest venue in the dataset."},
        ]
    ])

    # Compute venue shifts
    venue_shifts = {}
    for v in ["ACL","CVPR","ICML","NeurIPS"]:
        rows = [r for r in venue_trends_js if r["venue"] == v]
        # For each category, compute delta between avg 2015-18 and 2023-26
        from collections import defaultdict
        cat_shares = defaultdict(lambda: {"old": [], "new": []})
        for r in rows:
            if 2015 <= r["year"] <= 2018:
                cat_shares[r["cat_name"]]["old"].append(r["share"])
            elif 2023 <= r["year"] <= 2026:
                cat_shares[r["cat_name"]]["new"].append(r["share"])
        shifts = []
        for cat, vals in cat_shares.items():
            old = sum(vals["old"]) / len(vals["old"]) if vals["old"] else 0
            new = sum(vals["new"]) / len(vals["new"]) if vals["new"] else 0
            shifts.append({"cat": cat, "delta": new - old, "old": old, "new": new})
        shifts.sort(key=lambda x: x["delta"], reverse=True)
        venue_shifts[v] = {"rise": shifts[:4], "fall": shifts[-4:][::-1]}

    shift_panels = ""
    for v in ["ACL","CVPR","ICML","NeurIPS"]:
        active = " active" if v == "ACL" else ""
        def topic_link(cat):
            return f"<a class='topic-link' href=\"#papers?category={quote(cat, safe='')}\" title=\"Browse papers in {esc(cat)}\">{esc(cat)}</a>"
        rise_li = "".join([f"<li><span>{topic_link(s['cat'])}</span><span class='trend up'>+{(s['delta']*100):.1f}pp</span></li>" for s in venue_shifts[v]["rise"]])
        fall_li = "".join([f"<li><span>{topic_link(s['cat'])}</span><span class='trend down'>{(s['delta']*100):.1f}pp</span></li>" for s in venue_shifts[v]["fall"]])
        shift_panels += f"""
        <div class="tab-panel{active}" data-venue="{v}">
          <div class="shift-panel">
            <div class="col"><h4 class="rise">Rising ↑</h4><ul>{rise_li}</ul></div>
            <div class="col"><h4 class="fall">Falling ↓</h4><ul>{fall_li}</ul></div>
          </div>
        </div>"""

    # Figures
    def figure(src, cap):
        return f"""<figure class="figure-inline"><img src="{src}" alt="{cap}" loading="lazy"><figcaption>{cap}</figcaption></figure>"""
    fig_theme = figure("fig1_theme_share.png","Figure 1 · Theme share over time")
    fig_longrun = figure("fig2_longrun_lines.png","Figure 2 · Long-run trend lines")
    fig_heatmap = figure("fig3_heatmap.png","Figure 3 · Category heatmap by venue")
    fig_rankings = figure("fig4_rankings.png","Figure 4 · Ranking shifts")
    fig_convergence = figure("fig5_convergence.png","Figure 5 · Venue convergence")

    # Categories grid
    cat_cards = ""
    for c in categories:
        trend = next((t for t in cat_trends_js if t["name"] == c["category"]), None)
        delta = trend["delta"] if trend else 0
        delta_class = "up" if delta >= 0 else "down"
        cat_id = f"cat-{c['category'].lower().replace(' ', '-').replace('&','and').replace(',','')[:40]}"
        methods = c.get('typical_methods','')
        explanation = c.get('explanation','')
        venue_note = c.get('venue_note','')
        cat_cards += f"""
        <details class="cat-card" id="{esc(cat_id)}" data-search="{esc(c['category'])} {esc(c['one_liner'])} {esc(methods)}">
          <summary>
            <header><h4>{esc(c['category'])}</h4><span class="n">{fmt_int(c['n_papers'])} papers</span></header>
            <div class="delta {delta_class}">{fmt_delta(delta)}</div>
            <p>{esc(c['one_liner'])}</p>
            <div class="methods">{esc(methods)[:180]}{'…' if len(methods)>180 else ''}</div>
          </summary>
          <div class="cat-body">
            <p><b>What it is.</b> {esc(explanation)}</p>
            {f"<p><b>Venue note.</b> {esc(venue_note)}</p>" if venue_note else ""}
            <p><b>Typical methods.</b> {esc(methods)}</p>
          </div>
        </details>"""

    # Problems list
    problem_rows = ""
    for p in problems_js:
        delta_class = "up" if p["delta"] >= 0 else "down"
        problem_rows += f"""
        <details class="problem-row" id="prob-{p['problem_id']}" data-id="{p['problem_id']}" data-delta="{p['delta']}" data-papers="{p['n_papers']}" data-search="{esc(p['problem'])} {esc(p['parent_category'])} {esc(p['problem_statement'])}">
          <summary>
            <span class="name">{esc(p['problem'])}</span>
            <span class="cat">{esc(p['parent_category'])}</span>
            <span class="n">{fmt_int(p['n_papers'])}</span>
            <span class="delta {delta_class}">{fmt_delta(p['delta'])}</span>
          </summary>
          <div class="body">
            <p><b>Problem statement.</b> {esc(p['problem_statement'])}</p>
            <p><b>Why it is hard.</b> {esc(p['why_hard'])}</p>
            <p><b>Evaluation.</b> {esc(p['evaluation'])}</p>
            {f"<p><b>Exemplars.</b> {esc(p['exemplars'])}</p>" if p['exemplars'] else ""}
            <p><b>Venues.</b> {esc(p['venue_mix'])} · median year {p['median_year'] or '—'} · coherence {(p['coherence']*100):.0f}%</p>
          </div>
        </details>"""

    html_doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>What gets accepted at ACL, CVPR, ICML & NeurIPS · 2000–2026</title>
  <meta name="description" content="Interactive analysis of 84,044 papers across four top ML/AI conferences.">
  <link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'%3E%3Ctext y='.9em' font-size='90'%3E📊%3C/text%3E%3C/svg%3E">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@400;500;600;700&family=Inter:wght@400;500;600&family=JetBrains+Mono:wght@400;500&display=swap" rel="stylesheet">
  <script crossorigin src="https://unpkg.com/react@18/umd/react.production.min.js"></script>
  <script crossorigin src="https://unpkg.com/react-dom@18/umd/react-dom.production.min.js"></script>
  <style>
{css}
  </style>
</head>
<body>
  <div class="command-bar">
    <div class="brand">Research<span>Console</span></div>
    <nav>
      <a href="#venues">Venues</a>
      <a href="#findings">Findings</a>
      <a href="#shift">Shift</a>
      <a href="#categories">Categories</a>
      <a href="#problems">Problems</a>
      <a href="#papers">Papers</a>
      <a href="#convergence">Convergence</a>
    </nav>
    <button class="console-toggle" id="consoleToggle">⌘ Insight Console</button>
  </div>

  <header class="hero">
    <div class="eyebrow">Dataset · 84,044 papers · 2000–2026</div>
    <h1>What gets accepted at ACL, CVPR, ICML and NeurIPS</h1>
    <p class="lead">A live map of the research frontier. Explore how 30 categories and 198 problems rose, fell, and converged across the four most influential venues in machine learning.</p>
    <div class="live-stats">
      <div class="stat"><div class="num" data-count="84044">84,044</div><div class="label">Papers analyzed</div></div>
      <div class="stat"><div class="num" data-count="30">30</div><div class="label">Categories</div></div>
      <div class="stat"><div class="num" data-count="198">198</div><div class="label">Problems</div></div>
      <div class="stat"><div class="num" data-count="4">4</div><div class="label">Venues</div></div>
    </div>
    <div class="scroll-hint">Scroll to explore</div>
  </header>

  <main>
    <section id="venues">
      <div class="section-head"><h2>The four venues</h2><span class="count">Where the work lives</span></div>
      <div class="card-grid">{venues_html}</div>
    </section>

    <section id="findings">
      <div class="section-head"><h2>Headline findings</h2><span class="count">The big picture</span></div>
      <div class="bento">
        <div class="tile w-6">
          <div class="big up">+{(llm_share_23_26 - llm_share_15_18)*100:.1f} pp</div>
          <div class="tile-label">LLM-related research grew from {fmt_share(llm_share_15_18)} (2015–18) to {fmt_share(llm_share_23_26)} (2023–26) of all papers. <span class="pp-hint">pp</span> = percentage points.</div>
        </div>
        <div class="tile w-6">
          <div class="big">One programme</div>
          <div class="tile-label">A single research programme — language models — reorganised all four venues after 2019. CVPR and NeurIPS now look more like ACL than ever before.</div>
        </div>
        <div class="tile w-4">
          <div class="big up">+{top_riser['delta']*100:.1f} pp</div>
          <div class="tile-label">Fastest riser · {esc(top_riser['name'])}</div>
        </div>
        <div class="tile w-4">
          <div class="big down">{top_faller['delta']*100:.1f} pp</div>
          <div class="tile-label">Fastest faller · {esc(top_faller['name'])}</div>
        </div>
        <div class="tile w-4">
          <div class="big">{fmt_share(top_riser['share_2023_26'])}</div>
          <div class="tile-label">Peak single-category share in 2023–26</div>
        </div>
      </div>
      {fig_theme}
      {fig_rankings}
    </section>

    <section id="method">
      <div class="section-head"><h2>Method in brief</h2><span class="count">How the map was made</span></div>
      <div class="method-grid">
        <div class="method-tile">
          <span class="icon">📚</span>
          <h3>Data</h3>
          <p>84,044 papers from ACL, CVPR, ICML and NeurIPS (2000–2026) collected from <code>paperswithcode.com</code> and OpenReview.</p>
        </div>
        <div class="method-tile">
          <span class="icon">🧩</span>
          <h3>Clustering</h3>
          <p>Titles and abstracts embedded with a sentence-transformer, then grouped into 198 problem clusters and 30 higher-level categories.</p>
        </div>
        <div class="method-tile">
          <span class="icon">🏷️</span>
          <h3>Labeling</h3>
          <p>Cluster labels, problem statements and exemplars generated and validated with an LLM; coherence scores are reported for every cluster.</p>
        </div>
        <div class="method-tile">
          <span class="icon">📈</span>
          <h3>Trends</h3>
          <p>Share of papers per category/problem computed by venue and year. Rising/falling is the change in average share between 2015–18 and 2023–26, measured in <span class="pp-hint">percentage points (pp)</span>.</p>
        </div>
        <div class="method-tile">
          <span class="icon">🎯</span>
          <h3>Convergence</h3>
          <p>Cosine similarity between venue topic distributions tracks how the four conferences moved toward a common research programme after 2022.</p>
        </div>
      </div>
    </section>

    <section id="shift">
      <div class="section-head"><h2>The shift, venue by venue</h2><span class="count">What rose and fell at each conference</span></div>
      <div class="tabs">
        <button class="tab active">ACL</button>
        <button class="tab">CVPR</button>
        <button class="tab">ICML</button>
        <button class="tab">NeurIPS</button>
      </div>
      {shift_panels}
      {fig_heatmap}
    </section>

    <section id="categories">
      <div class="section-head"><h2>The 30 categories</h2><span class="count">Browse or search</span></div>
      {fig_longrun}
      <div class="controls">
        <input type="search" id="categorySearch" placeholder="Search categories, methods..." aria-label="Search categories">
      </div>
      <div class="category-grid" id="categoryGrid">{cat_cards}</div>
    </section>

    <section id="problems">
      <div class="section-head"><h2>The 198 problems</h2><span class="count">Every research problem in the dataset</span></div>
      <div class="controls">
        <input type="search" id="problemSearch" placeholder="Search problems, categories..." aria-label="Search problems">
        <select id="problemSort" aria-label="Sort problems">
          <option value="deltaDesc">Biggest risers first</option>
          <option value="deltaAsc">Biggest fallers first</option>
          <option value="papers">Most papers first</option>
          <option value="id">By ID</option>
        </select>
      </div>
      <div class="problem-list" id="problemList">{problem_rows}</div>
    </section>

    <section id="papers">
      <div class="section-head"><h2>Paper explorer</h2><span class="count">Browse 84,044 papers by topic</span></div>
      <p class="prose" style="margin-bottom:18px">Click any topic in <a href="#shift">The shift, venue by venue</a> to filter papers by category, or search and sort directly below. Titles link to Google Scholar.</p>
      <div id="paperBrowserRoot"></div>
    </section>

    <section id="convergence">
      <div class="section-head"><h2>Venue convergence</h2><span class="count">Cosine similarity of topic distributions</span></div>
      {fig_convergence}
      <div class="chart-wrap">
        <svg id="convergenceChart" role="img" aria-label="Line chart showing venue cosine similarity over time"></svg>
      </div>
      <div class="prose" style="margin-top:18px">
        <p>After 2022, the topic overlap between every pair of venues increased sharply. ACL and NeurIPS, once distinct, now share more than half their topic distribution — evidence that LLMs have become a universal substrate across NLP, vision and core ML.</p>
      </div>
    </section>

    <section id="limitations">
      <div class="section-head"><h2>Limitations</h2></div>
      <div class="prose">
        <p><b>Cluster boundaries are statistical, not editorial.</b> Every paper is assigned to exactly one category and one problem, but real papers often straddle several. Mean validation coherence is 0.75; 18 of 198 problem clusters scored below 0.6 and their labels should be read as approximate. Per-cluster coherence is reported in <code>problems.csv</code> so low-confidence rows can be filtered.</p>
        <p>Venue coverage is determined by what <code>paperswithcode.com</code> indexes, so newer years and smaller workshops may be incomplete. Share comparisons across venues should account for different total paper counts.</p>
      </div>
    </section>

    <section id="files">
      <div class="section-head"><h2>Files</h2></div>
      <div class="prose">
        <ul>
          <li><code>papers_labeled.parquet</code> — all 84,044 papers with venue, year, title, category, problem, coherence, citations and coverage flags.</li>
          <li><code>categories.csv</code> — the 30 categories with explanations, typical methods, venue notes and trend statistics.</li>
          <li><code>problems.csv</code> — the 198 problems with formal statements, difficulty, evaluation, exemplars and per-cluster validation scores.</li>
          <li><code>trend_category_overall.csv</code>, <code>trend_problem_overall.csv</code>, <code>trend_category_by_venue.csv</code>, <code>trend_category_venue_delta.csv</code>, <code>venue_convergence.csv</code> — the numbers behind every figure.</li>
        </ul>
      </div>
    </section>
  </main>

  <footer>
    Built from the dataset in <code>C:/Users/HITEC/OneDrive/Desktop/Research Paper/trends_conferences</code>. Design: Research Console.
  </footer>

  <div class="insight-console" id="insightConsole">
    <div class="console-bar">
      <span class="prompt">&gt;</span>
      <input type="text" id="consoleInput" placeholder="Type to search categories and problems..." autocomplete="off">
      <span style="color:var(--muted);font-size:.7rem;font-family:JetBrains Mono">ESC to close</span>
    </div>
    <div class="console-body"><div class="console-results" id="consoleResults"></div></div>
  </div>

  <script>
{js}
  </script>
</body>
</html>
"""

    OUT.write_text(html_doc, encoding="utf-8")
    print(f"Wrote {OUT}")


if __name__ == "__main__":
    build()
