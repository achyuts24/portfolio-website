from django.conf import settings
from django.db.utils import DatabaseError

from .models import SiteProfile


def site_profile(request):
    """Make your profile and Chatbase bot ID available on every page."""
    try:
        profile = SiteProfile.load()
    except DatabaseError:  # e.g. before migrations have run
        profile = SiteProfile()
    return {
        "profile": profile,
        "chatbase_bot_id": (profile.chatbase_bot_id or settings.CHATBASE_BOT_ID).strip(),
    }
