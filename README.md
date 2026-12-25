# RockSourceAudit
Audit LuaRocks rockspec external source mutability without executing Lua.
Census finding: 26.5% of latest-stable rockspec-only rocks fetch mutable
or plaintext source. See RESULTS_SUMMARY.md and paper/paper.pdf.
Usage: `rock-source-audit <module>[@version]` or a .rockspec path;
exit 1 Track A, 0 clean/Track B, 2 error. `--strict-b` flags Track B.

Final review: Gemini R2 FINAL_VERDICT: PASS (2026-12-25), see FINAL_VERDICT_R2.md.
