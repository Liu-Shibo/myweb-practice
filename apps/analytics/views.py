"""Text analytics: count user-selected letter frequencies and render a chart."""
import string
from collections import Counter

from django.shortcuts import render

ALPHABET = list(string.ascii_lowercase)  # 26 letters shown in the selection UI
DEFAULT_LETTERS = ["r", "i", "m", "e", "s"]  # original assignment target letters


def count_target_letters(text: str, letters=None) -> dict:
    """Count occurrences of the selected letters, case-insensitively.

    Ignores non-letter characters. Defaults to r/i/m/e/s (the original
    assignment letters); the result only contains the requested letters,
    in request order.
    """
    selected = letters or DEFAULT_LETTERS
    counter = Counter(ch.lower() for ch in text if ch.isalpha())
    return {letter: counter.get(letter, 0) for letter in selected}


def home(request):
    """Analytics page: POST counts the selected letters, GET shows the form."""
    selected_letters = DEFAULT_LETTERS
    result = None
    submitted_text = ""
    error = None
    if request.method == "POST":
        submitted_text = request.POST.get("text", "")
        requested = [ch for ch in request.POST.getlist("letters") if ch in ALPHABET]
        if not submitted_text.strip():
            if requested:
                selected_letters = requested  # keep the choice, nothing to count
        elif not requested:
            error = "Select at least one letter."
        else:
            selected_letters = requested
            result = count_target_letters(submitted_text, requested)
    return render(
        request,
        "home.html",
        {
            "alphabet": ALPHABET,
            "selected_letters": selected_letters,
            "result": result,
            "submitted_text": submitted_text,
            "error": error,
        },
    )
