from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from types import SimpleNamespace

import pytest


@pytest.fixture
def progress(tmp_path, monkeypatch):
    script = Path(__file__).resolve().parents[1] / "scripts" / "update-readme.py"
    spec = spec_from_file_location("update_readme", script)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    monkeypatch.setattr(module, "ROOT", tmp_path)
    monkeypatch.setattr(module, "README", tmp_path / "README.md")
    monkeypatch.setattr(module, "SOLUTIONS", tmp_path / "solutions")
    module.SOLUTIONS.mkdir()
    (tmp_path / "pyproject.toml").write_text("[tool.advent]\ndefault-days = 12\n")
    return module


def add_solution(root, year, day, filename):
    directory = root / str(year) / f"day{day:02}"
    directory.mkdir(parents=True, exist_ok=True)
    (directory / filename).touch()
    return directory


def test_progress_counts_csharp_once_per_day(progress):
    add_solution(progress.SOLUTIONS, 2015, 1, "Year2015Day01.cs")
    add_solution(progress.SOLUTIONS, 2015, 1, "Helper.cs")
    add_solution(progress.SOLUTIONS, 2015, 1, "solution.py")
    add_solution(progress.SOLUTIONS, 2015, 10, "Year2015Day10.cs")
    add_solution(progress.SOLUTIONS, 2015, 2, "Year2015Day02.cs")
    assert progress.read_progress() == {2015: [1, 2, 10]}


def test_progress_counts_python_including_scaffolds(progress):
    add_solution(progress.SOLUTIONS, 2025, 1, "Year2025Day01.cs")
    add_solution(progress.SOLUTIONS, 2025, 2, "solution.py")
    add_solution(progress.SOLUTIONS, 2026, 1, "solution.py")
    assert progress.read_progress() == {2025: [1, 2], 2026: [1]}
    assert "3 of 24 days" in progress.render_progress(progress.read_progress())


def test_progress_uses_shared_layout_links(progress):
    directory = add_solution(progress.SOLUTIONS, 2015, 1, "Year2015Day01.cs")
    data = progress.read_progress()
    rendered = progress.render_solutions(data)
    assert "[01](solutions/2015/day01)" in rendered
    assert "[C#](solutions/2015/day01/Year2015Day01.cs)" in rendered
    assert "<details>" not in rendered
    assert directory.is_dir()


def test_progress_rejects_out_of_range_days(progress):
    add_solution(progress.SOLUTIONS, 2025, 13, "Year2025Day13.cs")
    with pytest.raises(ValueError, match="outside its configured"):
        progress.read_progress()


def test_progress_ignores_non_day_directories(progress):
    year = progress.SOLUTIONS / "2015"
    for name in ("notes", "__pycache__", "1", "day1"):
        directory = year / name
        directory.mkdir(parents=True)
        (directory / "Helper.cs").touch()
    assert progress.read_progress() == {}
    assert "0 of 0 days solved (0.0%)" in progress.render_progress({})
    assert progress.render_solutions({}) == "No solutions yet."


def document():
    return "\n".join(
        f"<!-- {name}:start -->\n<!-- {name}:end -->"
        for name in ("progress-badge", "progress", "solutions")
    )


def test_latest_year_table_and_collapsed_archive(progress):
    add_solution(progress.SOLUTIONS, 2015, 1, "Year2015Day01.cs")
    add_solution(progress.SOLUTIONS, 2025, 1, "Year2025Day01.cs")
    add_solution(progress.SOLUTIONS, 2026, 1, "solution.py")
    rendered = progress.render_solutions(progress.read_progress())
    current, archive = rendered.split("<details>")
    assert "## 2026" in current
    assert "1 / 12 days solved" in current
    assert "| Day | Solution | Timing |" in current
    assert "[Python](solutions/2026/day01/solution.py) | — |" in current
    assert "Notes" not in current
    assert "2015–2025 · 2 days solved" in archive
    assert "[2025](solutions/2025)" in archive
    assert "[01](solutions/2015/day01)" in archive
    assert "**Write-ups:**" in archive
    assert "2026" not in archive
    assert archive.rstrip().endswith("</details>")


def test_mixed_language_day_has_both_links(progress):
    add_solution(progress.SOLUTIONS, 2026, 1, "solution.py")
    add_solution(progress.SOLUTIONS, 2026, 1, "Day01.cs")
    rendered, solved, total = progress.generate(document())
    assert (solved, total) == (1, 12)
    assert "[Python](solutions/2026/day01/solution.py)" in rendered
    assert "[C#](solutions/2026/day01/Day01.cs)" in rendered


def test_uses_repository_event_configuration(progress):
    (progress.ROOT / "pyproject.toml").write_text(
        "[tool.advent]\ndefault-days = 12\n[tool.advent.days-per-year]\n2026 = 15\n"
    )
    add_solution(progress.SOLUTIONS, 2026, 15, "solution.py")
    assert "1 of 15 days" in progress.render_progress(progress.read_progress())
    assert progress.day_count(2024) == 25


def test_timings_use_runner_and_survive_normal_updates(progress, monkeypatch):
    add_solution(progress.SOLUTIONS, 2025, 1, "solution.py")
    add_solution(progress.SOLUTIONS, 2026, 1, "solution.py")
    inputs = progress.ROOT / "inputs" / "2026"
    inputs.mkdir(parents=True)
    (inputs / "day01.txt").write_text("private input")
    calls = []

    def run(repo, year, day):
        calls.append((repo.root, year, day))
        return [
            SimpleNamespace(part=1, seconds=0.001234, answer=123456, error=None),
            SimpleNamespace(part=2, seconds=0.005678, answer=654321, error=None),
        ]

    monkeypatch.setattr(progress, "run", run)
    generated, _, _ = progress.generate(document(), refresh_timings=True)
    assert calls == [(progress.ROOT, 2026, 1)]
    assert "P1: 1.234 ms · P2: 5.678 ms" in generated
    assert "123456" not in generated and "654321" not in generated
    assert "private input" not in generated
    assert progress.read_timings(generated) == {
        (2026, 1): "P1: 1.234 ms · P2: 5.678 ms"
    }

    def unexpected_run(*args, **kwargs):
        pytest.fail("Normal updates and --check must not execute solutions")

    monkeypatch.setattr(progress, "run", unexpected_run)
    assert progress.generate(generated)[0] == generated
    progress.README.write_text(generated)
    monkeypatch.setattr("sys.argv", ["update-readme.py", "--check"])
    assert progress.main() == 0
    assert progress.README.read_text() == generated


def test_missing_inputs_clear_old_timings_on_refresh(progress, capsys):
    add_solution(progress.SOLUTIONS, 2026, 1, "solution.py")
    previous = progress.replace_section(
        document(),
        "solutions",
        progress.render_solutions(
            progress.read_progress(), {(2026, 1): "P1: 1.000 ms · P2: 2.000 ms"}
        ),
    )
    generated, _, _ = progress.generate(previous, refresh_timings=True)
    assert "solution.py) | — |" in generated
    assert progress.read_timings(generated) == {}
    assert "no personal input" in capsys.readouterr().err


def test_failed_solution_does_not_change_readme(progress, monkeypatch, capsys):
    directory = add_solution(progress.SOLUTIONS, 2026, 1, "solution.py")
    (directory / "solution.py").write_text(
        'def part1(lines):\n    raise ValueError("private failure")\n'
        "def part2(lines):\n    return 42\n"
    )
    inputs = progress.ROOT / "inputs" / "2026"
    inputs.mkdir(parents=True)
    (inputs / "day01.txt").write_text("private input")
    original = document()
    progress.README.write_text(original)
    monkeypatch.setattr("sys.argv", ["update-readme.py", "--timings"])
    assert progress.main() == 1
    assert progress.README.read_text() == original
    captured = capsys.readouterr()
    assert "Cannot time 2026 day 01 part 1" in captured.err
    assert "private failure" not in captured.err
    assert "private input" not in captured.err


def test_timing_refresh_and_check_are_mutually_exclusive(progress, monkeypatch):
    monkeypatch.setattr("sys.argv", ["update-readme.py", "--check", "--timings"])
    with pytest.raises(SystemExit) as exc:
        progress.main()
    assert exc.value.code == 2


def test_non_solution_python_files_are_not_counted(progress):
    add_solution(progress.SOLUTIONS, 2026, 1, "test_solution.py")
    add_solution(progress.SOLUTIONS, 2026, 2, "helper.py")
    assert progress.read_progress() == {}


def test_timing_does_not_transfer_to_a_new_year(progress):
    add_solution(progress.SOLUTIONS, 2026, 1, "solution.py")
    previous = progress.replace_section(
        document(),
        "solutions",
        progress.render_solutions(
            progress.read_progress(), {(2026, 1): "P1: 1.000 ms · P2: 2.000 ms"}
        ),
    )
    add_solution(progress.SOLUTIONS, 2027, 1, "solution.py")
    generated, _, _ = progress.generate(previous)
    current, archive = generated.split("<details>")
    assert "## 2027" in current
    assert "solution.py) | — |" in current
    assert "P1:" not in current
    assert "[2026](solutions/2026)" in archive
