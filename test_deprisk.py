"""DepRisk test suite — 9 test cases covering parsing, scoring, analysis."""
import json, pytest, pandas as pd
from pathlib import Path
import analyzers
from analyzers import parse_deps, score_pkg, _days_since, analyze, INCIDENTS


@pytest.fixture
def req_file(tmp_path):
    f = tmp_path / "requirements.txt"
    f.write_text("requests==2.31.0\nflask>=2.0\n# comment\npandas\nnumpy\n-e git+foo\n")
    return str(f)


@pytest.fixture
def pkg_json(tmp_path):
    f = tmp_path / "package.json"
    f.write_text(json.dumps({"dependencies": {"express": "^4.18", "lodash": "^4.17"},
                             "devDependencies": {"jest": "^29"}}))
    return str(f)


def test_parse_requirements(req_file):
    deps = parse_deps(req_file)
    names = [d["name"] for d in deps]
    assert names == ["requests", "flask", "pandas", "numpy"]
    assert all(d["eco"] == "pypi" for d in deps)


def test_parse_package_json(pkg_json):
    deps = parse_deps(pkg_json)
    names = [d["name"] for d in deps]
    assert set(names) == {"express", "lodash", "jest"}
    assert all(d["eco"] == "npm" for d in deps)


def test_score_critical_abandoned():
    meta = {"last_release_days": 800, "maintainers": 1, "version": "1.0.0"}
    r = score_pkg("some-pkg", meta)
    assert r["risk_score"] == 70
    assert r["risk_level"] == "CRITICAL"
    assert "bus-factor-1" in r["signals"]
    assert any("no-release" in s for s in r["signals"])
    assert r["recommendation"] == "immediate migration recommended"


def test_score_low_risk_healthy():
    meta = {"last_release_days": 10, "maintainers": 5, "version": "3.2.1"}
    r = score_pkg("healthy-pkg", meta)
    assert r["risk_score"] == 0
    assert r["risk_level"] == "LOW"
    assert r["signals"] == []


def test_score_known_incident():
    meta = {"last_release_days": 30, "maintainers": 3, "version": "6.0.0"}
    r = score_pkg("faker", meta)
    assert r["risk_score"] == 25
    assert r["risk_level"] == "MEDIUM"
    assert any("known-incident" in s for s in r["signals"])


def test_score_fetch_error():
    r = score_pkg("broken", {"error": True})
    assert r["risk_score"] == -1
    assert r["risk_level"] == "UNKNOWN"
    assert "fetch-failed" in r["signals"]


def test_score_high_risk_stale():
    meta = {"last_release_days": 400, "maintainers": 1, "version": "0.9"}
    r = score_pkg("stale-lib", meta)
    assert r["risk_score"] == 55  # 25 (stale) + 30 (bus-factor-1)
    assert r["risk_level"] == "HIGH"


def test_analyze_returns_sorted_df(req_file, monkeypatch):
    call_count = {"n": 0}
    def mock_fetch(name, eco):
        call_count["n"] += 1
        days = 800 if name == "requests" else 50
        return {"last_release_days": days, "maintainers": 1, "version": "1.0"}
    monkeypatch.setattr(analyzers, "fetch_meta", mock_fetch)
    df = analyze(req_file)
    assert isinstance(df, pd.DataFrame)
    assert len(df) == 4
    assert call_count["n"] == 4
    assert df.iloc[0]["name"] == "requests"  # highest risk first
    assert df.iloc[0]["risk_score"] > df.iloc[-1]["risk_score"]


def test_analyze_respects_limit(req_file, monkeypatch):
    def mock_fetch(name, eco):
        return {"last_release_days": 50, "maintainers": 3, "version": "2.0"}
    monkeypatch.setattr(analyzers, "fetch_meta", mock_fetch)
    df = analyze(req_file, limit=2)
    assert len(df) == 2


def test_days_since_recent():
    from datetime import datetime, timezone, timedelta
    yesterday = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()
    assert 0 <= _days_since(yesterday) <= 2


def test_days_since_empty():
    assert _days_since("") == 9999
