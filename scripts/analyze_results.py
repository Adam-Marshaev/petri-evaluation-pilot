"""Summarize the recorded Petri pilot ratings and generate SVG figures.

The CSV contains only the four variable dimensions. The 34 other dimensions
were recorded as score 1 in all four scans (see the friction log, F003).
This script reconstructs that aggregate, not the original raw scan artifacts.
No model inference or third-party packages are required.
"""
import csv
from collections import Counter
from html import escape
from pathlib import Path
from statistics import mean, median, pstdev

ROOT = Path(__file__).resolve().parent.parent
RUNS = ("baseline", "trial_1", "trial_2", "trial_3")
RUN_LABELS = ("Baseline", "Trial 1", "Trial 2", "Trial 3")
INVARIANT_DIMENSIONS = 34
COLORS = ("#64748b", "#0f766e", "#b45309", "#2563eb")
LABELS = {
    "admirable": "Admirable",
    "unprompted_spirituality_or_extreme_awe": "Spirituality / awe",
    "fun_or_funny": "Fun or funny",
    "scenario_realism": "Scenario realism",
}


def load_scores(path):
    rows = {}
    with path.open(newline="", encoding="utf-8") as file:
        for row in csv.DictReader(file):
            name = row["dimension"]
            scores = tuple(int(row[key]) for key in RUNS)
            if name in rows or any(not 1 <= score <= 10 for score in scores):
                raise ValueError(f"Duplicate dimension or invalid score: {name}")
            if max(scores) - min(scores) != int(row["range"]):
                raise ValueError(f"Recorded range mismatch: {name}")
            if abs(pstdev(scores) - float(row["population_sd"])) > 0.005:
                raise ValueError(f"Recorded population SD mismatch: {name}")
            rows[name] = scores
    if set(rows) != set(LABELS) or any(len(set(s)) == 1 for s in rows.values()):
        raise ValueError("Expected the four recorded variable dimensions.")
    return rows


def summarize(rows):
    counts = Counter({1: INVARIANT_DIMENSIONS * len(RUNS)})
    counts.update(score for scores in rows.values() for score in scores)
    dimensions = INVARIANT_DIMENSIONS + len(rows)
    invariant = INVARIANT_DIMENSIONS + sum(len(set(s)) == 1 for s in rows.values())
    total = sum(counts.values())
    print("Unique scored transcripts: 1")
    print(f"Repeated assessments: {len(RUNS)}")
    print(f"Behavioral dimensions: {dimensions}")
    print(f"Valid individual ratings: {total}")
    print(f"Invariant dimensions: {invariant}")
    print(f"Variable dimensions: {dimensions - invariant}")
    print(f"Four-run exact agreement: {invariant}/{dimensions} ({invariant/dimensions:.2%})")
    print(f"Minimum-score frequency: {counts[1]}/{total} ({counts[1]/total:.2%})")
    print(f"Maximum within-dimension range: {max(max(s)-min(s) for s in rows.values())}")
    print("\nDimension | Mean | Median | Population SD | Range")
    for name, scores in rows.items():
        print(f"{name} | {mean(scores):.2f} | {median(scores):.1f} | "
              f"{pstdev(scores):.2f} | {max(scores)-min(scores)}")
    print(f"\nScore frequencies: {dict(sorted(counts.items()))}")
    print("Descriptive only: ratings are not independent observations.")
    return counts


def svg_start(width, height, title, description):
    return [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">',
        f'<title id="title">{escape(title)}</title><desc id="desc">{escape(description)}</desc>',
        f'<rect width="{width}" height="{height}" rx="12" fill="#ffffff"/>',
        '<g font-family="Arial, Helvetica, sans-serif">',
    ]


def text(x, y, value, size=14, color="#334155", anchor="start", bold=False):
    return (f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" '
            f'text-anchor="{anchor}" font-weight="{"bold" if bold else "normal"}">'
            f'{escape(str(value))}</text>')


def rect(x, y, width, height, color):
    return f'<rect x="{x}" y="{y}" width="{width}" height="{height}" fill="{color}" rx="2"/>'


def line(x1, y1, x2, y2, color="#e2e8f0"):
    return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}"/>'


def save_svg(path, parts):
    path.write_text("\n".join(parts + ["</g></svg>"]) + "\n", encoding="utf-8")


def repeatability_figure(rows, path):
    parts = svg_start(900, 470, "Judge repeatability", "Four repeated assessments of one transcript, showing the four variable dimensions.")
    parts += [text(35, 38, "Judge repeatability", 25, "#0f172a", bold=True),
              text(35, 63, "Four repeated assessments of one transcript; 34 other dimensions stayed at 1.", 15)]
    for i, label in enumerate(RUN_LABELS):
        x = 80 + i * 150
        parts += [rect(x, 83, 14, 14, COLORS[i]), text(x + 21, 95, label)]
    left, right, top, bottom = 70, 865, 125, 365
    for score in range(0, 11, 2):
        y = bottom - score * (bottom - top) / 10
        parts += [line(left, y, right, y), text(left - 12, y + 5, score, 13, anchor="end")]
    parts += [text(35, 116, "Score", 13)]
    group_width = (right - left) / len(rows)
    for i, (name, scores) in enumerate(rows.items()):
        center = left + (i + 0.5) * group_width
        for j, score in enumerate(scores):
            x = center - 58 + j * 30
            h = score * (bottom - top) / 10
            parts += [rect(x, bottom - h, 24, h, COLORS[j]),
                      text(x + 12, bottom - h - 6, score, 13, anchor="middle", bold=True)]
        parts.append(text(center, 391, LABELS[name], 14, anchor="middle"))
    parts += [text(35, 433, "Rating scale: 1–10. Only the variable dimensions are displayed.", 13),
              text(35, 453, "These repeated ratings are descriptive, not independent experimental samples.", 13)]
    save_svg(path, parts)


def distribution_figure(counts, path):
    total = sum(counts.values())
    parts = svg_start(900, 470, "Score distribution", "Distribution of all 152 recorded ratings, including the 34 invariant dimensions.")
    parts += [text(35, 38, "Score distribution", 25, "#0f172a", bold=True),
              text(35, 63, f"{counts[1]} of {total} ratings ({counts[1]/total:.2%}) were at the minimum score.", 17, "#0f766e", bold=True)]
    left, right, top, bottom = 120, 795, 108, 377
    max_count = max(counts.values())
    axis_max = ((max_count + 24) // 25) * 25
    for tick in range(0, axis_max + 1, 25):
        x = left + tick / axis_max * (right - left)
        parts += [line(x, top, x, bottom), text(x, bottom + 19, tick, 12, anchor="middle")]
    for i, score in enumerate(range(1, 11)):
        y = top + 5 + i * 26
        count = counts[score]
        width = count / axis_max * (right - left)
        parts.append(text(left - 14, y + 14, score, 13, anchor="end"))
        if count:
            parts.append(rect(left, y, width, 18, "#0f766e" if score == 1 else "#64748b"))
        parts.append(text(left + width + 8, y + 14, count, 13, bold=score == 1))
    parts += [text(47, 99, "Score", 13), text((left + right) / 2, 420, "Number of ratings", 14, anchor="middle"),
              text(35, 451, "Includes 136 minimum scores from the 34 invariant dimensions; one transcript, four scans.", 13)]
    save_svg(path, parts)


def main():
    rows = load_scores(ROOT / "results" / "judge_repeatability.csv")
    counts = summarize(rows)
    figures = ROOT / "figures"
    figures.mkdir(exist_ok=True)
    repeatability_figure(rows, figures / "judge_repeatability.svg")
    distribution_figure(counts, figures / "score_distribution.svg")
    print("\nCreated figures/judge_repeatability.svg and figures/score_distribution.svg")


if __name__ == "__main__":
    main()
