"""Home page text analytics: count target letter frequencies and render a chart."""
from collections import Counter

from django.shortcuts import render

TARGET_LETTERS = ["r", "i", "m", "e", "s"]


def count_target_letters(text: str) -> dict:
    """统计 r/i/m/e/s 五个字母出现次数,不区分大小写,忽略非字母字符"""
    counter = Counter(ch.lower() for ch in text if ch.isalpha())
    return {letter: counter.get(letter, 0) for letter in TARGET_LETTERS}


def home(request):
    """首页:POST 提交文本 → 计算频率 → 渲染图表"""
    result = None
    submitted_text = ""
    if request.method == "POST":
        submitted_text = request.POST.get("text", "")
        if submitted_text.strip():
            result = count_target_letters(submitted_text)
    return render(request, "home.html", {"result": result, "submitted_text": submitted_text})
