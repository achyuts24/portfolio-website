import shutil
import tempfile

from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse

from .embeds import to_embed_url
from .models import ContactMessage, Project, ProjectMedia, SiteProfile


class EmbedUrlTests(TestCase):
    def test_providers(self):
        cases = {
            "https://www.youtube.com/watch?v=dQw4w9WgXcQ&t=10": "https://www.youtube-nocookie.com/embed/dQw4w9WgXcQ",
            "https://youtu.be/dQw4w9WgXcQ?si=abc": "https://www.youtube-nocookie.com/embed/dQw4w9WgXcQ",
            "https://youtube.com/shorts/dQw4w9WgXcQ": "https://www.youtube-nocookie.com/embed/dQw4w9WgXcQ",
            "https://vimeo.com/123456789": "https://player.vimeo.com/video/123456789",
            "https://vimeo.com/123456789/abcdef12": "https://player.vimeo.com/video/123456789?h=abcdef12",
            "https://www.loom.com/share/0123abcd": "https://www.loom.com/embed/0123abcd",
            "https://drive.google.com/file/d/FILE_ID/view?usp=sharing": "https://drive.google.com/file/d/FILE_ID/preview",
            "": "",
        }
        for url, expected in cases.items():
            self.assertEqual(to_embed_url(url), expected, url)


class PageTests(TestCase):
    def test_seeded_projects_present(self):
        slugs = set(Project.objects.values_list("slug", flat=True))
        self.assertTrue({"n8n-handyman-agent", "langchain-job-search-agent", "movie-trailer",
                         "handwritten-digit-classifier", "pickleball"} <= slugs)

    def test_pages_render(self):
        self.assertContains(self.client.get(reverse("portfolio:home")), "Handyman")
        self.assertContains(self.client.get(reverse("portfolio:project_list")), "Pickleball")
        for project in Project.objects.all():
            self.assertEqual(self.client.get(project.get_absolute_url()).status_code, 200)
        self.assertEqual(self.client.get("/projects/does-not-exist/").status_code, 404)

    def test_category_filter(self):
        response = self.client.get(reverse("portfolio:project_list") + "?category=ml")
        self.assertContains(response, "Digit")
        self.assertNotContains(response, "Pickleball Project</a>")

    def test_unpublished_hidden(self):
        Project.objects.filter(slug="movie-trailer").update(is_published=False)
        self.assertEqual(self.client.get("/projects/movie-trailer/").status_code, 404)

    def test_chatbase_only_when_configured(self):
        self.assertNotContains(self.client.get("/"), "chatbase.co/embed")
        profile = SiteProfile.load()
        profile.chatbase_bot_id = "abc123"
        profile.assistant_name = "Joey"
        profile.save()
        response = self.client.get("/")
        self.assertContains(response, "chatbase.co/embed.min.js")
        self.assertContains(response, '"abc123"')
        self.assertContains(response, "Ask Joey about me")

    def test_contact_form(self):
        response = self.client.post("/contact/", {"name": "Ada", "email": "ada@example.com", "message": "Hi!"})
        self.assertRedirects(response, "/contact/", fetch_redirect_response=False)
        self.assertEqual(ContactMessage.objects.count(), 1)
        self.assertContains(self.client.get("/contact/"), "Thanks for your message")
        # Honeypot filled in -> silently dropped
        self.client.post("/contact/", {"name": "Bot", "email": "b@example.com", "message": "spam", "website": "x"})
        self.assertEqual(ContactMessage.objects.count(), 1)
        # Invalid -> errors shown
        response = self.client.post("/contact/", {"name": "", "email": "nope", "message": ""})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(ContactMessage.objects.count(), 1)

    def test_required_pages(self):
        """The assignment's required pages: Home, About, Projects, detail pages, Skills, Résumé, Contact."""
        profile = SiteProfile.load()
        profile.bio = "First paragraph.\n\nSecond paragraph."
        profile.skills = "Python, LangChain, Power BI"
        profile.save()
        for name in ("home", "about", "project_list", "skills", "resume", "contact"):
            self.assertEqual(self.client.get(reverse(f"portfolio:{name}")).status_code, 200, name)
        home = self.client.get("/")
        self.assertContains(home, "First paragraph.")
        self.assertNotContains(home, "Second paragraph.")  # the full bio is on the About page
        self.assertContains(self.client.get("/about/"), "Second paragraph.")
        skills = self.client.get("/skills/")
        self.assertContains(skills, 'href="/projects/langchain-job-search-agent/"')  # LangChain -> its project
        self.assertContains(skills, "Coursework and work experience")  # Power BI has no project
        self.assertContains(self.client.get("/about/"), 'class="active"')

    def test_detail_page_sections(self):
        project = Project.objects.get(slug="langchain-job-search-agent")
        project.problem, project.role, project.challenge = "Biz problem.", "I built it.", "The hard part."
        project.save()
        page = self.client.get(project.get_absolute_url())
        for text in ("Business problem", "Tools used", "Key features", "My role", "I built it.",
                     "Biggest challenge", "The hard part.", "What I learned"):
            self.assertContains(page, text)


class MediaTests(TestCase):
    def setUp(self):
        self.media_root = tempfile.mkdtemp()
        self.override = override_settings(MEDIA_ROOT=self.media_root)
        self.override.enable()
        self.project = Project.objects.get(slug="movie-trailer")
        self.video = ProjectMedia.objects.create(
            project=self.project, kind=ProjectMedia.Kind.VIDEO_FILE, title="Demo",
            file=SimpleUploadedFile("demo.mp4", b"0123456789" * 100, content_type="video/mp4"),
        )
        ProjectMedia.objects.create(
            project=self.project, kind=ProjectMedia.Kind.VIDEO_LINK, url="https://youtu.be/dQw4w9WgXcQ",
        )

    def tearDown(self):
        self.override.disable()
        shutil.rmtree(self.media_root, ignore_errors=True)

    def test_detail_shows_videos(self):
        response = self.client.get(self.project.get_absolute_url())
        self.assertContains(response, "<video")
        self.assertContains(response, self.video.file.url)
        self.assertContains(response, "youtube-nocookie.com/embed/dQw4w9WgXcQ")

    def test_full_and_range_requests(self):
        url = self.video.file.url
        full = self.client.get(url)
        self.assertEqual(full.status_code, 200)
        self.assertEqual(full["Accept-Ranges"], "bytes")
        self.assertEqual(len(b"".join(full.streaming_content)), 1000)

        part = self.client.get(url, headers={"Range": "bytes=10-19"})
        self.assertEqual(part.status_code, 206)
        self.assertEqual(part["Content-Range"], "bytes 10-19/1000")
        self.assertEqual(b"".join(part.streaming_content), b"0123456789")

        tail = self.client.get(url, headers={"Range": "bytes=-5"})
        self.assertEqual(b"".join(tail.streaming_content), b"56789")

        open_ended = self.client.get(url, headers={"Range": "bytes=990-"})
        self.assertEqual(open_ended["Content-Range"], "bytes 990-999/1000")

        bad = self.client.get(url, headers={"Range": "bytes=5000-"})
        self.assertEqual(bad.status_code, 416)

    def test_path_traversal_blocked(self):
        self.assertEqual(self.client.get("/media/../manage.py").status_code, 404)
        self.assertEqual(self.client.get("/media/missing.mp4").status_code, 404)


class ContentRoundTripTests(TestCase):
    def test_export_then_import(self):
        from .management.commands import export_content

        tmp = tempfile.mkdtemp()
        fixture = export_content.FIXTURE.__class__(tmp) / "content.json"
        original = export_content.FIXTURE
        export_content.FIXTURE = fixture
        from .management.commands import import_content
        import_content.FIXTURE = fixture
        try:
            Project.objects.filter(slug="pickleball").update(live_url="https://example.com/pickleball")
            call_command("export_content", stdout=open("/dev/null", "w"))
            Project.objects.all().delete()
            call_command("import_content", stdout=open("/dev/null", "w"))
            self.assertEqual(Project.objects.get(slug="pickleball").live_url, "https://example.com/pickleball")
            self.assertEqual(Project.objects.count(), 5)
        finally:
            export_content.FIXTURE = original
            import_content.FIXTURE = original
            shutil.rmtree(tmp, ignore_errors=True)


class AdminUploadTests(TestCase):
    def setUp(self):
        from django.contrib.auth.models import User

        self.media_root = tempfile.mkdtemp()
        self.override = override_settings(MEDIA_ROOT=self.media_root)
        self.override.enable()
        User.objects.create_superuser("admin", "a@example.com", "pw-12345-xyz")
        self.client.login(username="admin", password="pw-12345-xyz")

    def tearDown(self):
        self.override.disable()
        shutil.rmtree(self.media_root, ignore_errors=True)

    def test_admin_pages_render(self):
        project = Project.objects.first()
        for url in ["/admin/", "/admin/portfolio/project/", f"/admin/portfolio/project/{project.pk}/change/",
                    "/admin/portfolio/project/add/", "/admin/portfolio/siteprofile/1/change/",
                    "/admin/portfolio/contactmessage/"]:
            self.assertEqual(self.client.get(url).status_code, 200, url)

    def test_upload_video_through_admin(self):
        project = Project.objects.get(slug="n8n-handyman-agent")
        data = {
            "title": project.title, "slug": project.slug, "category": project.category,
            "summary": project.summary, "technologies": project.technologies,
            "description": project.description, "problem": "", "what_i_learned": "",
            "live_url": "", "live_url_label": "View", "repo_url": "", "order": 1,
            "is_featured": "on", "is_published": "on",
            "media-TOTAL_FORMS": "2", "media-INITIAL_FORMS": "0", "media-MIN_NUM_FORMS": "0", "media-MAX_NUM_FORMS": "1000",
            "media-0-kind": "video_file", "media-0-title": "Demo", "media-0-caption": "", "media-0-url": "", "media-0-order": "0",
            "media-0-file": SimpleUploadedFile("demo.mp4", b"x" * 2048, content_type="video/mp4"),
            "media-1-kind": "video_file", "media-1-title": "", "media-1-caption": "", "media-1-url": "", "media-1-order": "0",
        }
        response = self.client.post(f"/admin/portfolio/project/{project.pk}/change/", data)
        self.assertEqual(response.status_code, 302, getattr(response, "context", None) and response.context.get("errors"))
        self.assertEqual(project.media.count(), 1)
        self.assertContains(self.client.get(project.get_absolute_url()), "<video")

    def test_wrong_file_type_rejected(self):
        project = Project.objects.get(slug="n8n-handyman-agent")
        media = ProjectMedia(project=project, kind=ProjectMedia.Kind.VIDEO_FILE,
                             file=SimpleUploadedFile("shot.png", b"png"))
        from django.core.exceptions import ValidationError
        with self.assertRaises(ValidationError):
            media.full_clean()


SAMPLE_WORKFLOW = {
    "name": "Handyman agent",
    "nodes": [
        {"id": "a1", "name": "Chat Trigger", "type": "@n8n/n8n-nodes-langchain.chatTrigger", "typeVersion": 1.1,
         "position": [0, 0], "webhookId": "secret-webhook-id", "parameters": {"public": True}},
        {"id": "a2", "name": "HTTP Request", "type": "n8n-nodes-base.httpRequest", "typeVersion": 4.2, "position": [300, 0],
         "credentials": {"httpHeaderAuth": {"id": "9", "name": "My key"}},
         "parameters": {"url": "https://api.example.com", "headerParameters": {"parameters": [
             {"name": "Authorization", "value": "Bearer abcdefghijklmnop1234"}]},
             "apiKey": "plain-key-123", "sendTo": "owner.private@gmail.com",
             "message": "Hi, reply to me at owner.private@gmail.com or ={{ $json.email }}", "expr": "={{ $json.token }}", "note": "sk-abcdefghijklmnopqrstuvwxyz"}},
    ],
    "connections": {"Chat Trigger": {"main": [[{"node": "HTTP Request", "type": "main", "index": 0}]]}},
    "pinData": {"Chat Trigger": [{"json": {"customer": "Jane Doe, 555-1234"}}]},
    "meta": {"instanceId": "abc"},
}


class WorkflowTests(TestCase):
    def test_clean_removes_secrets_and_private_data(self):
        import json

        from .n8n import WorkflowError, clean_workflow

        text, removed, emails = clean_workflow(json.dumps(SAMPLE_WORKFLOW))
        data = json.loads(text)
        self.assertEqual(set(data), {"name", "nodes", "connections"})
        self.assertNotIn("Jane Doe", text)
        self.assertNotIn("secret-webhook-id", text)
        self.assertNotIn("plain-key-123", text)
        self.assertNotIn("abcdefghijklmnop1234", text)
        self.assertNotIn("sk-abcdef", text)
        self.assertNotIn("My key", text)
        self.assertIn("={{ $json.token }}", text)  # n8n expressions are not secrets
        self.assertEqual(removed, 3)
        self.assertEqual(emails, 2)
        self.assertNotIn("owner.private", text)
        self.assertIn("={{ $json.email }}", text)
        self.assertEqual(len(data["nodes"]), 2)
        for bad in ["not json", "{}", '{"nodes": []}', "[1,2]"]:
            with self.assertRaises(WorkflowError):
                clean_workflow(bad)

    def test_admin_upload_page_and_download(self):
        import json

        from django.contrib.auth.models import User

        User.objects.create_superuser("admin", "a@example.com", "pw-12345-xyz")
        self.client.login(username="admin", password="pw-12345-xyz")
        project = Project.objects.get(slug="n8n-handyman-agent")
        data = {
            "title": project.title, "slug": project.slug, "category": project.category,
            "summary": project.summary, "technologies": "", "description": "", "problem": "", "what_i_learned": "",
            "live_url": "", "live_url_label": "View", "repo_url": "", "order": 1, "is_published": "on",
            "media-TOTAL_FORMS": "0", "media-INITIAL_FORMS": "0", "media-MIN_NUM_FORMS": "0", "media-MAX_NUM_FORMS": "1000",
            "workflow_file": SimpleUploadedFile("wf.json", json.dumps(SAMPLE_WORKFLOW).encode()),
        }
        url = f"/admin/portfolio/project/{project.pk}/change/"
        self.assertEqual(self.client.post(url, data).status_code, 302)
        project.refresh_from_db()
        self.assertIn("HTTP Request", project.workflow_json)
        self.assertNotIn("plain-key-123", project.workflow_json)
        self.assertContains(self.client.get(url), "2 nodes")

        page = self.client.get(project.get_absolute_url())
        self.assertContains(page, "<n8n-demo")
        self.assertContains(page, "n8n-demo.bundled.js")
        self.assertContains(page, "&quot;Chat Trigger&quot;")  # JSON safely escaped in the attribute

        download = self.client.get(f"/projects/{project.slug}/workflow.json")
        self.assertEqual(download["Content-Type"], "application/json")
        self.assertEqual(json.loads(download.content)["name"], "Handyman agent")
        self.assertEqual(self.client.get("/projects/pickleball/workflow.json").status_code, 404)
        self.assertNotContains(self.client.get("/projects/pickleball/"), "n8n-demo")

        # Bad file -> error shown, nothing saved
        data["workflow_file"] = SimpleUploadedFile("wf.json", b"hello")
        self.assertContains(self.client.post(url, data), "valid JSON")

        # Remove it again
        del data["workflow_file"]
        data["remove_workflow"] = "on"
        self.client.post(url, data)
        project.refresh_from_db()
        self.assertEqual(project.workflow_json, "")


class ProseFilterTests(TestCase):
    def test_paragraphs_and_bullets(self):
        from .templatetags.portfolio_tags import prose

        self.assertEqual(str(prose("Hi\nthere\n\n- a\n- b")), "<p>Hi<br>there</p><ul><li>a</li><li>b</li></ul>")
        self.assertEqual(str(prose("Try it:\n- one\n- two\nBye")),
                         "<p>Try it:</p><ul><li>one</li><li>two</li></ul><p>Bye</p>")
        self.assertEqual(str(prose("<b>x</b>")), "<p>&lt;b&gt;x&lt;/b&gt;</p>")
        self.assertEqual(str(prose("")), "")


class ChatbotKnowledgeTests(TestCase):
    def test_export(self):
        from pathlib import Path
        from unittest import mock

        from .management.commands import export_chatbot_knowledge as cmd

        profile = SiteProfile.load()
        profile.bio = "Call me at (925) 555-0123 any time."
        profile.save()
        Project.objects.filter(slug="pickleball").update(live_url="https://example.com/pb")
        tmp = Path(tempfile.mkdtemp()) / "out.md"
        try:
            with mock.patch.object(cmd, "OUTPUT", tmp):
                call_command("export_chatbot_knowledge", "--exclude", "langchain-job-search-agent",
                             stdout=open("/dev/null", "w"))
            text = tmp.read_text()
        finally:
            shutil.rmtree(tmp.parent, ignore_errors=True)
        self.assertIn("Pickleball Project", text)
        self.assertIn("https://example.com/pb", text)
        self.assertNotIn("AI Job Search Agent", text)
        self.assertNotIn("555-0123", text)
        self.assertIn("[phone number not shared]", text)


class ChatbaseIdTests(TestCase):
    def test_extracts_id_from_pasted_code(self):
        from .models import extract_chatbase_id

        new_style = '<script>(function(){const onLoad=function(){const script=document.createElement("script");script.src="https://www.chatbase.co/embed.min.js";script.id="AbC123xyz_-9";script.domain="www.chatbase.co";}})();</script>'
        old_style = '<script>window.embeddedChatbotConfig = {chatbotId: "OldId12345", domain: "www.chatbase.co"}</script>'
        iframe = '<iframe src="https://www.chatbase.co/chatbot-iframe/IfrId98765" width="100%"></iframe>'
        self.assertEqual(extract_chatbase_id(new_style), "AbC123xyz_-9")
        self.assertEqual(extract_chatbase_id(old_style), "OldId12345")
        self.assertEqual(extract_chatbase_id(iframe), "IfrId98765")
        self.assertEqual(extract_chatbase_id("  PlainId123 "), "PlainId123")
        self.assertEqual(extract_chatbase_id(""), "")
        profile = SiteProfile.load()
        profile.chatbase_bot_id = new_style
        profile.save()
        self.assertEqual(SiteProfile.load().chatbase_bot_id, "AbC123xyz_-9")


class ChatbaseAdminTests(TestCase):
    def test_paste_full_embed_code_in_admin(self):
        from django.contrib.auth.models import User

        from .admin import SiteProfileAdminForm

        profile = SiteProfile.load()
        data = {f: getattr(profile, f) for f in ["name", "headline", "tagline", "bio", "location", "email",
                                                 "linkedin_url", "github_url", "skills", "intro_video_url",
                                                 "assistant_name"]}
        code = ('<script>(function(){if(!window.chatbase){}const onLoad=function(){const script=document.createElement("script");'
                'script.src="https://www.chatbase.co/embed.min.js";script.id="RealBot_ID-123";'
                'script.domain="www.chatbase.co";document.body.appendChild(script)};})();</script>') * 2
        form = SiteProfileAdminForm(data={**data, "chatbase_bot_id": code}, instance=profile)
        self.assertTrue(form.is_valid(), form.errors)
        form.save()
        self.assertEqual(SiteProfile.load().chatbase_bot_id, "RealBot_ID-123")
        self.assertContains(self.client.get("/"), '"RealBot_ID-123"')

        bad = SiteProfileAdminForm(data={**data, "chatbase_bot_id": "<div>nothing here</div>"}, instance=profile)
        self.assertFalse(bad.is_valid())
