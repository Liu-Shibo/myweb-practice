"""Home page text analytics: count target letter frequencies and render a chart."""
from collections import Counter

from django.shortcuts import render

TARGET_LETTERS = ["r", "i", "m", "e", "s"]


def count_target_letters(text: str) -> dict:
    """Count occurrences of r/i/m/e/s, case-insensitively, ignoring non-letters."""
    counter = Counter(ch.lower() for ch in text if ch.isalpha())
    return {letter: counter.get(letter, 0) for letter in TARGET_LETTERS}


def home(request):
    """Home page: POST submits text, counts frequencies, renders the chart."""
    result = None
    submitted_text = ""
    if request.method == "POST":
        submitted_text = request.POST.get("text", "")
        if submitted_text.strip():
            result = count_target_letters(submitted_text)
    return render(request, "home.html", {"result": result, "submitted_text": submitted_text})
