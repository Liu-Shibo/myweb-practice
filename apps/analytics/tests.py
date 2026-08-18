"""Tests for the home page text analytics (9.1 字母统计用例)."""
from django.test import TestCase
from django.urls import reverse

from .views import count_target_letters

KNOWN_TEXT = "Rivers rise in spring"
# 手算核对(不区分大小写,仅字母):
#   r: R + rivers.r + rise.r + spring.r   = 4
#   i: rivers.i + rise.i + in.i + spring.i = 4
#   m: 0
#   e: rivers.e + rise.e                  = 2
#   s: rivers.s + rise.s + spring.s       = 3
KNOWN_EXPECTED = {"r": 4, "i": 4, "m": 0, "e": 2, "s": 3}


class CountTargetLettersTests(TestCase):
    """纯函数单元测试:基础 + 边界。"""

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


class HomeViewTests(TestCase):
    """首页视图:GET 渲染表单,POST 计算并注入统计结果。"""

    def test_get_renders_form_without_result(self):
        response = self.client.get(reverse("analytics:home"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'name="text"')
        self.assertNotContains(response, 'id="letter-data"')

    def test_post_with_text_renders_counts(self):
        response = self.client.post(reverse("analytics:home"), {"text": KNOWN_TEXT})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'id="letter-data"')
        self.assertContains(response, '"r": 4')
        # 已提交的文本回填到表单
        self.assertContains(response, KNOWN_TEXT)

    def test_post_with_blank_text_renders_no_result(self):
        response = self.client.post(reverse("analytics:home"), {"text": "   "})
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, 'id="letter-data"')
