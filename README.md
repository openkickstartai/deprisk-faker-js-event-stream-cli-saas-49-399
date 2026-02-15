# DepRisk — Dependency Maintainer Risk Radar 🛡️

> Detect the next faker.js / event-stream incident **before** it hits your production.

DepRisk scans your dependency files, queries package registries in real-time, and scores every dependency on **maintainer health** — bus-factor, release freshness, known incident history — so you can act before abandonment becomes an outage.

## 🚀 Quick Start

```bash
pip install -r requirements.txt

# Scan Python project
python deprisk.py scan requirements.txt

# Scan Node.js project
python deprisk.py scan package.json

# JSON output for CI pipelines
python deprisk.py scan requirements.txt --format json

# Only show high-risk deps
python deprisk.py scan requirements.txt --threshold 40

# Pro (unlimited deps)
DEPRISK_PRO_KEY=your-key python deprisk.py scan requirements.txt
```

## 📊 Why Pay for DepRisk?

| Pain Point | Cost Without DepRisk | With DepRisk |
|---|---|---|
| faker.js-style sabotage breaks CI | 4-8h eng time × $150/h = **$600-1200** per incident | **$0** — pre-warned, migrated |
| Abandoned dep blocks security audit | SOC2 remediation **$5K-50K** | Flagged months ahead |
| Bus-factor-1 dep dies silently | Emergency rewrite **$10K-30K** | Alternative suggested proactively |

**One prevented incident pays for 2+ years of Pro.**

## 💰 Pricing

| Feature | Free | Pro $49/mo | Enterprise $399/mo |
|---|:---:|:---:|:---:|
| Dependencies scanned | 20 | ∞ | ∞ |
| Risk scoring engine | ✅ | ✅ | ✅ |
| PyPI + npm registries | ✅ | ✅ | ✅ |
| Known incident database | ✅ | ✅ | ✅ |
| JSON / CI output | ✅ | ✅ | ✅ |
| Trend tracking over time | — | ✅ | ✅ |
| Slack / Teams alerts | — | ✅ | ✅ |
| GitHub Action PR comments | — | ✅ | ✅ |
| Alternative recommendations | — | ✅ | ✅ |
| PDF compliance reports | — | — | ✅ |
| JIRA integration | — | — | ✅ |
| SOC2 / ISO27001 audit trail | — | — | ✅ |
| Custom risk policies | — | — | ✅ |
| SSO + RBAC | — | — | ✅ |

## 🏗️ Architecture

```
requirements.txt ─┐
package.json ─────┤──▶ Parser ──▶ Registry API ──▶ Risk Scorer ──▶ Report
go.mod (soon) ────┘     │          (PyPI/npm)       (multi-signal)    │
                        └─ dep list                                   └─ table/json
```

## Risk Signals

- **bus-factor-1**: Single maintainer — one mass-deletion away from disaster
- **no-release-Nd**: No new release in N days (>2yr = critical)
- **known-incident**: Package has history of sabotage/takeover/abandonment
- **stale/aging**: Release cadence slowing down

## License

MIT (core) — Pro/Enterprise features require license key.
