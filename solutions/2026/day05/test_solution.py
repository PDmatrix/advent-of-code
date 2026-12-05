from pathlib import Path

import pytest

from advent.runner import load_solution, read_lines

DAY = Path(__file__).parent
# Replace None with the expected sample answer to enable each test.
EXPECTED_PART1: int | str | None = 4268
EXPECTED_PART2: int | str | None = 35332647


@pytest.mark.parametrize("part, expected", [(1, EXPECTED_PART1), (2, EXPECTED_PART2)])
def test_sample(part, expected):
    if expected is None:
        pytest.skip("Set the expected sample answer first")
    lines = read_lines(DAY / "sample.txt")
    solution = load_solution(DAY / "solution.py")
    assert getattr(solution, f"part{part}")(lines) == expected
