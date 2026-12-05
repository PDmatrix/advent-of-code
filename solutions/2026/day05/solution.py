import math
import re


def part1(lines: list[str]) -> int | str:
    buttons = parse(lines[0])
    q = [("0", 0)]
    uniq = set()
    while q:
        value, presses = q.pop()
        if presses > 3:
            continue
        uniq.add(value)
        for button in buttons:
            q.append((button(value), presses + 1))
    return sum(map(int, uniq))


def part2(lines: list[str]) -> int | str:
    buttons = parse(lines[0])
    q = [("0")]
    uniq = set()
    while q:
        value = q.pop()
        if value in uniq:
            continue
        uniq.add(value)
        for button in buttons:
            new_val = button(value)
            if len(new_val) > 4:
                new_val = value
            q.append(new_val)
    return sum(map(int, uniq))


def parse(line: str) -> list:
    return list(map(parse_buttons, line.split()))


def parse_buttons(button: str):
    append_op = re.search(r"\[(\d+)\]", button)
    if append_op != None:
        return lambda x: x + append_op.group(1) if x != "0" else append_op.group(1)
    multiply_op = re.search(r"\[\*(\d+)\]", button)
    if multiply_op != None:
        return lambda x: str(int(x) * int(multiply_op.group(1)))
    divide_op = re.search(r"\[/(\d+)\]", button)
    if divide_op != None:
        return lambda x: str(math.floor(int(x) / int(divide_op.group(1))))
    replace_op = re.search(r"\[(\d+)->(\d+)]", button)
    if replace_op != None:
        return lambda x: x.replace(replace_op.group(1), replace_op.group(2))
    oct_op = re.search(r"\[oct\]", button)
    if oct_op != None:
        return lambda x: oct(int(x)).replace("0o", "")
    backspace_op = re.search(r"\[bksp\]", button)
    if backspace_op != None:
        return lambda x: "0" if len(x) == 1 else x[:-1]
