import json
from pathlib import Path
import unittest

from src.assembler import assemble_document, assemble_instruction
from src.interpreter import execute, run_program


class AssemblerTests(unittest.TestCase):
    def test_specification_intermediate_fields(self):
        source = Path(__file__).parents[1] / "examples/specification.json"
        document = json.loads(source.read_text(encoding="utf-8"))
        records, _ = assemble_document(document)
        expected = [
            {"op": "LOAD_CONST", "opcode": 7,
             "constant": 468, "address": 331},
            {"op": "LOAD_INDIRECT", "opcode": 34,
             "pointer": 176, "destination": 41},
            {"op": "STORE_INDEXED", "opcode": 15,
             "offset": 19, "base_pointer": 854, "source": 870},
            {"op": "LESS_EQUAL", "opcode": 63,
             "left": 801, "result_pointer": 214, "right": 871},
        ]
        self.assertEqual([record for record, _ in records], expected)

    def test_load_constant_encoding(self):
        _, code = assemble_instruction({
            "op": "LOAD_CONST", "constant": 468, "address": 331
        })
        self.assertEqual(
            code, bytes.fromhex("07 75 00 00 60 29 00 00")
        )

    def test_indirect_read_encoding(self):
        _, code = assemble_instruction({
            "op": "LOAD_INDIRECT", "pointer": 176, "destination": 41
        })
        self.assertEqual(code, bytes.fromhex("22 2C 00 40 0A 00 00"))

    def test_indexed_write_encoding(self):
        _, code = assemble_instruction({
            "op": "STORE_INDEXED",
            "offset": 19,
            "base_pointer": 854,
            "source": 870,
        })
        self.assertEqual(
            code, bytes.fromhex("CF C4 6A 00 C0 6C 00 00")
        )

    def test_less_equal_encoding(self):
        _, code = assemble_instruction({
            "op": "LESS_EQUAL",
            "left": 801,
            "result_pointer": 214,
            "right": 871,
        })
        self.assertEqual(
            code, bytes.fromhex("7F C8 00 80 35 00 C0 D9 00 00")
        )

    def test_operand_overflow_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "does not fit"):
            assemble_instruction({
                "op": "LOAD_CONST", "constant": 1 << 31, "address": 0
            })


class InterpreterTests(unittest.TestCase):
    def test_load_indirect_and_less_equal(self):
        memory = {10: 20, 20: 7, 30: 9, 40: 1, 50: 0}
        execute("LOAD_INDIRECT", {
            "pointer": 10, "destination": 30
        }, memory)
        self.assertEqual(memory[30], 7)
        execute("LESS_EQUAL", {
            "left": 30, "result_pointer": 40, "right": 50
        }, memory)
        self.assertEqual(memory[1], 0)

    def test_array_copy_program(self):
        instructions = [
            {"op": "LOAD_CONST", "constant": 80, "address": 200},
            {"op": "LOAD_CONST", "constant": 10, "address": 100},
            {"op": "LOAD_CONST", "constant": 20, "address": 101},
            {"op": "LOAD_CONST", "constant": 30, "address": 102},
            {"op": "STORE_INDEXED", "offset": 0,
             "base_pointer": 200, "source": 100},
            {"op": "STORE_INDEXED", "offset": 1,
             "base_pointer": 200, "source": 101},
            {"op": "STORE_INDEXED", "offset": 2,
             "base_pointer": 200, "source": 102},
        ]
        binary = b"".join(
            assemble_instruction(item)[1] for item in instructions
        )
        memory, _ = run_program(binary, 80, 82)
        self.assertEqual(list(memory.values()), [10, 20, 30])

    def test_vector_comparison_example(self):
        source = Path(__file__).parents[1] / "examples/grades.json"
        records, binary = assemble_document(
            json.loads(source.read_text(encoding="utf-8"))
        )
        self.assertEqual(len(records), 21)
        memory, _ = run_program(binary, 1300, 1304)
        self.assertEqual(list(memory.values()), [1, 0, 1, 1, 1])


if __name__ == "__main__":
    unittest.main()
