#!/usr/bin/env python3
"""DepRisk CLI — Dependency Maintainer Risk Radar."""
import sys
import click
from analyzers import analyze

FREE_LIMIT = 20
BANNER = """
╔══════════════════════════════════════════════╗
║  DepRisk — Dependency Risk Radar  v0.1.0   ║
║  Spot maintainer risk before it's too late  ║
╚══════════════════════════════════════════════╝"""
COLORS = {"CRITICAL": "red", "HIGH": "yellow", "MEDIUM": "cyan",
          "LOW": "green", "UNKNOWN": "white"}


@click.group()
def cli():
    """DepRisk: scan dependencies for maintainer risk."""


@cli.command()
@click.argument("path", default="requirements.txt")
@click.option("--format", "fmt", type=click.Choice(["table", "json"]), default="table")
@click.option("--pro-key", envvar="DEPRISK_PRO_KEY", default=None, help="Pro license key")
@click.option("--threshold", default=0, type=int, help="Min risk score to display")
def scan(path, fmt, pro_key, threshold):
    """Scan dependency file for maintainer risk signals."""
    click.echo(BANNER)
    is_pro = bool(pro_key)
    limit = 0 if is_pro else FREE_LIMIT
    if not is_pro:
        click.secho(f"  Free tier: first {FREE_LIMIT} deps. "
                    "Upgrade -> deprisk.dev/pro\n", fg="yellow")
    try:
        df = analyze(path, limit=limit)
    except FileNotFoundError:
        click.secho(f"File not found: {path}", fg="red")
        sys.exit(1)
    if df.empty:
        click.secho("No dependencies found.", fg="yellow")
        return
    if threshold:
        df = df[df["risk_score"] >= threshold]
    if fmt == "json":
        click.echo(df.to_json(orient="records", indent=2))
        return
    click.echo(f"{'Package':<30} {'Score':>5} {'Level':<10} Signals")
    click.echo("\u2500" * 80)
    stats = {"CRITICAL": 0, "HIGH": 0, "MEDIUM": 0, "LOW": 0}
    for _, row in df.iterrows():
        lv = row["risk_level"]
        stats[lv] = stats.get(lv, 0) + 1
        sigs = ", ".join(row["signals"]) if isinstance(row["signals"], list) else str(row["signals"])
        click.secho(f"{row['name']:<30} {row['risk_score']:>5} {lv:<10} {sigs}",
                    fg=COLORS.get(lv, "white"))
    click.echo("\u2500" * 80)
    click.echo(f"\n  {len(df)} deps scanned | "
               f"\U0001f534 {stats.get('CRITICAL',0)} critical | "
               f"\U0001f7e1 {stats.get('HIGH',0)} high | "
               f"\U0001f535 {stats.get('MEDIUM',0)} medium | "
               f"\U0001f7e2 {stats.get('LOW',0)} low")
    crits = df[df["risk_level"] == "CRITICAL"]
    if not crits.empty:
        click.secho(f"\n  {len(crits)} CRITICAL deps need immediate attention!", fg="red")
    if not is_pro:
        click.secho("\n  Pro: unlimited deps, trend tracking, Slack alerts, "
                    "PDF reports -> deprisk.dev/pro", fg="cyan")


@cli.command()
def version():
    """Show version."""
    click.echo("deprisk v0.1.0")


if __name__ == "__main__":
    cli()
