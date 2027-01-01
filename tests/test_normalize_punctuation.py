# -*- coding: utf-8 -*-
import os
import unittest

from normalize_punctuation import default_output_path, normalize_punctuation


def normalized(text):
    return normalize_punctuation([text]).lines[0]


class NormalizePunctuationTests(unittest.TestCase):
    def test_look_alikes_become_punctuation_one_for_one(self):
        for old, new in (
            ("　　他走了┅┅", "　　他走了……"),
            ("“┅┅好吧。”", "“……好吧。”"),
            ("他┅走了┄┄真的┉┉是吗┈┈嗯⋯⋯", "他…走了……真的……是吗……嗯……"),
            ("啊┅┅┅┅┅┅！", "啊………………！"),
            ("他说∶“走吧。”", "他说：“走吧。”"),
            ("他说︰走吧﹕好", "他说：走吧：好"),
            ("第3∶他说", "第3：他说"),
            ("他说∶“┅┅好。”", "他说：“……好。”"),
        ):
            with self.subTest(old=old):
                self.assertEqual(normalized(old), new)

    def test_an_ellipsis_alone_on_its_line(self):
        for old in ("┅┅", "　　┅┅\r\n", "┅┅┅┅"):  # Four: a paragraph left out.
            with self.subTest(old=old):
                self.assertEqual(normalized(old), old.replace("┅", "…"))

    def test_six_dots_become_an_ellipsis(self):
        for old, new in (
            ("　　他走了......\r\n", "　　他走了……\r\n"),
            ("“......好吧......”", "“……好吧……”"),
            ("......", "……"),
            ("他走了．．．．．．", "他走了……"),
            ("他说∶......┅┅", "他说：…………"),
        ):
            with self.subTest(old=old):
                self.assertEqual(normalized(old), new)

    def test_more_or_fewer_dots_than_six_stay_dots(self):
        for text in ("好.", "好...", "好.....", "好.......", "第一章............12"):
            with self.subTest(text=text):
                self.assertEqual(normalized(text), text)

    def test_six_dots_in_a_table_stay_and_are_listed(self):
        result = normalize_punctuation(["┃ 大...... ┃\n"])

        self.assertEqual(result.changes, [])
        self.assertEqual(result.left, [(1, "┃ 大...... ┃\n")])

    def test_full_width_dots_become_decimal_points(self):
        for old, new in (
            ("圆周率是3．14。", "圆周率是3.14。"),
            ("1．前言", "1.前言"),
            ("3﹒5和3․5", "3.5和3.5"),
            ("┃ 3．14 ┃", "┃ 3.14 ┃"),
            ("约翰·史密斯。", "约翰·史密斯。"),
        ):
            with self.subTest(old=old):
                self.assertEqual(normalized(old), new)

    def test_counts(self):
        for text, expected in (
            ("好......", (2, 0, 0)),
            ("好．．．．．．3．14", (2, 0, 1)),  # The dots of an ellipsis aren't counted.
            ("……他说∶┅┅3．5......", (4, 1, 1)),  # Nor is an ellipsis already there.
        ):
            with self.subTest(text=text):
                result = normalize_punctuation([text])
                self.assertEqual((result.ellipses, result.colons, result.dots), expected)

    def test_ellipses_at_both_ends_of_a_line(self):
        self.assertEqual(normalized("┅┅他走了┅┅"), "……他走了……")

    def test_a_dash_of_box_drawing_lines_is_no_table(self):
        self.assertEqual(normalized("他说──┅┅好。"), "他说──……好。")

    def test_tables_rules_and_frames_stay(self):
        for text in (
            "┌┅┅┬┅┅┐", "┃ 大┅┅ ┃", "├┄┄┼┄┄┤", "┅" * 5, "┅" * 40, "┅┅ ┅┅ ┅┅", "──┅┅──",
            "┅┅┅ 第一部 ┅┅┅", "┅┅┅┅第一部┅┅┅┅",
        ):
            with self.subTest(text=text):
                result = normalize_punctuation([text + "\n"])
                self.assertEqual(result.lines, [text + "\n"])
                self.assertEqual((result.changes, result.ellipses), ([], 0))
                self.assertEqual(result.left, [(1, text + "\n")])

    def test_ratios_times_and_addresses_stay(self):
        for text in ("比分3∶1", "３∶１", "12 ∶ 30", "a∶b", "http∶//example.com"):
            with self.subTest(text=text):
                self.assertEqual(normalized(text), text)

    def test_a_line_can_change_and_keep_a_ratio(self):
        result = normalize_punctuation(["他说∶比分是3∶1┅┅\n"])

        self.assertEqual(result.lines, ["他说：比分是3∶1……\n"])
        self.assertEqual((result.ellipses, result.colons), (2, 1))
        self.assertEqual(result.left, [(1, "他说∶比分是3∶1┅┅\n")])

    def test_everything_else_and_line_endings_are_kept(self):
        lines = ["第一章 初见……\r\n", "\n", "　　他说：“好～”──走,了...\r", "┏━┓\n", "末行┅┅"]
        result = normalize_punctuation(lines)

        self.assertEqual(result.lines, lines[:-1] + ["末行……"])
        self.assertEqual(result.changes, [(5, "末行┅┅", "末行……")])
        self.assertEqual(result.left, [])  # A table without look-alikes isn't listed.

    def test_a_second_run_changes_nothing(self):
        once = normalize_punctuation(["他说∶“┅┅”\n", "┅" * 9 + "\n", "3∶1", "．．．．．．3．14"])
        self.assertEqual(normalize_punctuation(once.lines).changes, [])

    def test_empty_text(self):
        self.assertEqual(normalize_punctuation([]), ([], [], 0, 0, 0, []))

    def test_default_output_path(self):
        self.assertEqual(
            default_output_path(os.path.join("dir", "书.txt")),
            os.path.join("dir", "书_punctuation.txt"),
        )


if __name__ == "__main__":
    unittest.main()
