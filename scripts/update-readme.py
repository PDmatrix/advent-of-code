#!/usr/bin/env python3
"""Generate README progress, solution links, and optional Python timings."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# Keep the maintenance script usable without activating the virtual environment.
sys.path.insert(0, str(ROOT / "src"))

from advent.repository import AdventError, Repository
from advent.runner import run

README = ROOT / "README.md"
SOLUTIONS = ROOT / "solutions"

WRITE_UPS = {
    2015: {
        day: f"https://dmatrix.dev/posts/advent-of-code-year-2015-day-{day}/"
        for day in range(1, 21)
    }
}


def day_count(year: int) -> int:
    return Repository.discover(ROOT).day_count(year)


def completed_days(year_dir: Path) -> list[int]:
    """Count a day once when it contains C# files or solution.py."""
    return sorted(
        int(match.group(1))
        for day_dir in year_dir.iterdir()
        if day_dir.is_dir()
        and (match := re.fullmatch(r"day([0-9]{2})", day_dir.name))
        and (
            (day_dir / "solution.py").is_file()
            or any(path.is_file() for path in day_dir.glob("*.cs"))
        )
    )


def read_progress() -> dict[int, list[int]]:
    progress = {
        int(year_dir.name): days
        for year_dir in SOLUTIONS.iterdir()
        if year_dir.is_dir()
        and year_dir.name.isdigit()
        and (days := completed_days(year_dir))
    }

    for year, days in progress.items():
        total = day_count(year)
        invalid = [day for day in days if not 1 <= day <= total]
        if invalid:
            raise ValueError(
                f"{year} has days outside its configured 1-{total} range: {invalid}"
            )

    return progress


def render_badge(solved: int, total: int) -> str:
    color = "brightgreen" if solved == total and total else "blue"
    return (
        f'  <img alt="Progress: {solved} of {total} days" '
        f'src="https://img.shields.io/badge/days%20solved-'
        f'{solved}%20%2F%20{total}-{color}">'
    )


def render_progress(progress: dict[int, list[int]]) -> str:
    solved = sum(len(days) for days in progress.values())
    total = sum(day_count(year) for year in progress)
    percentage = f"{solved / total * 100 if total else 0:.1f}"
    return f"**{solved} of {total} days solved ({percentage}%)**"


def read_timings(document: str) -> dict[tuple[int, int], str]:
    """Reuse displayed timings so updates and --check do not run solutions."""
    pattern = (
        r"^\| \[\d{2}\]\(solutions/(\d{4})/day(\d{2})\) \| [^|]+ \| "
        r"(P1: \d+\.\d{3} ms · P2: \d+\.\d{3} ms) \|$"
    )
    return {
        (int(year), int(day)): timing
        for year, day, timing in re.findall(pattern, document, re.MULTILINE)
    }


def measure_timings(progress: dict[int, list[int]]) -> dict[tuple[int, int], str]:
    """Run each latest-year Python solution once, using personal input."""
    timings = {}
    if not progress:
        return timings
    repo = Repository.discover(ROOT)
    year = max(progress)
    for day in progress[year]:
        if not (SOLUTIONS / str(year) / f"day{day:02}" / "solution.py").is_file():
            continue
        if not repo.input_path(year, day).is_file():
            print(f"Skipping {year} day {day:02}: no personal input.", file=sys.stderr)
            continue
        results = run(repo, year, day)
        for result in results:
            if result.error is not None:
                # Do not publish answers or exception text that may contain input.
                raise AdventError(
                    f"Cannot time {year} day {day:02} part {result.part}; "
                    "run advent locally to inspect the failure."
                )
        timings[year, day] = " · ".join(
            f"P{result.part}: {result.seconds * 1000:.3f} ms" for result in results
        )
    return timings


def solution_links(year: int, day: int) -> str:
    directory = SOLUTIONS / str(year) / f"day{day:02}"
    prefix = f"solutions/{year}/day{day:02}"
    links = []
    if (directory / "solution.py").is_file():
        links.append(f"[Python]({prefix}/solution.py)")
    links.extend(
        f"[C#]({prefix}/{path.name})"
        for path in sorted(directory.glob("*.cs"))
        if path.is_file()
    )
    return " · ".join(links)


def render_solutions(
    progress: dict[int, list[int]],
    timings: dict[tuple[int, int], str] | None = None,
) -> str:
    if not progress:
        return "No solutions yet."
    timings = timings or {}
    latest = max(progress)
    lines = [
        f"## {latest}",
        "",
        f"**{len(progress[latest])} / {day_count(latest)} days solved**",
        "",
        "| Day | Solution | Timing |",
        "|:---:|:---------|:-------|",
    ]
    for day in progress[latest]:
        has_python = (
            SOLUTIONS / str(latest) / f"day{day:02}" / "solution.py"
        ).is_file()
        timing = timings.get((latest, day), "—") if has_python else "—"
        lines.append(
            f"| [{day:02}](solutions/{latest}/day{day:02}) | "
            f"{solution_links(latest, day)} | {timing} |"
        )
    lines.extend(
        [
            "",
            ("Timings are from one local Python run per day with personal input. "
            "They exclude file loading and module import. `—` means not measured. "
            "Use `./scripts/update-readme.py --timings` to refresh them."),
        ]
    )

    previous = sorted((year for year in progress if year != latest), reverse=True)
    if previous:
        solved = sum(len(progress[year]) for year in previous)
        label = (
            str(previous[0]) if len(previous) == 1 else f"{previous[-1]}–{previous[0]}"
        )
        lines.extend(
            [
                "",
                "<details>",
                f"<summary><strong>{label} · {solved} days solved</strong></summary>",
                "",
                "Each block represents one day: `█` solved, `░` not solved.",
                "",
                "| Year | Progress | Solved |",
                "|:----:|:---------|-------:|",
            ]
        )
        for year in previous:
            total = day_count(year)
            completed = set(progress[year])
            bar = "".join(
                "█" if day in completed else "░" for day in range(1, total + 1)
            )
            status = " ✅" if len(completed) == total else ""
            lines.append(
                f"| [{year}](solutions/{year}) | `{bar}` | "
                f"{len(completed)} / {total}{status} |"
            )
        for year in previous:
            links = " · ".join(
                f"[{day:02}](solutions/{year}/day{day:02})" for day in progress[year]
            )
            lines.extend(["", f"### {year}", "", links])
            if write_ups := WRITE_UPS.get(year):
                links = " · ".join(
                    f"[{day:02}]({url})" for day, url in sorted(write_ups.items())
                )
                lines.extend(["", f"**Write-ups:** {links}"])
        lines.extend(["", "</details>"])
    return "\n".join(lines)


def replace_section(document: str, name: str, body: str) -> str:
    start = f"<!-- {name}:start -->"
    end = f"<!-- {name}:end -->"

    if document.count(start) != 1 or document.count(end) != 1:
        raise ValueError(f"README must contain exactly one {start} and {end}")

    before, remainder = document.split(start, 1)
    _, after = remainder.split(end, 1)
    return f"{before}{start}\n{body.rstrip()}\n{end}{after}"


def generate(document: str, *, refresh_timings: bool = False) -> tuple[str, int, int]:
    progress = read_progress()
    solved = sum(len(days) for days in progress.values())
    total = sum(day_count(year) for year in progress)
    timings = measure_timings(progress) if refresh_timings else read_timings(document)

    document = replace_section(document, "progress-badge", render_badge(solved, total))
    document = replace_section(document, "progress", render_progress(progress))
    document = replace_section(
        document, "solutions", render_solutions(progress, timings)
    )
    return document, solved, total


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--check",
        action="store_true",
        help="check README without running solutions or changing files",
    )
    mode.add_argument(
        "--timings",
        action="store_true",
        help="refresh latest-year Python timings using local personal inputs",
    )
    args = parser.parse_args()

    try:
        current = README.read_text(encoding="utf-8")
        generated, solved, total = generate(current, refresh_timings=args.timings)

        if generated == current:
            print(f"README.md is up to date ({solved}/{total} days).")
            return 0
        if args.check:
            print("README.md is out of date. Run ./scripts/update-readme.py")
            return 1
        README.write_text(generated, encoding="utf-8")
    except (AdventError, ValueError, OSError, UnicodeError) as exc:
        print(f"update-readme: {exc}", file=sys.stderr)
        return 1
    print(f"Updated README.md ({solved}/{total} days).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
