"""Static rockspec source audit. No Lua execution.

Fail-closed static evaluation: string literals, long-bracket strings,
local variables (including concat, alias, simple ternary and table
literals), the global ``version``/``package`` strings, a small set of
``:match``/``:gsub`` forms, and simple if/else assignments.  Any
expression we cannot evaluate exactly is *unresolved* and makes the
record a parse_error; unknown identifiers are never substituted.
"""
import re

# Frozen SPEC_FREEZE moving-ref set (R1 fix: no default/latest drift).
MOVING = {"master", "main", "head", "dev", "develop", "trunk"}

_STR = r'''"(?:[^"\\]|\\.)*"|'(?:[^'\\]|\\.)*'|\[(=*)\[.*?\]\1\]'''


def _scan_string(text, i):
    """If a Lua string starts at i, return (value, end_index) else None."""
    c = text[i]
    if c in "\"'":
        j = i + 1
        while j < len(text):
            if text[j] == "\\":
                j += 2
                continue
            if text[j] == c:
                raw = text[i + 1:j]
                val = (raw.replace('\\"', '"').replace("\\'", "'")
                       .replace("\\\\", "\\").replace("\\n", "\n")
                       .replace("\\t", "\t"))
                return val, j + 1
            j += 1
        return None
    m = re.match(r"\[(=*)\[", text[i:])
    if m:
        close = "]" + m.group(1) + "]"
        k = text.find(close, i + m.end())
        if k < 0:
            return None
        val = text[i + m.end():k]
        if val.startswith("\n"):
            val = val[1:]
        return val, k + len(close)
    return None


def _strip_comments(text):
    """Remove Lua comments, respecting quoted and long-bracket strings."""
    out, i, n = [], 0, len(text)
    while i < n:
        s = _scan_string(text, i)
        if s:
            out.append(text[i:s[1]])
            i = s[1]
            continue
        if text.startswith("--", i):
            m = re.match(r"--\[(=*)\[", text[i:])
            if m:
                close = "]" + m.group(1) + "]"
                k = text.find(close, i + m.end())
                i = n if k < 0 else k + len(close)
            else:
                k = text.find("\n", i)
                i = n if k < 0 else k
            out.append(" ")
            continue
        out.append(text[i])
        i += 1
    return "".join(out)


def _table(text, name):
    m = re.search(r"(?m)^\s*" + re.escape(name) + r"\s*=\s*\{", text)
    if not m:
        return None
    i = m.end() - 1
    depth, j = 0, i
    while j < len(text):
        s = _scan_string(text, j)
        if s:
            j = s[1]
            continue
        if text[j] == "{":
            depth += 1
        elif text[j] == "}":
            depth -= 1
            if depth == 0:
                return text[i + 1:j]
        j += 1
    return None


def _split_top(expr, sep=".."):
    """Split on sep at paren/bracket depth 0, outside strings."""
    parts, depth, start, i = [], 0, 0, 0
    while i < len(expr):
        s = _scan_string(expr, i)
        if s:
            i = s[1]
            continue
        c = expr[i]
        if c in "({[":
            depth += 1
        elif c in ")}]":
            depth -= 1
        elif depth == 0 and expr.startswith(sep, i):
            # '..' must not be part of '...' or a number like 1..2 handled by Lua too
            parts.append(expr[start:i])
            i += len(sep)
            start = i
            continue
        i += 1
    parts.append(expr[start:])
    return parts


def _field_expr(table, name):
    """Raw expression for `name = <expr>` in a table body, or None.

    Expression ends at a top-level comma/semicolon or the table end;
    commas and '..' inside strings do not truncate it (R1 fix).
    """
    if table is None:
        return None
    m = re.search(r"(?<![\w.])" + re.escape(name) + r"\s*=\s*", table)
    if not m:
        return None
    i, depth = m.end(), 0
    while i < len(table):
        s = _scan_string(table, i)
        if s:
            i = s[1]
            continue
        c = table[i]
        if c in "({[":
            depth += 1
        elif c in ")}]":
            if depth == 0:
                break
            depth -= 1
        elif depth == 0 and c in ",;":
            break
        i += 1
    return table[m.end():i].strip()


class _Unresolved(Exception):
    pass


def _eval(expr, env):
    """Evaluate a static Lua string expression or raise _Unresolved.

    Returns str, or None for a literal nil.
    """
    expr = expr.strip()
    if not expr:
        raise _Unresolved(expr)
    if expr == "nil":
        return None
    # ternary: <cond> and <a> or <b>, cond = ident (==|~=) "lit"
    m = re.match(r"^\(?\s*([A-Za-z_][\w.]*)\s*(==|~=)\s*(\"[^\"]*\"|'[^']*')\s*\)?\s+and\s+(.+?)\s+or\s+(.+)$",
                 expr, flags=re.S)
    if m:
        var, op, lit, a, b = m.groups()
        if var not in env or not isinstance(env[var], str):
            raise _Unresolved(expr)
        eq = env[var] == lit[1:-1]
        take_a = eq if op == "==" else not eq
        return _eval(a if take_a else b, env)
    parts = _split_top(expr)
    if len(parts) > 1:
        vals = [_eval(p, env) for p in parts]
        if any(v is None for v in vals):
            raise _Unresolved(expr)
        return "".join(vals)
    if expr.startswith("(") and expr.endswith(")"):
        return _eval(expr[1:-1], env)
    s = _scan_string(expr, 0)
    if s and s[1] == len(expr):
        return s[0]
    # ident:match('...') / ident:gsub('...','...')  (simple forms only)
    m = re.match(r"^([A-Za-z_][\w.]*)\s*:\s*(match|gsub)\s*\((.*)\)$", expr, flags=re.S)
    if m:
        var, fn, argstr = m.groups()
        if var not in env or not isinstance(env[var], str):
            raise _Unresolved(expr)
        args = [_eval(a, env) for a in _split_top(argstr, ",")]
        base = env[var]
        if fn == "match" and len(args) == 1:
            pat = args[0]
            # support ^(.-)<sep> and ^(.*)<sep> capture forms
            mm = re.match(r"^\^\(\.-?\)(.+)$", pat)
            if mm:
                sep = mm.group(1).replace("%-", "-").replace("%", "")
                return base.split(sep)[0] if sep in base else base
            raise _Unresolved(expr)
        if fn == "gsub" and len(args) == 2:
            pat, rep = args
            if pat == "^":
                return rep + base
            mm = re.match(r"^\^\(\.\*\)%?-", pat)  # ^(.*)-.-$ / ^(.*)%-.-$ style
            if mm and rep == "%1":
                return base.rpartition("-")[0] if "-" in base else base
            raise _Unresolved(expr)
        raise _Unresolved(expr)
    # plain identifier or table field ident.field
    if re.match(r"^[A-Za-z_]\w*(\.[A-Za-z_]\w*)?$", expr):
        if expr in env:
            return env[expr]
        raise _Unresolved(expr)
    raise _Unresolved(expr)


def _eval_table_literal(expr, env, prefix):
    """local git = { user = "...", tag = <expr> } -> env['git.user']=..."""
    body = expr.strip()
    if not (body.startswith("{") and body.endswith("}")):
        return False
    body = body[1:-1]
    for m in re.finditer(r"(?<![\w.])([A-Za-z_]\w*)\s*=\s*", body):
        sub = _field_expr(body, m.group(1))
        try:
            env[prefix + "." + m.group(1)] = _eval(sub, env)
        except _Unresolved:
            pass
    return True


def _environment(text):
    """Collect locals and top-level package/version by static evaluation."""
    env = {}
    # iterate to fixpoint so order/alias/concat chains resolve
    assigns = []
    for m in re.finditer(r"(?m)^\s*local\s+([A-Za-z_]\w*)\s*=\s*", text):
        rest = text[m.end():]
        if rest.startswith("{"):
            depth, j = 0, 0
            while j < len(rest):
                sc = _scan_string(rest, j)
                if sc:
                    j = sc[1]; continue
                if rest[j] == "{":
                    depth += 1
                elif rest[j] == "}":
                    depth -= 1
                    if depth == 0:
                        j += 1; break
                j += 1
            assigns.append((m.group(1), rest[:j]))
        else:
            assigns.append((m.group(1), rest.split("\n")[0].strip()))
    for m in re.finditer(r"(?m)^\s*(package|version|rockspec_format)\s*=\s*(.+?)\s*$", text):
        assigns.append((m.group(1), m.group(2)))
    for _ in range(6):
        progress = False
        for name, expr in assigns:
            if name in env and isinstance(env[name], str):
                continue
            if expr.strip().startswith("{"):
                if _eval_table_literal(expr, env, name):
                    env.setdefault(name, {})
                    progress = True
                continue
            try:
                val = _eval(expr, env)
            except _Unresolved:
                continue
            if val is not None and env.get(name) != val:
                env[name] = val
                progress = True
        if not progress:
            break
    return env


def _apply_conditionals(text, env, fields):
    """Simple if/else assignments: source.tag = ..., local url = ..."""
    pat = re.compile(
        r"if\s+([A-Za-z_]\w*)\s*(==|~=)\s*(\"[^\"]*\"|'[^']*')\s+then\s+(.*?)(?:\belse\b(.*?))?\bend\b",
        re.S)
    for m in pat.finditer(text):
        var, op, lit, then_body, else_body = m.groups()
        if var not in env or not isinstance(env[var], str):
            continue
        eq = env[var] == lit[1:-1]
        body = then_body if (eq if op == "==" else not eq) else (else_body or "")
        for am in re.finditer(r"(?:source\.(\w+)|([A-Za-z_]\w*))\s*=\s*([^\n;]+)", body):
            target = am.group(1) or am.group(2)
            try:
                val = _eval(am.group(3).strip(), env)
            except _Unresolved:
                continue
            if am.group(1):
                fields[target] = val
            else:
                env[target] = val
    return fields


def parse_rockspec(text):
    t = _strip_comments(text)
    env = _environment(t)
    src = _table(t, "source")
    desc = _table(t, "description")
    fields, unresolved = {}, []
    for name in ("url", "tag", "branch", "md5"):
        expr = _field_expr(src, name)
        if expr is None:
            fields[name] = None
            continue
        try:
            fields[name] = _eval(expr, env)
        except _Unresolved:
            fields[name] = None
            unresolved.append(name)
    # conditional source.* / local assignments may fill url/tag/branch
    before = dict(fields)
    _apply_conditionals(t, env, fields)
    if fields.get("url") is None and "url" in env and isinstance(env["url"], str):
        fields["url"] = env["url"]
    if fields != before:
        unresolved = [u for u in unresolved if fields.get(u) is None]
    homepage = None
    hexpr = _field_expr(desc, "homepage")
    if hexpr is not None:
        try:
            homepage = _eval(hexpr, env)
        except _Unresolved:
            homepage = None
    maintainer = None
    mexpr = _field_expr(desc, "maintainer")
    if mexpr is not None:
        try:
            maintainer = _eval(mexpr, env)
        except _Unresolved:
            maintainer = None
    return {"package": env.get("package") if isinstance(env.get("package"), str) else None,
            "version": env.get("version") if isinstance(env.get("version"), str) else None,
            "rockspec_format": env.get("rockspec_format") if isinstance(env.get("rockspec_format"), str) else None,
            "url": fields.get("url"), "tag": fields.get("tag"),
            "branch": fields.get("branch"), "md5": fields.get("md5"),
            "maintainer": maintainer, "homepage": homepage,
            "unresolved_fields": unresolved, "source_table": src}


def classify(p):
    url = (p.get("url") or "").strip()
    if p.get("unresolved_fields") or not url or not re.match(r"(?:[a-z][a-z0-9+._-]*://|git@[^:]+:|[\w-]+\.[a-z]{2,}/)", url.lower()):
        return {"leaf": "parse_error", "track_a": False, "track_b": False,
                "reasons": ["unresolved:" + ",".join(p["unresolved_fields"])]
                if p.get("unresolved_fields") else ["no_source_url"]}
    low = url.lower()
    reasons = []
    is_archive = bool(re.search(r"\.(zip|tar\.gz|tgz|tar\.bz2|tar\.xz|tar)(\?|$)", low))
    is_vcs = (bool(re.match(r"(git|hg|svn|bzr|cvs)[+_]", low))
              or bool(re.match(r"(git|hg|svn|bzr|cvs)://", low))
              or bool(re.match(r"git@[^:]+:", low))
              or low.rstrip("/").endswith(".git")
              or bool(p.get("tag") or p.get("branch"))) and not is_archive
    moving = "|".join(sorted(MOVING))
    moving_archive = bool(re.search(
        r"(refs/heads/"
        r"|/(?:archive|tarball|zip)/(" + moving + r")(?:[./?]|$)"
        r"|codeload\.github\.com/[^/]+/[^/]+/(?:zip|tar\.gz)/(?:refs/heads/)?(" + moving + r")(?:[./?]|$)"
        r"|raw\.githubusercontent\.com/[^/]+/[^/]+/(" + moving + r")/)", low))
    if is_vcs:
        if p.get("branch"):
            reasons.append("A1_vcs_branch")
        elif not p.get("tag"):
            reasons.append("A1_vcs_unpinned_head")
        elif p["tag"].strip().lower() in MOVING:
            reasons.append("A1_vcs_moving_tag")
    if moving_archive:
        reasons.append("A2_moving_archive")
    if re.match(r"git://", low) and not re.match(r"git://(www\.)?github\.com/", low):
        reasons.append("A3_git_plaintext_non_github")
    # VCS over http is plaintext regardless of md5 (md5 applies to archives)
    if re.match(r"(git|hg|svn|bzr|cvs)\+http://", low):
        reasons.append("A3_vcs_plaintext_http")
    elif (low.startswith("http://") or low.startswith("ftp://")) and not p.get("md5"):
        reasons.append("A3_plaintext_no_md5")
    track_a = bool(reasons)
    track_b = (not is_vcs) and (not p.get("md5")) and not track_a
    if track_b:
        reasons.append("B_archive_no_md5")
    leaf = "track_a" if track_a else ("track_b" if track_b else "clean")
    return {"leaf": leaf, "track_a": track_a, "track_b": track_b,
            "reasons": reasons, "is_vcs": is_vcs}


def audit_text(text):
    p = parse_rockspec(text)
    c = classify(p)
    return {**p, **c}


_PRERELEASE = {"scm", "dev", "alpha", "beta", "rc", "pre", "snapshot",
               "git", "master", "main", "head"}


def is_prerelease(version):
    """Token-boundary prerelease test (R1 fix: no bare substring match).

    Tokens are split on non-alphanumerics; a token counts if it is a
    prerelease word, a prerelease word with trailing digits (rc1), or
    digits fused with a prerelease word (0rc1, 1beta).
    """
    base = version.rpartition("-")[0] or version
    for tok in re.split(r"[^a-z0-9]+", base.lower()):
        if not tok:
            continue
        if tok in _PRERELEASE:
            return True
        if re.fullmatch(r"(alpha|beta|rc|pre|dev|scm)\d+", tok):
            return True
        if re.fullmatch(r"\d+(alpha|beta|rc|pre|dev)\d*", tok):
            return True
    return False


def vkey(version):
    """Version ordering key (R1 fix).

    Leading 'v' stripped; numeric segments compare numerically and
    outrank alphabetic ones at the same position; missing segments
    count as 0, so 2.0 > v0.1 and 1.0 == 1.0.0 < 1.0.1.
    """
    base, _, rev = version.rpartition("-")
    if not base:
        base, rev = version, ""
    base = re.sub(r"^[vV](?=\d)", "", base)
    segs = []
    for p in re.split(r"[._]", base):
        if p.isdigit():
            segs.append((1, int(p), ""))
        elif p:
            # fused like 0rc1: numeric head then alpha tail
            m = re.match(r"^(\d+)([a-z].*)$", p.lower())
            if m:
                segs.append((1, int(m.group(1)), ""))
                segs.append((0, 0, m.group(2)))
            else:
                segs.append((0, 0, p.lower()))
    while len(segs) < 6:
        segs.append((1, 0, ""))
    return (segs, int(rev) if rev.isdigit() else 0)
