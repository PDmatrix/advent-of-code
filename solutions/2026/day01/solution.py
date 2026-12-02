def part1(lines: list[str]) -> int | str:
    return calculate(sort_by_value(parse(lines), reverse=True), 3)


def part2(lines: list[str]) -> int | str:
    return calculate(sort_by_value(parse(lines)), 3)


def calculate(seen: dict, take: int) -> int:
    answer = 1
    for i, k in enumerate(seen):
        if i == take:
            break
        answer *= int(k)

    return answer


def sort_by_value(d: dict, reverse: bool = False) -> dict:
    return {
        k: v for k, v in sorted(d.items(), key=lambda item: item[1], reverse=reverse)
    }


def parse(lines: list[str]) -> dict:
    seen = {}
    for line in lines:
        if line in seen:
            seen[line] += 1
            continue

        seen[line] = 1

    return seen
