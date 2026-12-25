# P104R RockSourceAudit — results (2026-12-25, R2 corrected)

Frame: LuaRocks manifest.json sha256 cde85889..., 5,989 modules,
1,408 latest-stable rockspec-only rocks (no src/all/binary rock).
Pilot n=400 seed 10451: eligible 397, Track A 98 = 24.7%,
active (>=2025 upload) 12/140 = 8.6%, excl largest maintainer 27.2%,
parse error 3. All pilot gates PASS, no relaxation.
Main census: eligible 1,398/1,408, Track A 371 = 26.5%
(Wilson superpopulation 24.3-28.9%, maintainer-cluster bootstrap
18.9-36.2% over 818 clusters, LOO excl largest cluster 29.3%,
Manski 26.3-27.1%). This is a census: the Wilson interval is for a
superpopulation only, not sampling error.
Decomposition (reasons overlap): unpinned HEAD 170, branch 158,
moving tag 19, plaintext no-md5 13, moving archive 8,
non-GitHub git:// 3, VCS-over-http 2. Track B archive-no-md5 269
(19.2%) separate. Clean 758, parse_error 10.
Active subset 43/472 = 9.1% (unpinned 20, branch 9, moving archive 6,
moving tag 4, plaintext 2, VCS-http 2, non-GitHub git 1); stale
328/926 = 35.4% — stale-dominated but the active rate remains
material. Largest cluster is clean modern rocks, so LOO raises the
headline.
Sensitivities: 527 eligible rocks use git://github.com (314 currently
clean/B); counting those as plaintext would give 49.0% instead of
26.5% — excluded only because LuaRocks >=3.8 auto-converts them to
https. 39 Track A cases are branch fields holding a version-like
value (e.g. branch = package_version); reclassifying those clean
would give 23.7%.
Audit: 80 cases all leaf classes (32 A/16 B/22 clean/10 parse),
80/80 agree, single annotator LLM-assisted, full source tables in
results/manual_audit.json. One-sided 95% CP upper bound 3.7%.
Date proxy calibration: x-goog-generation vs Last-Modified on 30
random rockspecs, same calendar date 30/30, max difference <1s
(results/date_proxy_calibration.json).
CLI rock-source-audit live: mkdir exit 0, luatd exit 1, inspect
exit 0 (Track B), log4l exit 1 with rockspec_only=false note.
34 tests pass; verify_all ALL PASS.
R1-review corrections (frame 1,415->1,408, headline 26.6%->26.5%)
are itemised in the SPEC_FREEZE addendum.
Limitations: static parse, no Lua execution, tag mutability
(force-push) not measured, upload date from GCS generation header,
maintainer clustering approximate, git://github.com treated clean
per LuaRocks >=3.8 auto-conversion.
Gemini final review R2 FINAL_VERDICT: PASS (2026-12-25); not pushed, public release awaits Sam's approval.
