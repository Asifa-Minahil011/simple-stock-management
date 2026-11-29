"""
Merge the axe-core and Lighthouse JSON reports into ONE de-duplicated issue list
(an issue reported by both tools is counted once) and compare before/after.

  python tests/team/member3/a11y/consolidate.py
Writes evidence/a11y/issues_before.md, issues_after.md and comparison.md.
The 'user impact' and 'fix' columns are curated text keyed by rule id (below);
everything else (rule, element, tools, node counts, scores) is read from the reports.
"""
import json
from pathlib import Path

EV = Path(__file__).resolve().parents[1] / "evidence" / "a11y"
SCREENS = ["login", "shop-dashboard", "mgr-dashboard"]

KNOWN = {
 "label": ("Screen-reader users hear 'edit text' with no name; voice-control users cannot target the field.",
           "Give every input an accessible name: matching <label for>/id, or aria-label (e.g. aria-label='Quantity for SKU-1')."),
 "landmark-one-main": ("Screen-reader users cannot jump to the main content with a landmark shortcut.",
                       "Wrap the page's primary content in a single <main>."),
 "landmark-unique": ("Several identical 'Page navigation' landmarks cannot be told apart.",
                     "Give each pagination <nav> a distinct aria-label (e.g. 'Warehouse pages', 'Pending transfers pages')."),
 "page-has-heading-one": ("No top-level heading to orient screen-reader users.", "Use an <h1> for the page title."),
 "region": ("Content outside landmarks is skipped by landmark navigation.", "Put all visible content inside landmarks (<main>, <nav>, <header>, <footer>)."),
 "meta-description": ("Search engines show no summary of the page.", "Add <meta name='description' content='...'>. (Low impact: the app is behind a login.)"),
 "errors-in-console": ("A failed request (HTTP 404) is logged on every page load.", "Add a favicon (or <link rel='icon' href='data:,'>) so the browser stops requesting /favicon.ico."),
}


def issues(label):
    rows = []
    for s in SCREENS:
        axe = json.load(open(EV / label / f"axe-{s}.json"))
        lh = json.load(open(EV / label / f"lighthouse-{s}.json"))
        seen = {}
        for v in axe["violations"]:
            n = v["nodes"][0]
            seen[v["id"]] = dict(screen=s, rule=v["id"], impact=v["impact"], tools={"axe-core"}, nodes=len(v["nodes"]),
                                 element=n["target"][0] if n["target"] else "?", help=v["help"])
        for aid, a in lh["audits"].items():
            if a.get("score") == 0 and a.get("scoreDisplayMode") == "binary":
                d = seen.setdefault(aid, dict(screen=s, rule=aid, impact="n/a (Lighthouse)", tools=set(), nodes=len((a.get("details") or {}).get("items", [])) or 1,
                                              element=(((a.get("details") or {}).get("items") or [{}])[0].get("node") or {}).get("selector", "page"), help=a["title"]))
                d["tools"].add("Lighthouse")
        rows += sorted(seen.values(), key=lambda r: (r["rule"]))
    return rows


def scores(label):
    return {s: {c: round(json.load(open(EV / label / f"lighthouse-{s}.json"))["categories"][c]["score"] * 100)
                for c in ("accessibility", "best-practices", "seo")} for s in SCREENS}


def table(rows):
    out = ["| Screen | Rule | Impact | Found by | Nodes | Element (first) | User impact | Proposed fix |", "|---|---|---|---|---|---|---|---|"]
    for r in rows:
        ui, fx = KNOWN.get(r["rule"], ("(see rule help)", r["help"]))
        out.append(f"| {r['screen']} | `{r['rule']}` | {r['impact']} | {' + '.join(sorted(r['tools']))} | {r['nodes']} | `{r['element']}` | {ui} | {fx} |")
    return "\n".join(out)


for label in ("before", "after"):
    rows = issues(label)
    (EV / f"issues_{label}.md").write_text(f"# De-duplicated issues - {label}\n\nIssues reported by both tools are counted once.\n\n{table(rows)}\n\nTotal distinct issues: **{len(rows)}**\n")

b, a = issues("before"), issues("after")
sb, sa = scores("before"), scores("after")
lines = ["# Before / after comparison", "", "| Screen | Lighthouse a11y | Best practices | SEO | Distinct issues (both tools, de-duplicated) |", "|---|---|---|---|---|"]
for s in SCREENS:
    nb, na = sum(r["screen"] == s for r in b), sum(r["screen"] == s for r in a)
    f = lambda c: f"{sb[s][c]} -> {sa[s][c]}"
    lines.append(f"| {s} | {f('accessibility')} | {f('best-practices')} | {f('seo')} | {nb} -> {na} |")
lines += ["", f"Total distinct issues: {len(b)} -> {len(a)}"]
(EV / "comparison.md").write_text("\n".join(lines) + "\n")
print("\n".join(lines))
