import argparse, json, sys, urllib.request
from .core import audit_text, vkey, is_prerelease


def manifest_entry(module, version=None):
    """Return (version, archs) for module from the live manifest.

    archs is the manifest arch list, e.g. ['rockspec'] for rockspec-only
    or ['rockspec', 'src'] when a .src.rock exists (R1 fix: the CLI now
    checks this instead of assuming rockspec-only).
    """
    req = urllib.request.Request("https://luarocks.org/manifest.json",
                                 headers={"User-Agent": "rock-source-audit/0.2"})
    man = json.loads(urllib.request.urlopen(req, timeout=30).read())
    vs = man["repository"].get(module)
    if not vs:
        raise KeyError(module)
    if version is None:
        cand = [v for v in vs if not is_prerelease(v)]
        if not cand:
            raise KeyError(module + " (no stable version)")
        version = max(cand, key=vkey)
    if version not in vs:
        raise KeyError(f"{module}@{version}")
    return version, [i["arch"] for i in vs[version]]


def fetch(module, version=None):
    version, archs = manifest_entry(module, version)
    url = f"https://luarocks.org/{module}-{version}.rockspec"
    req = urllib.request.Request(url, headers={"User-Agent": "rock-source-audit/0.2"})
    text = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "replace")
    return text, url, version, archs


def main(argv=None):
    ap = argparse.ArgumentParser(prog="rock-source-audit")
    ap.add_argument("target", help="module[@version] or path to .rockspec")
    ap.add_argument("--strict-b", action="store_true")
    a = ap.parse_args(argv)
    archs = None
    try:
        if a.target.endswith(".rockspec"):
            text = open(a.target, encoding="utf-8", errors="replace").read()
            src = a.target
        else:
            mod, _, ver = a.target.partition("@")
            text, src, _version, archs = fetch(mod, ver or None)
    except Exception as e:
        print(json.dumps({"leaf": "fetch_error", "error": str(e)}))
        return 2
    r = audit_text(text)
    r.pop("source_table", None)
    r["source"] = src
    if archs is not None:
        r["manifest_archs"] = archs
        r["rockspec_only"] = archs == ["rockspec"]
        if not r["rockspec_only"]:
            r["note"] = ("not rockspec-only: a mirrored rock exists, so the "
                         "external source reference may not be fetched")
    print(json.dumps(r, indent=2))
    if r["leaf"] == "parse_error":
        return 2
    if r["track_a"] or (a.strict_b and r["track_b"]):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
