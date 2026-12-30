"""Write the replay report and its chart."""

import json
import time
from fractions import Fraction
from pathlib import Path

from . import fetch, rule

OUT = Path(__file__).resolve().parent.parent / "report"
TABLE_PERCENTS = (51, 55, 60, 65, 67, 70, 75, 80)
BLUE = "#1f5fbf"
ORANGE = "#b3541e"
INK = "#1a1a1a"
GRID = "#d9d9d9"


def _percent(share):
    return f"{float(share) * 100:.2f}%"


def _ada(amount):
    return f"{amount:,}"


def chart_svg(rows):
    """Draw both counts against the DRep threshold, as an SVG string."""
    left, top, width, height = 60, 40, 640, 260
    top_count = max(max(r["ratified_under"], r["expired_over"]) for r in rows)
    y_max = max(10, -(-top_count // 10) * 10)
    low, high = rows[0]["threshold"], rows[-1]["threshold"]

    def x(threshold):
        return left + float((threshold - low) / (high - low)) * width

    def y(count):
        return top + height - count / y_max * height

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 760 380" '
        f'font-family="Helvetica, Arial, sans-serif" font-size="13" role="img" '
        f'aria-label="Treasury withdrawals whose outcome differs at each DRep threshold">',
        '<rect width="760" height="380" fill="#ffffff"/>',
        f'<text x="{left}" y="22" font-size="15" font-weight="600" fill="{INK}">'
        'Treasury withdrawals whose outcome differs at each DRep threshold</text>',
    ]
    for count in range(0, y_max + 1, 10):
        parts.append(f'<line x1="{left}" x2="{left + width}" y1="{y(count):.1f}" y2="{y(count):.1f}" stroke="{GRID}"/>')
        parts.append(f'<text x="{left - 8}" y="{y(count) + 4:.1f}" text-anchor="end" fill="{INK}">{count}</text>')
    for row in rows:
        percent = int(row["threshold"] * 100)
        if percent % 5 == 0 or percent == 67:
            parts.append(f'<text x="{x(row["threshold"]):.1f}" y="{top + height + 20}" text-anchor="middle" fill="{INK}">{percent}%</text>')
    current = x(rule.DREP_THRESHOLD)
    parts.append(f'<line x1="{current:.1f}" x2="{current:.1f}" y1="{top}" y2="{top + height}" stroke="{INK}" stroke-dasharray="4 4"/>')
    parts.append(f'<text x="{current - 6:.1f}" y="{top + 12}" text-anchor="end" fill="{INK}">threshold today</text>')
    for key, colour, label in (
        ("ratified_under", BLUE, "Ratified, under the threshold when they closed"),
        ("expired_over", ORANGE, "Expired, at or over the threshold"),
    ):
        points = " ".join(f'{x(r["threshold"]):.1f},{y(r[key]):.1f}' for r in rows)
        parts.append(f'<polyline points="{points}" fill="none" stroke="{colour}" stroke-width="2"/>')
        for r in rows:
            parts.append(f'<rect x="{x(r["threshold"]) - 3:.1f}" y="{y(r[key]) - 3:.1f}" width="6" height="6" fill="{colour}"/>')
        legend_y = 350 if key == "ratified_under" else 370
        parts.append(f'<rect x="{left}" y="{legend_y - 9}" width="10" height="10" fill="{colour}"/>')
        parts.append(f'<text x="{left + 16}" y="{legend_y}" fill="{INK}">{label}</text>')
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def report_md(recs, mismatches, agreement, rows):
    """Write the report text from the checked numbers."""
    ratified = [r for r in recs if r["status"] == "ratified"]
    expired = [r for r in recs if r["status"] == "expired"]
    by_percent = {int(r["threshold"] * 100): r for r in rows}
    lowest = min(ratified, key=lambda r: r["drep_share"])
    stopped = [
        r for r in expired
        if r["drep_share"] >= rule.DREP_THRESHOLD and r["committee_share"] < rule.COMMITTEE_THRESHOLD
    ]
    fetched = json.loads((fetch.DATA / "fetched.json").read_text())
    day = time.strftime("%d %B %Y", time.gmtime(fetched["fetched_at_unix"])).lstrip("0")
    at75 = by_percent[75]
    lines = [
        "# Treasury withdrawals under other DRep thresholds",
        "",
        f"Data: {len(recs)} closed treasury withdrawals, epochs "
        f"{min(r['proposed_epoch'] for r in recs)} to {max(r['closed_epoch'] for r in recs)}, "
        f"read from the public Koios API on {day}.",
        "",
        "## Result",
        "",
        f"At a 75% DRep threshold, {at75['ratified_under']} of the {len(ratified)} ratified "
        f"treasury withdrawals had not reached the threshold when they closed. "
        f"They carry {_ada(at75['ratified_under_ada'])} ADA. "
        f"{at75['open_longer']} of them still had voting epochs left, so they could have gathered more votes.",
        "",
        "| DRep threshold | Ratified, under it when they closed | Of those, voting time left | ADA in those | Expired, at or over it | ADA in those |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for percent in TABLE_PERCENTS:
        row = by_percent[percent]
        name = f"{percent}% (today)" if Fraction(percent, 100) == rule.DREP_THRESHOLD else f"{percent}%"
        lines.append(
            f"| {name} | {row['ratified_under']} | {row['open_longer']} | "
            f"{_ada(row['ratified_under_ada'])} | {row['expired_over']} | {_ada(row['expired_over_ada'])} |")
    lines += [
        "",
        "![Outcomes that differ at each threshold](chart.svg)",
        "",
        f"The lowest DRep yes share among ratified withdrawals was {_percent(lowest['drep_share'])}. "
        f"Expired withdrawals with DRep support at or over 67%, stopped by the Constitutional Committee: {len(stopped)}.",
        "",
        "## How the rule was checked",
        "",
        f"The coded rule gives the real outcome for {len(recs) - len(mismatches)} of {len(recs)} withdrawals.",
        "",
        "The rule: DRep yes power divided by yes power plus no power is at least 67%, "
        "and at least two thirds of the seven committee members that did not abstain voted yes.",
        "",
        "The DRep share is rebuilt from single votes: each DRep's last vote, its voting power in the epoch the votes were counted, "
        "and whether it was active in that epoch. Koios's own totals are used only to check the result.",
        "",
        f"- Yes power agrees with Koios within 0.1% for {agreement['yes']} of {len(recs)} withdrawals.",
        f"- No power agrees within 0.1% for {agreement['no']} of {len(recs)}. The largest gap is {float(agreement['largest_no_gap']) * 100:.2f}%.",
        f"- The largest gap in the DRep yes share is {float(agreement['largest_share_gap']) * 100:.2f} percentage points.",
        "",
        "## Limits",
        "",
        "- Votes are held fixed. Under another threshold, voters and proposers would act differently.",
        "- A ratified action closes when it passes. Its share is the share at that moment, which is why the table counts the actions with voting time left.",
        "- Which DReps were active is rebuilt from certificates and votes. Two details of that rule were set by fit to Koios's totals, and the ledger code was not read. The no power still differs from Koios by up to the gap above.",
        "- The committee is counted as seven members for the whole period.",
        f"- The {len(recs)} withdrawals were submitted in {len({r['tx'] for r in recs})} transactions. Withdrawals submitted together are not independent decisions.",
        "",
        "## Run it",
        "",
        "```",
        "python3 -m govsim",
        "```",
        "",
        "The command uses the data stored in `data/`. Add `--fetch` to download it again.",
        "",
    ]
    if mismatches:
        lines += ["## Actions the rule does not explain", ""]
        lines += [f"- {r['id']}: {r['status']}, DRep share {_percent(r['drep_share'])}" for r in mismatches]
        lines.append("")
    return "\n".join(lines)


def write(recs, mismatches, agreement, rows):
    OUT.mkdir(exist_ok=True)
    (OUT / "chart.svg").write_text(chart_svg(rows))
    (OUT / "report.md").write_text(report_md(recs, mismatches, agreement, rows))
    return OUT / "report.md"
