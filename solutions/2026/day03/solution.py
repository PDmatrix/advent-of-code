def part1(lines: list[str]) -> int | str:
    grid = parse_grid(lines)
    square = 0
    for x, y in grid:
        for x1, y1 in grid:
            if x == x1 and y == y1:
                continue
            if x1 < x + 1 or y1 != y:
                continue
            dx = x1 - x

            check = [(x, y + dx), (x + dx, y + dx)]
            if all(e in grid for e in check):
                square += 1

    return square


def part2(lines: list[str]) -> int | str:
    grid = parse_grid(lines)
    square = 0
    for x, y in grid:
        for x1, y1 in grid:
            if x == x1 and y == y1:
                continue
            if x1 < x + 1 or y1 < y:
                continue
            dx = x1 - x
            dy = y1 - y

            check = [(x1 - dy, y1 + dx), (x - dy, y + dx)]
            if all(e in grid for e in check):
                square += 1

    return square


def parse_grid(lines: list[str]) -> dict:
    grid = {}
    y = 0
    for y, line in enumerate(lines):
        for x, c in enumerate(line):
            if c == ".":
                continue
            grid[(x, y)] = c
    return grid
