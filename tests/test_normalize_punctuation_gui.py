# -*- coding: utf-8 -*-
import os
import unittest

import gui_test_support as support

try:
    import normalize_punctuation_gui as gui
except ModuleNotFoundError:  # customtkinter comes from the script's own metadata.
    gui = None


@unittest.skipIf(gui is None, support.SKIP_REASON)
class TextTests(unittest.TestCase):
    def summary(self, *lines):
        return gui.preview_summary("utf-8-sig", gui.core.normalize_punctuation(list(lines)))

    def test_summary(self):
        for lines, expected in (
            (["好……\n"], "没有需要替换的标点"),
            (["好┅┅\n"], "将替换 2 个省略号字符"),
            (["他说∶\n"], "将替换 1 个冒号"),
            (["他说∶┅┅\n"], "将替换 2 个省略号字符和 1 个冒号"),
            (["好......\n"], "将替换 2 个省略号字符"),
            (["他说∶3．14\n"], "将替换 1 个冒号和 1 个小数点"),
            (["他说∶3．14┅┅\n"], "将替换 2 个省略号字符、1 个冒号和 1 个小数点"),
            (["3∶1\n"], "没有需要替换的标点；1 行有表格线、分隔线或比号，保持不变"),
        ):
            with self.subTest(lines=lines):
                self.assertEqual(self.summary(*lines), f"编码 UTF-8，共 1 行，{expected}")


class WindowFlowTests(support.WindowTestCase):
    TOOL = "punctuation"

    def setUp(self):
        super().setUp()
        self.original = "1.\r\n他说∶“┅┅好。”\r\n正文。\r\n比分3∶1。\r\n他走了┅┅\r\n".encode("utf-8")
        self.input = self.write("书.txt", self.original)
        self.output = os.path.join(self.directory, "书_punctuation.txt")

    def test_reading_previews_both_sides_and_writes_nothing(self):
        self.load(self.input)

        kept = "\n\n表格线、分隔线或比号，保持不变的行：\n4\t比分3∶1。"
        self.assertEqual(
            self.box(self.panel.original_box), "2\t他说∶“┅┅好。”\n5\t他走了┅┅" + kept
        )
        self.assertEqual(
            self.box(self.panel.result_box), "2\t他说：“……好。”\n5\t他走了……" + kept
        )
        self.assertEqual(self.action(), ("normal", "修改 2 行并保存"))
        self.assertEqual(self.panel.output_path.get(), self.output)
        self.assertFalse(os.path.exists(self.output))

    def test_save_writes_the_new_text_and_leaves_the_input(self):
        self.load(self.input)

        self.panel.save()
        self.settle()

        self.assertEqual(
            self.read_bytes(self.output),
            "1.\r\n他说：“……好。”\r\n正文。\r\n比分3∶1。\r\n他走了……\r\n".encode("utf-8"),
        )
        self.assertEqual(self.read_bytes(self.input), self.original)
        self.assertEqual(
            self.status(), f"已保存：{self.output}（替换了 4 个省略号字符和 1 个冒号）"
        )
        self.assertTrue(self.continue_shown())

    def test_nothing_to_change_cannot_be_saved(self):
        self.load(self.write("好.txt", "他说：“好……”\n3∶1\n"))

        self.assertIn("没有需要替换的标点", self.status())
        self.assertEqual(self.action(), ("disabled", "保存"))


if __name__ == "__main__":
    unittest.main()
