from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.db import transaction

from portfolio.models import Project, ProjectMedia, SiteProfile

from .export_content import FIXTURE


class Command(BaseCommand):
    help = "Replace the profile and projects in the database with portfolio/fixtures/portfolio_content.json."

    def handle(self, *args, **options):
        if not FIXTURE.exists():
            self.stdout.write("No saved content file found; keeping the starter content.")
            return
        with transaction.atomic():
            ProjectMedia.objects.all().delete()
            Project.objects.all().delete()
            SiteProfile.objects.all().delete()
            call_command("loaddata", str(FIXTURE), verbosity=0)
        self.stdout.write(self.style.SUCCESS(
            f"Loaded {Project.objects.count()} projects and {ProjectMedia.objects.count()} videos/images."
        ))
