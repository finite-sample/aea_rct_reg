"""Summarize the archived AEA trials without rewriting the original codes."""

import csv
import json
import re
from collections import Counter, defaultdict
from datetime import date
from itertools import accumulate
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parent
PLANNED = "Sample size: planned number of observations"
START = date(2010, 1, 1)
# Require agreement with the entire source entry. An optional trailing
# word is a literal label, never a multiplier inferred from its first letter.
COUNT = re.compile(r"([1-9]\d*|[1-9]\d{0,2}(?:,\d{3})+)(?: ([a-z-]+))?\.?")


def unique(rows, key):
    indexed = {}
    for row in rows:
        trial = row[key]
        if not trial or not trial.strip():
            raise ValueError("Missing trial ID")
        if trial in indexed and indexed[trial] != row:
            raise ValueError(f"Conflicting trial ID {trial!r}")
        indexed[trial] = row
    return indexed


def sample_size(text, saved, review=None):
    """Keep the original value available even when it needs review."""
    text = text.strip()
    if review is not None:
        n = int(review["observations"])
        if review["planned"] != text or n <= 0 or not review["reason"].strip():
            raise ValueError(f"Invalid or stale review for {review['RCT_ID']}")
        return n, review["unit"], "reviewed"
    if not saved:
        return None, "", "uncoded"
    match = COUNT.fullmatch(text.lower())
    scales = {"hundred", "thousand", "million", "billion", "m", "k"}
    if match and match[2] not in scales:
        n = int(match[1].replace(",", ""))
        if n == float(saved):
            unit = match[2] or ""
            if unit in {"approximately", "invited", "total"}:
                unit = ""
            return n, unit, "matched"
    return None, "", "needs review"


def load(root=ROOT):
    with (root / "trials.json").open(encoding="utf8") as f:
        records = unique(json.load(f).values(), "RCT ID")
    with (root / "trials.csv").open(encoding="utf8", newline="") as f:
        codes = unique(csv.DictReader(f), "RCT_ID")
    review_file = root / "sample_size_reviews.csv"
    with review_file.open(encoding="utf8", newline="") as f:
        reviews = unique(csv.DictReader(f), "RCT_ID")
    if records.keys() != codes.keys() or not reviews.keys() <= records.keys():
        raise ValueError("Trial IDs differ across source and coding files")

    trials = []
    for trial, row in records.items():
        planned = row[PLANNED]
        code = codes[trial]
        # The archived CSV exported NA, n/a and N/A as empty fields.
        archived = code["Planned_Observations"]
        missing = planned in {"NA", "N/A", "n/a"} and not archived
        if planned != archived and not missing:
            raise ValueError(f"Planned observations differ for {trial}")
        saved = code["sample_size"]
        n, label, status = sample_size(planned, saved, reviews.get(trial))
        trials.append(
            {
                "RCT_ID": trial,
                "start": date.fromisoformat(row["Start date"]),
                "countries": {c["Country"] for c in row.get("Countries", [])},
                "planned": planned,
                "saved": saved,
                "observations": n,
                "unit": label,
                "coding": status,
            }
        )
    return trials


def starts(trials):
    counts = Counter(t["start"] for t in trials if t["start"] >= START)
    days = sorted(counts)
    return days, list(accumulate(counts[d] for d in days))


def countries(trials):
    located = [t["countries"] for t in trials if t["countries"]]
    counts = Counter(c for group in located for c in group)
    return counts, len(located), sum(len(group) > 1 for group in located)


def by_unit(trials):
    groups = defaultdict(list)
    for row in trials:
        if row["unit"] and row["observations"]:
            groups[row["unit"]].append(row["observations"])
    return sorted(
        ((label, len(ns), median(ns)) for label, ns in groups.items()),
        key=lambda row: (-row[1], row[0]),
    )


def plot_starts(trials):
    import matplotlib.dates as mdates
    import matplotlib.pyplot as plt
    from matplotlib.ticker import StrMethodFormatter

    days, counts = starts(trials)
    fig, ax = plt.subplots(figsize=(9, 4.5), layout="constrained")
    color = "#185d78"
    ax.step(days, counts, where="post", color=color, linewidth=2)
    ax.set_title(
        f"Trials by planned start date from {START.year} onward",
        loc="left",
        fontsize=15,
        pad=15,
    )
    ax.set_ylabel("Cumulative number of distinct trials")
    ax.set_ylim(bottom=0, top=counts[-1] * 1.11)
    ax.margins(x=0.02)
    ax.set_axisbelow(True)
    ax.grid(axis="y", color="#dddddd", linewidth=0.7)
    ax.yaxis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))
    ax.xaxis.set_major_locator(mdates.YearLocator(2))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.tick_params(length=0, pad=6)
    ax.scatter(days[-1], counts[-1], color=color, s=22)
    ax.annotate(
        f"{counts[-1]:,}",
        (days[-1], counts[-1]),
        xytext=(0, 10),
        textcoords="offset points",
        ha="right",
        color=color,
        weight="bold",
    )
    return fig


if __name__ == "__main__":
    figure = plot_starts(load())
    figure.savefig(ROOT / "cumulative_rows_by_start_date.png", dpi=160)
