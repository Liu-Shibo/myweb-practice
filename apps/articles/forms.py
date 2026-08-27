from django import forms

from .models import Article


class ArticleForm(forms.ModelForm):
    """Create/edit form; the author is set by the view, never by the form."""

    class Meta:
        model = Article
        fields = ("title", "content", "status")
        widgets = {
            "content": forms.Textarea(attrs={"rows": 12}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.setdefault("class", "form-control")
        self.fields["status"].widget.attrs["class"] = "form-select"
