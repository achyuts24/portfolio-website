from django import forms
from django.contrib import admin, messages
from django.utils.html import format_html

from .models import ContactMessage, Project, ProjectMedia, SiteProfile, extract_chatbase_id
from .n8n import WorkflowError, clean_workflow


class SiteProfileAdminForm(forms.ModelForm):
    chatbase_bot_id = forms.CharField(
        label="Chatbase bot ID",
        required=False,
        max_length=10000,
        widget=forms.TextInput(attrs={"size": 60}),
        help_text="Paste your chatbot ID from Chatbase (Deploy → Embed). Pasting the whole embed code also works; "
                  "the ID is picked out automatically. Leave empty to hide the chat bubble.",
    )

    class Meta:
        model = SiteProfile
        fields = "__all__"

    def clean_chatbase_bot_id(self):
        value = extract_chatbase_id(self.cleaned_data.get("chatbase_bot_id", ""))
        if len(value) > 100 or any(c in value for c in "<>(){} ;"):
            raise forms.ValidationError("Couldn't find the chatbot ID in that. Paste just the ID from Chatbase.")
        return value


@admin.register(SiteProfile)
class SiteProfileAdmin(admin.ModelAdmin):
    form = SiteProfileAdminForm
    fieldsets = (
        ("About you", {"fields": ("name", "headline", "tagline", "bio", "photo", "location", "skills")}),
        ("Intro video (optional)", {"fields": ("intro_video", "intro_video_url")}),
        ("Contact & links", {"fields": ("email", "linkedin_url", "github_url", "resume")}),
        ("AI chatbot (Chatbase)", {"fields": ("assistant_name", "chatbase_bot_id")}),
    )

    def has_add_permission(self, request):
        return not SiteProfile.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False


class ProjectMediaInline(admin.StackedInline):
    model = ProjectMedia
    extra = 1
    fields = ("kind", "title", "file", "url", "caption", "order")


class ProjectAdminForm(forms.ModelForm):
    workflow_file = forms.FileField(
        label="Upload n8n workflow (.json)",
        required=False,
        help_text="In n8n: open the workflow → ⋯ menu (top right) → Download. Upload that file here. "
                  "API keys, email addresses and test data are removed automatically before it is shown.",
    )
    remove_workflow = forms.BooleanField(label="Remove the n8n workflow", required=False)

    class Meta:
        model = Project
        exclude = ["workflow_json"]

    def clean(self):
        cleaned = super().clean()
        upload = cleaned.get("workflow_file")
        self.removed_secrets = self.hidden_emails = 0
        if upload:
            if upload.size > 5 * 1024 * 1024:
                self.add_error("workflow_file", "That file is too big to be an n8n workflow (over 5 MB).")
            else:
                try:
                    self.instance.workflow_json, self.removed_secrets, self.hidden_emails = clean_workflow(
                        upload.read()
                    )
                except WorkflowError as err:
                    self.add_error("workflow_file", str(err))
        elif cleaned.get("remove_workflow"):
            self.instance.workflow_json = ""
        return cleaned


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    form = ProjectAdminForm
    list_display = ("title", "category", "order", "is_featured", "is_published", "media_count", "view_link")
    list_editable = ("order", "is_featured", "is_published")
    list_filter = ("category", "is_published", "is_featured")
    search_fields = ("title", "summary", "description", "technologies")
    prepopulated_fields = {"slug": ("title",)}
    inlines = [ProjectMediaInline]
    readonly_fields = ("workflow_status",)

    @admin.display(description="Current workflow")
    def workflow_status(self, obj):
        if obj and obj.workflow_json:
            return format_html(
                '✅ Uploaded ({} nodes). <a href="{}" target="_blank">See it on the project page ↗</a>',
                obj.workflow_node_count, obj.get_absolute_url(),
            )
        return "None uploaded"

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        if form.cleaned_data.get("workflow_file"):
            note = "n8n workflow uploaded."
            if form.removed_secrets:
                note += f" {form.removed_secrets} API key / password value(s) were removed."
            if form.hidden_emails:
                note += f" {form.hidden_emails} email address(es) were replaced with hidden@example.com."
            self.message_user(request, note, messages.SUCCESS)

    fieldsets = (
        (None, {"fields": ("title", "slug", "category", "summary", "technologies", "thumbnail")}),
        ("Write-up", {"fields": ("problem", "description", "role", "challenge", "what_i_learned")}),
        ("Links", {"fields": ("live_url", "live_url_label", "repo_url")}),
        ("n8n workflow (for n8n projects)", {"fields": ("workflow_status", "workflow_file", "remove_workflow")}),
        ("Display", {"fields": ("order", "is_featured", "is_published")}),
    )

    @admin.display(description="Videos / images")
    def media_count(self, obj):
        return obj.media.count()

    @admin.display(description="Page")
    def view_link(self, obj):
        return format_html('<a href="{}" target="_blank">View ↗</a>', obj.get_absolute_url())


@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = ("name", "email", "created", "is_read")
    list_editable = ("is_read",)
    list_filter = ("is_read",)
    readonly_fields = ("name", "email", "message", "created")
    search_fields = ("name", "email", "message")

    def has_add_permission(self, request):
        return False
