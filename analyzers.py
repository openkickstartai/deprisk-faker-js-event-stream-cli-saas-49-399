"""DepRisk core: dependency parsing, registry fetching, risk scoring."""
import re, json, httpx, pandas as pd
from datetime import datetime, timezone
from pathlib import Path

INCIDENTS = {
    "faker": "sabotage-2022", "colors": "sabotage-2022",
    "event-stream": "takeover-2018", "ua-parser-js": "hijack-2021",
    "node-ipc": "protestware-2022", "left-pad": "unpublished-2016",
    "core-js": "burnout-risk", "node-forge": "abandoned-period",
}


def parse_deps(path: str) -> list[dict]:
    p = Path(path)
    if p.name == "package.json":
        data = json.loads(p.read_text())
        return [{"name": n, "eco": "npm"}
                for s in ("dependencies", "devDependencies")
                for n in data.get(s, {})]
    deps = []
    for line in p.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith(("#", "-")):
            m = re.match(r"^([a-zA-Z0-9_.-]+)", line)
            if m:
                deps.append({"name": m.group(1), "eco": "pypi"})
    return deps


def _days_since(iso_str: str) -> int:
    if not iso_str:
        return 9999
    dt = datetime.fromisoformat(iso_str.replace("Z", "+00:00"))
    return (datetime.now(timezone.utc) - dt).days


def fetch_meta(name: str, eco: str) -> dict:
    try:
        if eco == "pypi":
            r = httpx.get(f"https://pypi.org/pypi/{name}/json", timeout=8)
            if r.status_code != 200:
                return {"error": True}
            d = r.json()
            info, rels = d["info"], sorted(d.get("releases", {}).keys())
            last_upload = ""
            if rels:
                files = d["releases"].get(rels[-1], [])
                if files:
                    last_upload = files[-1].get("upload_time_iso_8601", "")
            authors = set(filter(None, [info.get("author"), info.get("maintainer")]))
            return {"last_release_days": _days_since(last_upload),
                    "maintainers": max(len(authors), 1),
                    "version": info.get("version", "")}
        r = httpx.get(f"https://registry.npmjs.org/{name}", timeout=8)
        if r.status_code != 200:
            return {"error": True}
        d = r.json()
        modified = d.get("time", {}).get("modified", "")
        return {"last_release_days": _days_since(modified),
                "maintainers": max(len(d.get("maintainers", [])), 1),
                "version": d.get("dist-tags", {}).get("latest", "")}
    except Exception:
        return {"error": True}


def score_pkg(name: str, meta: dict) -> dict:
    if meta.get("error"):
        return {"name": name, "risk_score": -1, "risk_level": "UNKNOWN",
                "signals": ["fetch-failed"], "recommendation": "manual review needed"}
    score, signals = 0, []
    days = meta.get("last_release_days", 0)
    if days > 730:
        score += 40; signals.append(f"no-release-{days}d")
    elif days > 365:
        score += 25; signals.append(f"stale-{days}d")
    elif days > 180:
        score += 10; signals.append(f"aging-{days}d")
    m = meta.get("maintainers", 1)
    if m <= 1:
        score += 30; signals.append("bus-factor-1")
    elif m <= 2:
        score += 10; signals.append(f"bus-factor-{m}")
    base = name.split("/")[-1].lower()
    if base in INCIDENTS:
        score += 25; signals.append(f"known-incident:{INCIDENTS[base]}")
    level = ("CRITICAL" if score >= 60 else "HIGH" if score >= 40
             else "MEDIUM" if score >= 20 else "LOW")
    recs = {"CRITICAL": "immediate migration recommended",
            "HIGH": "evaluate alternatives urgently",
            "MEDIUM": "monitor closely", "LOW": "routine monitoring"}
    return {"name": name, "risk_score": score, "risk_level": level,
            "signals": signals, "recommendation": recs[level],
            "version": meta.get("version", ""), "maintainers": m}


def analyze(path: str, limit: int = 0) -> pd.DataFrame:
    deps = parse_deps(path)
    if limit:
        deps = deps[:limit]
    results = []
    for dep in deps:
        meta = fetch_meta(dep["name"], dep["eco"])
        result = score_pkg(dep["name"], meta)
        result["ecosystem"] = dep["eco"]
        results.append(result)
    df = pd.DataFrame(results)
    if not df.empty:
        df = df.sort_values("risk_score", ascending=False).reset_index(drop=True)
    return df
