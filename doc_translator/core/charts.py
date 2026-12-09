"""Matplotlib charts built from history records."""
from collections import Counter, defaultdict
from datetime import datetime

from matplotlib.figure import Figure

BLUE, ORANGE, GREEN = "#3b6ea5", "#e08a2b", "#3f9b6b"


def _empty(title):
    fig = Figure(figsize=(6, 3.4))
    ax = fig.subplots()
    ax.text(0.5, 0.5, "No data yet", ha="center", va="center")
    ax.set_title(title)
    ax.set_axis_off()
    return fig


def jobs_per_day(records):
    if not records:
        return _empty("Translations per day")
    c = Counter(datetime.fromisoformat(r["created_at"]).date() for r in records)
    days = sorted(c)
    fig = Figure(figsize=(6, 3.4))
    ax = fig.subplots()
    ax.bar([d.strftime("%m-%d") for d in days], [c[d] for d in days], color=BLUE)
    ax.set_ylabel("Jobs")
    ax.set_title("Translations per day")
    ax.tick_params(axis="x", rotation=60)
    fig.tight_layout()
    return fig


def pair_usage(records):
    if not records:
        return _empty("Language pair usage")
    c = Counter(f"{r['src']}→{r['tgt']}" for r in records).most_common(10)
    fig = Figure(figsize=(6, 3.4))
    ax = fig.subplots()
    ax.barh([k for k, _ in c], [v for _, v in c], color=GREEN)
    ax.invert_yaxis()
    ax.set_xlabel("Jobs")
    ax.set_title("Most used language pairs")
    fig.tight_layout()
    return fig


def words_by_target(records):
    if not records:
        return _empty("Words translated by target language")
    w = defaultdict(int)
    for r in records:
        w[r["tgt"]] += r.get("words", 0)
    fig = Figure(figsize=(6, 3.4))
    ax = fig.subplots()
    ax.bar(list(w), list(w.values()), color=ORANGE)
    ax.set_ylabel("Words")
    ax.set_title("Words translated by target language")
    fig.tight_layout()
    return fig


def quality_trend(records):
    if not records:
        return _empty("Quality score per job")
    rs = sorted(records, key=lambda r: r["created_at"])
    fig = Figure(figsize=(6, 3.4))
    ax = fig.subplots()
    ax.plot(range(1, len(rs) + 1), [r.get("quality", 0) for r in rs], marker="o", color=BLUE)
    ax.set_ylim(0, 100)
    ax.set_xlabel("Job (oldest → newest)")
    ax.set_ylabel("Script coverage %")
    ax.set_title("Quality score per job")
    fig.tight_layout()
    return fig
