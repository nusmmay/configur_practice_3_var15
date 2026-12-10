"""Интерпретатор команд и памяти учебной виртуальной машины."""

import argparse
import csv
import sys
from pathlib import Path

from src.assembler import INSTRUCTIONS


OPCODES = {definition[0]: (name, *definition[1:])
           for name, definition in INSTRUCTIONS.items()}


def decode_instruction(memory, address):
    """Декодирует одну команду, начиная с указанного адреса памяти."""
    opcode = memory.get(address, 0) & 0x3F
    if opcode not in OPCODES:
        raise ValueError(f"unknown opcode {opcode} at byte {address}")
    name, size, fields = OPCODES[opcode]
    packed = sum(memory.get(address + index, 0) << (8 * index)
                 for index in range(size))
    shift = 6
    values = {}
    for field, width in fields:
        values[field] = (packed >> shift) & ((1 << width) - 1)
        shift += width
    return name, values, size


def execute(name, fields, memory):
    """Выполняет декодированную команду и изменяет общую память."""
    if name == "LOAD_CONST":
        memory[fields["address"]] = fields["constant"]
    elif name == "LOAD_INDIRECT":
        pointer = memory.get(fields["pointer"], 0)
        memory[fields["destination"]] = memory.get(pointer, 0)
    elif name == "STORE_INDEXED":
        base = memory.get(fields["base_pointer"], 0)
        destination = base + fields["offset"]
        memory[destination] = memory.get(fields["source"], 0)
    elif name == "LESS_EQUAL":
        left = memory.get(fields["left"], 0)
        right = memory.get(fields["right"], 0)
        destination = memory.get(fields["result_pointer"], 0)
        memory[destination] = int(left <= right)


def run_program(binary, start, end):
    """Исполняет программу и возвращает дамп диапазона и число команд."""
    memory = dict(enumerate(binary))
    pc = 0
    steps = 0
    while pc < len(binary):
        name, fields, size = decode_instruction(memory, pc)
        execute(name, fields, memory)
        pc += size
        steps += 1
    dump = {address: memory.get(address, 0)
            for address in range(start, end + 1)}
    return dump, steps


def parse_range(value):
    """Разбирает включительный диапазон адресов вида НАЧАЛО:КОНЕЦ."""
    try:
        start_text, end_text = value.split(":", maxsplit=1)
        start, end = int(start_text), int(end_text)
    except (ValueError, TypeError) as error:
        message = "range must look like 100:120"
        raise argparse.ArgumentTypeError(message) from error
    if start < 0 or end < start:
        message = "range must be non-negative and ordered"
        raise argparse.ArgumentTypeError(message)
    return start, end


def write_dump(path, memory):
    """Записывает адреса и значения ячеек в CSV-файл."""
    with Path(path).open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(("address", "value"))
        writer.writerows(memory.items())


def main(argv=None):
    """Обрабатывает аргументы CLI, запускает код и сохраняет CSV-дамп."""
    parser = argparse.ArgumentParser(
        description="Variant 15 VM interpreter"
    )
    parser.add_argument("binary", help="assembled binary program")
    parser.add_argument("-o", "--output", required=True, help="CSV dump path")
    parser.add_argument(
        "--range",
        type=parse_range,
        required=True,
        help="memory range, e.g. 0:20",
    )
    args = parser.parse_args(argv)
    try:
        binary = Path(args.binary).read_bytes()
        memory, steps = run_program(binary, *args.range)
        write_dump(args.output, memory)
    except (OSError, ValueError) as error:
        print(f"interpreter: {error}", file=sys.stderr)
        return 2
    print(f"Executed {steps} instructions; memory dump: {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
