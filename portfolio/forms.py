from django import forms

from .models import ContactMessage


class ContactForm(forms.ModelForm):
    # Hidden "honeypot" field: real visitors never see it, spam bots fill it in.
    website = forms.CharField(required=False, widget=forms.HiddenInput)

    class Meta:
        model = ContactMessage
        fields = ["name", "email", "message"]
        widgets = {
            "name": forms.TextInput(attrs={"placeholder": "Your name", "autocomplete": "name"}),
            "email": forms.EmailInput(attrs={"placeholder": "you@example.com", "autocomplete": "email"}),
            "message": forms.Textarea(attrs={"placeholder": "Say hello…", "rows": 5}),
        }

    def is_spam(self):
        return bool(self.cleaned_data.get("website"))
