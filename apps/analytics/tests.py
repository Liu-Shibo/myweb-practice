"""Tests for the text analytics page (9.1 字母统计用例)."""
import string

from django.test import TestCase
from django.urls import reverse

from .views import ALPHABET, DEFAULT_LETTERS, count_target_letters

KNOWN_TEXT = "Rivers rise in spring"
# 手算核对(不区分大小写,仅字母):
#   r: R + rivers.r + rise.r + spring.r   = 4
#   i: rivers.i + rise.i + in.i + spring.i = 4
#   m: 0
#   e: rivers.e + rise.e                  = 2
#   s: rivers.s + rise.s + spring.s       = 3
KNOWN_EXPECTED = {"r": 4, "i": 4, "m": 0, "e": 2, "s": 3}

DEFAULT_POST = {"text": KNOWN_TEXT, "letters": DEFAULT_LETTERS}


class CountTargetLettersTests(TestCase):
    """纯函数单元测试:基础 + 边界 + 自定义字母。"""

    def test_known_text_matches_hand_count(self):
        self.assertEqual(count_target_letters(KNOWN_TEXT), KNOWN_EXPECTED)

    def test_mixed_case_is_case_insensitive(self):
        self.assertEqual(
            count_target_letters("ReMISe"),
            {"r": 1, "i": 1, "m": 1, "e": 2, "s": 1},
        )

    def test_empty_string_counts_all_zero(self):
        self.assertEqual(
            count_target_letters(""),
            {"r": 0, "i": 0, "m": 0, "e": 0, "s": 0},
        )

    def test_text_without_target_letters_counts_all_zero(self):
        self.assertEqual(
            count_target_letters("dog jack up"),
            {"r": 0, "i": 0, "m": 0, "e": 0, "s": 0},
        )

    def test_only_symbols_and_digits_counts_all_zero(self):
        self.assertEqual(
            count_target_letters("123 456!! @#$% 789"),
            {"r": 0, "i": 0, "m": 0, "e": 0, "s": 0},
        )

    def test_custom_letters_count_only_those(self):
        self.assertEqual(
            count_target_letters(KNOWN_TEXT, ["a", "e", "s"]),
            {"a": 0, "e": 2, "s": 3},
        )

    def test_single_letter(self):
        self.assertEqual(count_target_letters(KNOWN_TEXT, ["r"]), {"r": 4})

    def test_all_26_letters(self):
        result = count_target_letters("abc", list(string.ascii_lowercase))
        self.assertEqual(len(result), 26)
        self.assertEqual(result["a"], 1)
        self.assertEqual(result["b"], 1)
        self.assertEqual(result["c"], 1)
        self.assertEqual(result["z"], 0)

    def test_result_keeps_request_order(self):
        result = count_target_letters(KNOWN_TEXT, ["s", "e", "r"])
        self.assertEqual(list(result.keys()), ["s", "e", "r"])

    def test_empty_selection_falls_back_to_default(self):
        self.assertEqual(count_target_letters(KNOWN_TEXT, []), KNOWN_EXPECTED)


class HomeViewTests(TestCase):
    """分析页视图:GET 渲染 26 字母选择控件,POST 按所选字母计算。"""

    def test_get_renders_form_without_result(self):
        response = self.client.get(reverse("analytics:home"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'name="text"')
        self.assertNotContains(response, 'id="letter-data"')

    def test_get_checks_default_letters_only(self):
        response = self.client.get(reverse("analytics:home"))
        self.assertContains(response, 'value="r" checked')
        self.assertContains(response, 'value="e" checked')
        self.assertNotContains(response, 'value="a" checked')
        self.assertNotContains(response, 'value="z" checked')

    def test_post_with_text_renders_counts(self):
        response = self.client.post(reverse("analytics:home"), DEFAULT_POST)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'id="letter-data"')
        self.assertContains(response, '"r": 4')
        # 已提交的文本回填到表单
        self.assertContains(response, KNOWN_TEXT)

    def test_post_with_custom_letters_renders_only_those(self):
        response = self.client.post(
            reverse("analytics:home"), {"text": KNOWN_TEXT, "letters": ["a", "s", "e"]}
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '"a": 0')
        self.assertContains(response, '"s": 3')
        self.assertContains(response, '"e": 2')
        self.assertNotContains(response, '"r":')
        self.assertNotContains(response, '"i":')

    def test_post_without_letters_shows_error(self):
        response = self.client.post(reverse("analytics:home"), {"text": KNOWN_TEXT})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Select at least one letter.")
        self.assertNotContains(response, 'id="letter-data"')

    def test_post_with_invalid_letters_are_ignored(self):
        response = self.client.post(
            reverse("analytics:home"), {"text": KNOWN_TEXT, "letters": ["r", "Z", "1", "r"]}
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '"r": 4')
        self.assertNotContains(response, '"Z":')

    def test_post_with_blank_text_renders_no_result(self):
        response = self.client.post(reverse("analytics:home"), {"text": "   "})
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, 'id="letter-data"')

    def test_blank_text_keeps_selected_letters(self):
        response = self.client.post(
            reverse("analytics:home"), {"text": "   ", "letters": ["a", "b"]}
        )
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, 'id="letter-data"')
        self.assertContains(response, 'value="a" checked')
        self.assertContains(response, 'value="b" checked')
        self.assertNotContains(response, 'value="r" checked')

    def test_alphabet_has_26_letters(self):
        self.assertEqual(len(ALPHABET), 26)
        self.assertEqual(ALPHABET[0], "a")
        self.assertEqual(ALPHABET[-1], "z")
