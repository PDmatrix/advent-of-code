def part1(lines: list[str]) -> int | str:
    answer = 0
    for line in lines:
        answer += calculate(line)

    return answer


def part2(lines: list[str]) -> int | str:
    return calculate("".join(lines))


def calculate(line: str) -> int:
    uniq = "".join(list(set(filter(lambda x: x != "?", line))))
    if len(uniq) <= 1:
        return 1

    for i in range(len(uniq), len(line) + 1):
        buckets = {}
        for j, c in enumerate(line):
            if c == "?":
                continue

            index = j % i
            if index not in buckets:
                buckets[index] = []
            buckets[index].append(c)

        if all(len(set(x)) <= 1 for x in buckets.values()):
            return i

    return 0
