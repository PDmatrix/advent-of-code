def part1(lines: list[str]) -> int | str:
    program = lines[0]
    current = "r"
    steps = 0
    for instruction in program:
        steps += get_steps(instruction, current)
        current = instruction

    return steps


def part2(lines: list[str]) -> int | str:
    program = lines[0]
    parsed = count_by_char(program)
    ordered = ["r", "v", "b", "g", "y", "o"]
    current = "r"
    steps = 0
    for k in ordered:
        if k not in parsed:
            continue

        # it takes 6 steps when it is repeating, except the first transition between instructions (r -> v takes 5 steps for example)
        steps += ((parsed[k] - 1) * 6) + get_steps(k, current)
        current = k

    return steps


def count_by_char(program: str) -> dict:
    seen = {}
    for c in program:
        if c in seen:
            seen[c] += 1
            continue

        seen[c] = 1

    return seen


def get_steps(instruction: str, current: str) -> int:
    c = {"r": 0, "o": 1, "y": 2, "g": 3, "b": 4, "v": 5}
    if instruction == current:
        return 6
    if c[instruction] < c[current]:
        return 6 - c[current] + c[instruction]
    else:
        return c[instruction] - c[current]
