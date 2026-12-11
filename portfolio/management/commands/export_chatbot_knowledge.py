"""
Write everything on the portfolio website into one Markdown file for the Chatbase chatbot.

    python manage.py export_chatbot_knowledge --exclude langchain-job-search-agent

Upload the result (chatbot_knowledge/website_content.txt) to Chatbase as a file source,
together with chatbot_knowledge/resume.txt and your LinkedIn PDF. Run it again and
re-upload whenever you change your profile or projects.
"""

import json
import re
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand

from portfolio.models import Project, ProjectMedia, SiteProfile

OUTPUT = Path(settings.BASE_DIR) / "chatbot_knowledge" / "website_content.txt"
PHONE = re.compile(r"(\+?1[\s.-]?)?\(?\d{3}\)?[\s.-]?\d{3}[\s.-]?\d{4}")


def _display(path):
    try:
        return path.relative_to(settings.BASE_DIR)
    except ValueError:
        return path


def _section(title, body):
    body = (body or "").strip()
    return f"**{title}:**\n{body}\n" if body else ""


class Command(BaseCommand):
    help = "Export the website's profile and projects as a knowledge file for the Chatbase chatbot."

    def add_arguments(self, parser):
        parser.add_argument(
            "--exclude", nargs="*", default=[], metavar="SLUG",
            help="Project slugs to leave out (e.g. unfinished ones).",
        )
        parser.add_argument("--site-url", default="", help="The live portfolio address, once it is online.")

    def handle(self, *args, exclude, site_url, **options):
        profile = SiteProfile.load()
        projects = Project.objects.filter(is_published=True).exclude(slug__in=exclude).prefetch_related("media")
        name = profile.name

        out = [f"# {name}: portfolio website content", ""]
        out.append(
            f"This is everything on {name}'s portfolio website: profile, skills, contact details and projects."
        )
        if site_url:
            out.append(f"Portfolio website: {site_url}")
        out.append("")

        out += ["## About", ""]
        out.append(f"- Name: {name}")
        out.append(f"- Headline: {profile.headline}")
        if profile.tagline:
            out.append(f"- Tagline: {profile.tagline}")
        if profile.location:
            out.append(f"- Location: {profile.location}")
        out += ["", profile.bio.strip(), ""]

        if profile.skill_list:
            out += ["## Skills listed on the website", "", ", ".join(profile.skill_list), ""]

        out += ["## How to contact " + name, ""]
        if profile.email:
            out.append(f"- Email: {profile.email}")
        if profile.linkedin_url:
            out.append(f"- LinkedIn: {profile.linkedin_url}")
        if profile.github_url:
            out.append(f"- GitHub: {profile.github_url}")
        out.append("- The contact form at the bottom of the portfolio home page")
        if profile.resume:
            out.append("- A résumé (PDF) can be downloaded from the portfolio website (the Résumé button at the top).")
        out.append("")

        out += [f"## Projects on the website ({projects.count()})", ""]
        for project in projects:
            out += [f"### {project.title}", ""]
            out.append(f"- Category: {project.get_category_display()}")
            if project.tech_list:
                out.append(f"- Technologies: {', '.join(project.tech_list)}")
            if project.live_url:
                out.append(f"- Live link: {project.live_url}")
            if project.repo_url:
                out.append(f"- Source code: {project.repo_url}")
            if site_url:
                out.append(f"- Project page: {site_url.rstrip('/')}{project.get_absolute_url()}")
            out += ["", _section("Summary", project.summary)]
            out.append(_section("Business problem", project.problem))
            out.append(_section("Key features", project.description))
            out.append(_section(name.split()[0] + "'s role", project.role))
            out.append(_section("Biggest challenge", project.challenge))
            out.append(_section("What " + name.split()[0] + " learned", project.what_i_learned))

            if project.workflow_json:
                try:
                    nodes = [n.get("name", "") for n in json.loads(project.workflow_json)["nodes"]]
                    out.append(_section(
                        "n8n workflow",
                        f"The project page shows the real n8n workflow as an interactive diagram. "
                        f"It has {len(nodes)} nodes: {', '.join(nodes)}.",
                    ))
                except (ValueError, KeyError, TypeError):
                    pass

            media_lines = []
            for item in project.media.all():
                label = {
                    ProjectMedia.Kind.IMAGE: "Image",
                    ProjectMedia.Kind.VIDEO_FILE: "Video",
                    ProjectMedia.Kind.VIDEO_LINK: "Video",
                }[item.kind]
                text = f"- {label}: {item.title}" if item.title else f"- {label}"
                if item.caption:
                    text += f" ({item.caption.strip()})"
                media_lines.append(text)
            if media_lines:
                out.append("**Videos and images on the project page:**\n" + "\n".join(media_lines) + "\n")
            out.append("")

        repos = sorted({p.repo_url for p in projects if "github.com" in p.repo_url})
        if profile.github_url or repos:
            out += ["## GitHub", ""]
            if profile.github_url:
                out.append(f"- Profile: {profile.github_url}")
            for repo in repos:
                kind = "Code snippet (GitHub Gist)" if "gist.github.com" in repo else "Public repository"
                out.append(f"- {kind}: {repo}")
            out.append("")

        text = "\n".join(out)
        text = re.sub(r"\n{3,}", "\n\n", text)
        text, phones = PHONE.subn("[phone number not shared]", text)

        OUTPUT.parent.mkdir(parents=True, exist_ok=True)
        OUTPUT.write_text(text, encoding="utf-8")
        self.stdout.write(self.style.SUCCESS(
            f"Wrote {_display(OUTPUT)} ({projects.count()} projects, {len(text):,} characters)."
        ))
        if exclude:
            self.stdout.write(f"Left out: {', '.join(exclude)}")
        if phones:
            self.stdout.write(f"Removed {phones} phone number(s).")
