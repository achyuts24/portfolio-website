from pathlib import Path

from django.core.management import call_command
from django.core.management.base import BaseCommand

FIXTURE = Path(__file__).resolve().parents[2] / "fixtures" / "portfolio_content.json"


class Command(BaseCommand):
    help = (
        "Save your profile and projects (as edited in the admin) to "
        "portfolio/fixtures/portfolio_content.json so they can be committed and deployed."
    )

    def handle(self, *args, **options):
        FIXTURE.parent.mkdir(parents=True, exist_ok=True)
        call_command(
            "dumpdata",
            "portfolio.siteprofile", "portfolio.project", "portfolio.projectmedia",
            indent=2, output=str(FIXTURE), verbosity=0,
        )
        self.stdout.write(self.style.SUCCESS(f"Saved content to {FIXTURE}"))
        self.stdout.write("Commit it together with the media/ folder, then redeploy.")
