from django.conf import settings
from django.contrib import admin
from django.urls import include, path, re_path

from portfolio.media_views import serve_media

admin.site.site_header = "Portfolio admin"
admin.site.site_title = "Portfolio admin"
admin.site.index_title = "Manage your portfolio"

urlpatterns = [
    path("admin/", admin.site.urls),
    re_path(r"^%s(?P<path>.+)$" % settings.MEDIA_URL.lstrip("/"), serve_media, name="media"),
    path("", include("portfolio.urls")),
]
