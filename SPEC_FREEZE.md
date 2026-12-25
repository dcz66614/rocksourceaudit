# P104R RockSourceAudit — SPEC_FREEZE (2026-12-25, pre-pilot)

Topic: Gemini ideation 2026-12-25 https://gemini.google.com/app/10617260e1cf45c4
LuaRocks stable rocks whose latest stable version ships ONLY a rockspec
(no .src.rock/.all.rock/binary .rock in manifest.json), so install must
fetch external source per rockspec `source` table. Audit mutable/insecure
source references. Zero Lua execution: static parse only.

Frame (live-verified 2026-12-25): https://luarocks.org/manifest.json
5,989 modules / 38,630 versions; rockspec-only latest stable = 1,415 eligible frame.
(Addendum 2026-12-25 pre-main: first probe mistakenly read manifest-5.1.json;
manifest.json sha256 cde85889... is the frozen frame. LuaRocks >=3.8 auto-
converts git://github.com to git+https, so A3 git plaintext applies only to
non-GitHub git:// hosts; pilot reclassified offline with fixed core.)
Rockspec URL: https://luarocks.org/<module>-<version>.rockspec
Upload date proxy: x-goog-generation header (microseconds epoch).

Definitions (frozen):
- VCS source: url scheme git+/hg+/svn+/bzr+/cvs+ or git:// or ends .git
  or contains github.com/... with tag/branch field.
- Track A hard mutable/insecure (headline):
  A1 VCS with `branch` field (moving ref), or VCS with no `tag` and no
     branch (unpinned HEAD), or tag in {master,main,HEAD,dev,develop,trunk}
  A2 archive URL referencing moving branch (refs/heads/, /archive/<moving>.,
     /tarball/<moving>, /zip/<moving>, codeload heads)
  A3 plaintext transport: http:// or ftp:// archive without md5;
     non-GitHub git:// (unauthenticated plaintext; github.com auto-converted to https by LuaRocks>=3.8)
- Track B (separate, NOT headline): non-VCS archive fetch without md5.
- Clean: tagged VCS over https/ssh, or https archive with md5, or https
  archive with version-pinned URL but no md5 is B not A.
- parse_error / fetch_error: separate leaf classes, never headline.
- Active subset: upload generation date >= 2025-01-01.
- Maintainer cluster: description.maintainer, else homepage host+owner,
  else module name.

Pilot gate (n=400 random from 1,415, seed 10451; NO relaxation):
frame >=1,000; parse+fetch error <=5%; Track A >=8%;
excl largest maintainer cluster >=6%; active subset Track A >=5%.
Any fail => NO-GO, no main census claim beyond pilot.

Main (if pilot passes): census all 1,415. Report headline Track A with
Wilson CI (census: no sampling error, CI for superpopulation only,
labelled), maintainer-cluster bootstrap, LOO largest cluster,
active/stale split, A1/A2/A3 decomposition, Track B separate,
Manski bounds over fetch/parse errors. Manual audit 80 cases all leaf
classes, full rockspec source table read per case, independent notes.
CLI rock-source-audit exit 1 Track A / 0 clean-or-B / 2 error
(--strict-b makes B exit 1).

Addendum 2026-12-25 post-R1-review (REVISE corrections; definitions
unchanged, implementation brought back to this spec):
- Parser fail-closed: unknown identifiers are unresolved -> parse_error,
  never substituted with the version string. Ternary locals, local
  table fields, if/else source.* assignments, :match/:gsub simple forms
  now evaluate exactly; commas/'..'/comment markers inside strings and
  block comments handled. Placeholder/local-path URLs (..., ., /home/...)
  are parse_error.
- MOVING set restored to the frozen {master,main,head,dev,develop,trunk}
  (implementation had drifted to add default/latest; no census case was
  affected, verified by reclassification).
- VCS schemes svn/hg/cvs/bzr:// and git@ scp-like added; codeload
  moving-branch archives without refs/heads/ counted; VCS-over-http
  (git+http etc.) is plaintext regardless of md5.
- Version ordering fixed (leading v, numeric segments, missing=0) and
  prerelease test is token-boundary based. Frame recomputed from the
  same frozen manifest snapshot: 1,415 -> 1,408 (19 added, 26 removed;
  several old picks were not the true latest stable). Pilot re-drawn
  seed 10451 from the corrected frame; gates unchanged, all pass.
- Maintainer cluster now maintainer else homepage host+owner else
  module, as frozen (was full homepage URL: 1,077 -> 818 clusters).
- Sensitivities added: git://github.com counted as plaintext, and
  branch-field-with-version-like-value reclassified clean.
