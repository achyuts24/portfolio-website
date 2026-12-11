from django.core.validators import FileExtensionValidator
from django.db import models
from django.urls import reverse
from django.utils.text import slugify

from .embeds import to_embed_url

VIDEO_EXTENSIONS = ["mp4", "webm", "mov", "m4v", "ogg"]
IMAGE_EXTENSIONS = ["jpg", "jpeg", "png", "gif", "webp", "svg"]


def extract_chatbase_id(value):
    """Accept either the bare chatbot ID or Chatbase's whole embed code / iframe link, and return the ID."""
    import re

    value = (value or "").strip()
    patterns = [
        r'script\.id\s*=\s*["\']([^"\']+)["\']',
        r'chatbotId\s*[:=]\s*["\']([^"\']+)["\']',
        r'chatbot-iframe/([A-Za-z0-9_-]+)',
        r'\bid=["\']([A-Za-z0-9_-]{8,})["\']',
    ]
    for pattern in patterns:
        match = re.search(pattern, value)
        if match:
            return match.group(1)
    return value


class SiteProfile(models.Model):
    """Who you are. There is only ever one of these; edit it in the admin."""

    name = models.CharField(max_length=120, default="Your Name")
    headline = models.CharField(
        max_length=200,
        default="AI & Software Developer",
        help_text="One line under your name, e.g. 'AI Developer | Python | Django'.",
    )
    tagline = models.CharField(
        max_length=300,
        blank=True,
        default="I build practical AI tools: agents, automations and machine-learning models.",
    )
    bio = models.TextField(
        blank=True,
        default=(
            "Write a few paragraphs about yourself here: your background, what you are studying, "
            "the kind of work you enjoy and what you are looking for next.\n\n"
            "Edit this text in the admin under Site profile."
        ),
    )
    photo = models.ImageField(upload_to="profile/", blank=True)
    resume = models.FileField(
        upload_to="profile/",
        blank=True,
        validators=[FileExtensionValidator(["pdf", "doc", "docx"])],
        help_text="Your résumé. A PDF works best.",
    )
    intro_video = models.FileField(
        upload_to="profile/",
        blank=True,
        validators=[FileExtensionValidator(VIDEO_EXTENSIONS)],
        help_text="Optional 'about me' video shown on the home page. MP4 plays in every browser.",
    )
    intro_video_url = models.URLField(
        blank=True, help_text="Or a YouTube / Vimeo / Loom / Google Drive link instead of uploading."
    )
    location = models.CharField(max_length=120, blank=True)
    email = models.EmailField(blank=True)
    linkedin_url = models.URLField(blank=True)
    github_url = models.URLField(blank=True)
    skills = models.TextField(
        blank=True,
        default="Python, Django, LangChain, n8n, Machine Learning, scikit-learn, Prompt Engineering, HTML/CSS, Git",
        help_text="Comma-separated list.",
    )
    assistant_name = models.CharField(
        max_length=60,
        default="my AI assistant",
        help_text="What your Chatbase chatbot is called, e.g. 'Joey'. Used in the 'Ask ...' text.",
    )
    chatbase_bot_id = models.CharField(
        max_length=100,
        blank=True,
        help_text=(
            "Your chatbot ID from chatbase.co (Settings → Embed). "
            "Leave empty to hide the chat bubble. Can also be set with the CHATBASE_BOT_ID env variable."
        ),
    )

    class Meta:
        verbose_name = "Site profile"
        verbose_name_plural = "Site profile"

    def __str__(self):
        return self.name

    @classmethod
    def load(cls):
        profile, _ = cls.objects.get_or_create(pk=1)
        return profile

    def save(self, *args, **kwargs):
        self.pk = 1  # keep it a singleton
        self.chatbase_bot_id = extract_chatbase_id(self.chatbase_bot_id)
        super().save(*args, **kwargs)

    @property
    def bio_intro(self):
        """The first paragraph of the bio, for the short version on the homepage."""
        return self.bio.strip().split("\n\n")[0]

    @property
    def skill_list(self):
        return [s.strip() for s in self.skills.split(",") if s.strip()]

    @property
    def intro_embed_url(self):
        return to_embed_url(self.intro_video_url)

    @property
    def initials(self):
        return "".join(part[0] for part in self.name.split()[:2]).upper() or "?"


class Project(models.Model):
    class Category(models.TextChoices):
        AI_AGENT = "agent", "AI Agent"
        AUTOMATION = "automation", "Automation"
        MACHINE_LEARNING = "ml", "Machine Learning"
        GENERATIVE_AI = "genai", "Generative AI"
        WEB = "web", "Web App"
        OTHER = "other", "Other"

    title = models.CharField(max_length=150)
    slug = models.SlugField(max_length=160, unique=True, blank=True)
    category = models.CharField(max_length=20, choices=Category.choices, default=Category.OTHER)
    summary = models.CharField(max_length=280, help_text="One or two sentences shown on the project card.")
    description = models.TextField(
        blank=True,
        help_text="Full write-up. Blank lines start new paragraphs. Lines starting with '- ' become bullet points.",
    )
    problem = models.TextField("business problem", blank=True, help_text="The business problem this project solves.")
    role = models.TextField("my role", blank=True, help_text="Your role / contribution. Say if it was a team project.")
    challenge = models.TextField("biggest challenge", blank=True, help_text="The hardest part and how you solved it.")
    what_i_learned = models.TextField(blank=True, help_text="Optional: what you learned. Great for interviews.")
    technologies = models.CharField(max_length=300, blank=True, help_text="Comma-separated, e.g. 'Python, LangChain'.")
    thumbnail = models.ImageField(upload_to="projects/thumbnails/", blank=True)
    workflow_json = models.TextField(
        "n8n workflow",
        blank=True,
        help_text="Filled in automatically when you upload an n8n workflow file. Shown as an interactive diagram.",
    )
    live_url = models.URLField(blank=True, help_text="Link to the running project (e.g. your pickleball site).")
    live_url_label = models.CharField(max_length=40, blank=True, default="View live project")
    repo_url = models.URLField(blank=True, help_text="GitHub repository link.")
    order = models.PositiveIntegerField(default=0, help_text="Lower numbers are shown first.")
    is_featured = models.BooleanField(default=True, help_text="Show on the home page.")
    is_published = models.BooleanField(default=True, help_text="Untick to hide from visitors.")
    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["order", "title"]

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.title)[:150] or "project"
            slug, n = base, 2
            while Project.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug, n = f"{base}-{n}", n + 1
            self.slug = slug
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("portfolio:project_detail", kwargs={"slug": self.slug})

    @property
    def thumbnail_is_portrait(self):
        """True for tall thumbnails (like posters), which the card shows whole instead of cropping."""
        try:
            return bool(self.thumbnail) and self.thumbnail.height > self.thumbnail.width
        except (OSError, ValueError):  # missing or unreadable file
            return False

    @property
    def tech_list(self):
        return [t.strip() for t in self.technologies.split(",") if t.strip()]

    @property
    def workflow_node_count(self):
        import json

        try:
            return len(json.loads(self.workflow_json)["nodes"])
        except (ValueError, KeyError, TypeError):
            return 0

    @property
    def videos(self):
        return [m for m in self.media.all() if m.is_video]

    @property
    def images(self):
        return [m for m in self.media.all() if m.kind == ProjectMedia.Kind.IMAGE]

    @property
    def has_video(self):
        return any(m.is_video for m in self.media.all())


class ProjectMedia(models.Model):
    """A video recording, video link or screenshot attached to a project."""

    class Kind(models.TextChoices):
        VIDEO_FILE = "video_file", "Video – uploaded file"
        VIDEO_LINK = "video_link", "Video – YouTube / Vimeo / Loom / Drive link"
        IMAGE = "image", "Image / screenshot"

    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="media")
    kind = models.CharField(max_length=20, choices=Kind.choices, default=Kind.VIDEO_FILE)
    title = models.CharField(max_length=150, blank=True, help_text="e.g. 'Demo walkthrough' or 'Confusion matrix'.")
    caption = models.TextField(blank=True)
    file = models.FileField(
        upload_to="projects/media/",
        blank=True,
        validators=[FileExtensionValidator(VIDEO_EXTENSIONS + IMAGE_EXTENSIONS)],
        help_text="Upload a video (MP4 recommended) or an image.",
    )
    url = models.URLField(blank=True, help_text="For video links: paste the normal share link.")
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["order", "pk"]
        verbose_name = "video / image"
        verbose_name_plural = "videos & images"

    def __str__(self):
        return self.title or self.get_kind_display()

    def clean(self):
        from django.core.exceptions import ValidationError

        ext = self.file.name.rsplit(".", 1)[-1].lower() if self.file else ""
        if self.kind == self.Kind.VIDEO_LINK:
            if not self.url:
                raise ValidationError({"url": "Paste the video link."})
        elif not self.file:
            raise ValidationError({"file": "Choose a file to upload."})
        elif self.kind == self.Kind.VIDEO_FILE and ext not in VIDEO_EXTENSIONS:
            raise ValidationError({"file": f"Video files must be one of: {', '.join(VIDEO_EXTENSIONS)}."})
        elif self.kind == self.Kind.IMAGE and ext not in IMAGE_EXTENSIONS:
            raise ValidationError({"file": f"Images must be one of: {', '.join(IMAGE_EXTENSIONS)}."})

    @property
    def is_video(self):
        return self.kind in {self.Kind.VIDEO_FILE, self.Kind.VIDEO_LINK}

    @property
    def embed_url(self):
        return to_embed_url(self.url)

    @property
    def mime_type(self):
        ext = self.file.name.rsplit(".", 1)[-1].lower() if self.file else ""
        return {"mov": "video/mp4", "m4v": "video/mp4", "webm": "video/webm", "ogg": "video/ogg"}.get(ext, "video/mp4")


class ContactMessage(models.Model):
    name = models.CharField(max_length=120)
    email = models.EmailField()
    message = models.TextField(max_length=5000)
    created = models.DateTimeField(auto_now_add=True)
    is_read = models.BooleanField(default=False)

    class Meta:
        ordering = ["-created"]

    def __str__(self):
        return f"{self.name} – {self.created:%Y-%m-%d}"
