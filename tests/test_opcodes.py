import unittest

from neuraljvm.classfile import decode, opcodes


class OpcodeTests(unittest.TestCase):
    def test_jvms_chapter_7_coverage(self):
        groups = (opcodes.PLAIN, opcodes.U1, opcodes.U2, opcodes.SIGNED,
                  opcodes.BRANCH, opcodes.BRANCH_WIDE, opcodes.SPECIAL)
        self.assertEqual(len(opcodes.PLAIN), 147)
        self.assertEqual(sum(map(len, groups)), 202)
        self.assertEqual(set().union(*groups), set(range(0xca)))
        self.assertEqual(set(opcodes.RESERVED), {0xca, 0xfe, 0xff})

    def test_offsets_and_signed_operands(self):
        self.assertEqual(decode(bytes.fromhex("10 ff 11 ff fe 15 80 13 ff 01 84 04 ff 91 92 93")), [
            (0, "bipush", (-1,)), (2, "sipush", (-2,)), (5, "iload", (128,)),
            (7, "ldc_w", (65281,)), (10, "iinc", (4, -1)),
            (13, "i2b", ()), (14, "i2c", ()), (15, "i2s", ()),
        ])
        self.assertEqual(decode(bytes.fromhex("00 c8 ff ff ff ff")),
                         [(0, "nop", ()), (1, "goto_w", (0,))])

    def test_invalid_and_unsupported_encodings(self):
        for data in ("a8 00 00", "a9 00", "c9 00 00 00 00", "ca", "fe", "ff",
                     "cb", "15", "11 00", "c8 00 00", "aa", "ab", "b9", "ba", "c4", "c5"):
            with self.subTest(data=data), self.assertRaises(ValueError):
                decode(bytes.fromhex(data))
