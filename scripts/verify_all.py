"""Fail-closed verification: summary.json is the single source of truth;
paper/README/results must agree with it and with the raw records."""
import json, re, sys
sys.path.insert(0, "src")
from rock_source_audit.core import audit_text

s = json.load(open("summary.json"))
m, p = s["main"], s["pilot"]
main = json.load(open("results/main.json"))
pilot = json.load(open("results/pilot.json"))
audit = json.load(open("results/manual_audit.json"))

assert s["frame"] == len(main) == m["n_total"]
assert m["eligible"] + m["leaf"].get("parse_error", 0) + m["leaf"].get("fetch_error", 0) == m["n_total"]
assert sum(m["leaf"].values()) == m["n_total"]
assert abs(m["headline"] - m["track_a"] / m["eligible"]) < 1e-12
assert m["track_a"] == sum(r["track_a"] for r in main)
assert m["eligible"] == sum(1 for r in main if r["leaf"] not in ("parse_error", "fetch_error"))
# reclassifying stored texts reproduces every leaf
for r in main:
    assert audit_text(r["text"])["leaf"] == r["leaf"], r["module"]
# pilot gates
assert s["frame"] >= 1000 and p["leaf"].get("parse_error", 0) / p["n_total"] <= 0.05
assert p["headline"] >= 0.08 and p["loo_rate"] >= 0.06 and p["active_rate"] >= 0.05
# audit evidence
assert len(audit) == 80 and s["audit"]["n"] == 80
assert s["audit"]["agree"] == sum(x["agree"] for x in audit)
assert set(s["audit"]["leaf"]) == {"track_a", "track_b", "clean", "parse_error"}
assert all(x["manual_note"] and x["source_table"] is not None for x in audit)
# sensitivities present and on headline scale
sens = m["sensitivities"]
assert sens["git_github_plaintext_if_counted"]["headline_if_counted"] > m["headline"]
# paper + results carry the headline numbers from summary.json
tex = open("paper/paper.tex").read()
res = open("RESULTS_SUMMARY.md").read()
for token in (f"{m['headline']*100:.1f}", f"{m['track_a']}", f"{m['eligible']:,}",
              f"{m['active_rate']*100:.1f}"):
    assert token in tex, ("paper missing", token)
    assert token in res, ("results missing", token)
assert "gemini.google.com" not in tex, "private ideation link in paper"
assert "superpopulation" in tex
print(f"ALL PASS frame={s['frame']} eligible={m['eligible']} "
      f"track_a={m['track_a']} headline={m['headline']*100:.2f}% "
      f"pilot={p['headline']*100:.1f}% audit={s['audit']['agree']}/80")
