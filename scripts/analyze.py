import json, collections, math, random, re
from urllib.parse import urlparse


def wilson(k, n):
    if n == 0:
        return [0, 0]
    p = k / n
    z = 1.96
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [max(0, c - h), min(1, c + h)]


def cluster(x):
    """Frozen spec: maintainer, else homepage host+owner, else module."""
    if x.get("maintainer"):
        return "maintainer:" + x["maintainer"].strip().lower()
    hp = x.get("homepage") or ""
    u = urlparse(hp if "://" in hp else "https://" + hp)
    if u.hostname:
        parts = [p for p in u.path.split("/") if p]
        owner = parts[0].lower() if parts else ""
        return f"homepage:{u.hostname.lower()}/{owner}"
    return "module:" + x["module"]


def summ(recs):
    elig = [r for r in recs if r["leaf"] not in ("parse_error", "fetch_error")]
    a = sum(r["track_a"] for r in elig)
    n = len(elig)
    act = [r for r in elig if (r.get("upload_date") or "") >= "2025-01-01"]
    stale = [r for r in elig if (r.get("upload_date") or "9999") < "2025-01-01"]
    reasons = collections.Counter(rn for r in elig for rn in r.get("reasons", []))
    cl = collections.Counter(cluster(r) for r in elig)
    top = cl.most_common(1)[0]
    sub = [r for r in elig if cluster(r) != top[0]]
    by = {}
    for r in elig:
        by.setdefault(cluster(r), []).append(r)
    keys = list(by)
    rng = random.Random(10451)
    boots = []
    for _ in range(2000):
        flat = [r for g in (by[rng.choice(keys)] for _ in keys) for r in g]
        boots.append(sum(r["track_a"] for r in flat) / len(flat))
    boots.sort()
    # sensitivities (same denominator scale as headline)
    gh_git = [r for r in elig if re.match(r"git://(www\.)?github\.com/", (r.get("url") or "").lower())]
    gh_git_clean = [r for r in gh_git if not r["track_a"]]
    branch_versionlike = [r for r in elig if "A1_vcs_branch" in r.get("reasons", [])
                          and re.fullmatch(r"v?\d+(\.\d+)*", (r.get("branch") or "").strip())]
    def rate(rows):
        return {"n": len(rows), "track_a": sum(r["track_a"] for r in rows),
                "rate": sum(r["track_a"] for r in rows) / len(rows) if rows else 0,
                "reasons": dict(collections.Counter(
                    rn for r in rows for rn in r.get("reasons", [])))}
    return {"n_total": len(recs), "eligible": n, "track_a": a,
            "headline": a / n if n else 0,
            "wilson95_superpopulation": wilson(a, n),
            "cluster_ci95": [boots[50], boots[1949]], "clusters": len(by),
            "leaf": dict(collections.Counter(r["leaf"] for r in recs)),
            "reasons": dict(reasons),
            "active": rate(act), "stale": rate(stale),
            "active_n": len(act), "active_a": sum(r["track_a"] for r in act),
            "active_rate": sum(r["track_a"] for r in act) / len(act) if act else 0,
            "stale_n": len(stale),
            "stale_rate": sum(r["track_a"] for r in stale) / len(stale) if stale else 0,
            "largest_cluster": [top[0], top[1]],
            "loo_rate": sum(r["track_a"] for r in sub) / len(sub),
            "track_b": sum(r["track_b"] for r in elig),
            "manski": [a / len(recs), (a + len(recs) - n) / len(recs)],
            "sensitivities": {
                "git_github_plaintext_if_counted": {
                    "git_github_total": len(gh_git),
                    "currently_clean_or_b": len(gh_git_clean),
                    "headline_if_counted": (a + len(gh_git_clean)) / n if n else 0},
                "branch_field_versionlike_value": {
                    "n": len(branch_versionlike),
                    "headline_if_reclassified_clean":
                        (a - len([r for r in branch_versionlike
                                  if set(r["reasons"]) == {"A1_vcs_branch"}])) / n if n else 0}}}


if __name__ == "__main__":
    pilot = json.load(open("results/pilot.json"))
    main = json.load(open("results/main.json"))
    frame = json.load(open("data/frame.json"))
    out = {"pilot": summ(pilot), "main": summ(main),
           "frame": len(frame["frame"]),
           "manifest_sha256": frame["manifest_sha256"],
           "date": "2026-12-25",
           "revision": "R2 post-review corrections (see SPEC_FREEZE addendum)"}
    try:
        au = json.load(open("results/manual_audit.json"))
        out["audit"] = {"n": len(au), "agree": sum(x["agree"] for x in au),
                        "leaf": dict(collections.Counter(x["leaf"] for x in au))}
    except FileNotFoundError:
        pass
    json.dump(out, open("summary.json", "w"), indent=1)
    print(json.dumps(out, indent=1))
