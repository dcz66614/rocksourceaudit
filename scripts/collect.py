import json, random, sys, time, urllib.request, urllib.error, hashlib, datetime
sys.path.insert(0, "src")
from rock_source_audit.core import audit_text, vkey, is_prerelease


def frame_from_manifest(man):
    out = []
    for mod, vs in man["repository"].items():
        cand = [v for v in vs if not is_prerelease(v)]
        if not cand:
            continue
        v = max(cand, key=vkey)
        if [i["arch"] for i in vs[v]] == ["rockspec"]:
            out.append({"module": mod, "version": v})
    return sorted(out, key=lambda x: x["module"])


def fetch_one(item):
    url = f"https://luarocks.org/{item['module']}-{item['version']}.rockspec"
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "rock-source-audit/0.2"})
            with urllib.request.urlopen(req, timeout=30) as r:
                raw = r.read()
                gen = r.headers.get("x-goog-generation")
                lastmod = r.headers.get("last-modified")
            text = raw.decode("utf-8", "replace")
            rec = {**item, "url_rockspec": url, "fetch_error": None,
                   "sha256": hashlib.sha256(raw).hexdigest(),
                   "upload_date": datetime.datetime.fromtimestamp(
                       int(gen) / 1e6, datetime.timezone.utc).date().isoformat() if gen else None,
                   "last_modified": lastmod, "text": text}
            rec.update(audit_text(text))
            rec["module"], rec["version"] = item["module"], item["version"]
            return rec
        except urllib.error.HTTPError as e:
            if e.code == 429:
                raise SystemExit("429 hard stop")
            if attempt == 2:
                return {**item, "url_rockspec": url, "fetch_error": f"http_{e.code}",
                        "leaf": "fetch_error", "track_a": False, "track_b": False}
        except Exception as e:
            if attempt == 2:
                return {**item, "url_rockspec": url, "fetch_error": str(e),
                        "leaf": "fetch_error", "track_a": False, "track_b": False}
        time.sleep(1 + attempt)


def main():
    mode = sys.argv[1]
    # Frozen manifest snapshot on disk (sha in summary); --refresh refetches it.
    if "--refresh" in sys.argv:
        req = urllib.request.Request("https://luarocks.org/manifest.json",
                                     headers={"User-Agent": "rock-source-audit/0.2"})
        raw = urllib.request.urlopen(req, timeout=60).read()
        open("data/manifest.json", "wb").write(raw)
    raw = open("data/manifest.json", "rb").read()
    man = json.loads(raw)
    fr = frame_from_manifest(man)
    sha = hashlib.sha256(raw).hexdigest()
    print("frame", len(fr), "manifest_sha", sha)
    json.dump({"frame": fr, "manifest_sha256": sha}, open("data/frame.json", "w"), indent=1)
    sample = random.Random(10451).sample(fr, 400) if mode == "pilot" else fr
    # Reuse cached rockspec texts (same module+version) and reclassify
    # offline with the current core; fetch only what is missing.
    cache = {}
    for path in ("results/main.json", "results/pilot.json"):
        try:
            for r in json.load(open(path)):
                if r.get("text"):
                    cache[(r["module"], r["version"])] = r
        except FileNotFoundError:
            pass
    recs, missing = [], []
    for item in sample:
        old = cache.get((item["module"], item["version"]))
        if old:
            rec = {k: old.get(k) for k in
                   ("module", "version", "url_rockspec", "fetch_error",
                    "sha256", "upload_date", "last_modified", "text")}
            rec.update(audit_text(old["text"]))
            rec["module"], rec["version"] = item["module"], item["version"]
            recs.append(rec)
        else:
            missing.append(item)
    print("cached", len(recs), "fetching", len(missing))
    if missing:
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(max_workers=8) as ex:
            recs.extend(ex.map(fetch_one, missing))
    order = {(x["module"], x["version"]): i for i, x in enumerate(sample)}
    recs.sort(key=lambda r: order[(r["module"], r["version"])])
    json.dump(recs, open(f"results/{mode}.json", "w"))
    from collections import Counter
    print(Counter(r["leaf"] for r in recs))


if __name__ == "__main__":
    main()
