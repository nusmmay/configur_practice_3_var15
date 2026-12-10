"""Ассемблер JSON-программ в машинный код учебной ВМ."""

import argparse
import json
import sys
from pathlib import Path


INSTRUCTIONS = {
    "LOAD_CONST": (7, 8, (("constant", 31), ("address", 24))),
    "LOAD_INDIRECT": (34, 7, (("pointer", 24), ("destination", 24))),
    "STORE_INDEXED": (
        15,
        8,
        (("offset", 7), ("base_pointer", 24), ("source", 24)),
    ),
    "LESS_EQUAL": (
        63,
        10,
        (("left", 24), ("result_pointer", 24), ("right", 24)),
    ),
}


def pack_fields(opcode, values, fields, size):
    """Упаковывает код операции и значения полей в байты команды."""
    packed = opcode
    shift = 6
    for (name, width), value in zip(fields, values):
        if not isinstance(value, int) or isinstance(value, bool):
            raise ValueError(f"{name} must be an integer")
        if value < 0 or value >= 1 << width:
            raise ValueError(f"{name} does not fit in {width} bits")
        packed |= value << shift
        shift += width
    return packed.to_bytes(size, byteorder="little")


def assemble_instruction(item):
    """Проверяет JSON-команду и формирует запись и машинные байты."""
    if not isinstance(item, dict):
        raise ValueError("each instruction must be a JSON object")
    name = item.get("op")
    if name not in INSTRUCTIONS:
        raise ValueError(f"unknown instruction: {name}")
    opcode, size, fields = INSTRUCTIONS[name]
    missing = [field for field, _ in fields if field not in item]
    if missing:
        raise ValueError(f"{name} is missing: {', '.join(missing)}")
    values = [item[field] for field, _ in fields]
    binary = pack_fields(opcode, values, fields, size)
    record = {"op": name, "opcode": opcode}
    record.update(zip((field for field, _ in fields), values))
    return record, binary


def assemble_document(document):
    """Преобразует JSON-программу в записи команд и общий машинный код."""
    if not isinstance(document, dict):
        raise ValueError("program file must contain a JSON object")
    instructions = document.get("program")
    if not isinstance(instructions, list):
        raise ValueError("JSON object must contain a program array")
    records = []
    chunks = []
    for item in instructions:
        record, binary = assemble_instruction(item)
        records.append((record, binary))
        chunks.append(binary)
    return records, b"".join(chunks)


def main(argv=None):
    """Обрабатывает аргументы CLI, читает JSON и сохраняет бинарный файл."""
    parser = argparse.ArgumentParser(description="Variant 15 VM assembler")
    parser.add_argument("source", help="JSON assembly source file")
    parser.add_argument("-o", "--output", required=True, help="binary output")
    parser.add_argument(
        "--test", action="store_true", help="print fields and bytes"
    )
    args = parser.parse_args(argv)
    try:
        document = json.loads(Path(args.source).read_text(encoding="utf-8"))
        records, binary = assemble_document(document)
        Path(args.output).write_bytes(binary)
    except (OSError, json.JSONDecodeError, ValueError) as error:
        print(f"assembler: {error}", file=sys.stderr)
        return 2
    print(f"Binary size: {len(binary)} bytes")
    if args.test:
        for record, chunk in records:
            print(json.dumps(record, ensure_ascii=False))
            print(" ".join(f"0x{byte:02X}" for byte in chunk))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
