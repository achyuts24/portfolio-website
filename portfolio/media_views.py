"""
Serve uploaded files from MEDIA_ROOT, with HTTP Range support.

Django's built-in static `serve` view always sends the whole file. Browsers ask
for videos in pieces ("Range" requests) so they can start playing quickly and
let you skip ahead; Safari refuses to play video at all without them. This view
answers those requests properly, both locally and on the hosted site.
"""

import mimetypes
import os
import re

from django.conf import settings
from django.core.exceptions import SuspiciousFileOperation
from django.http import FileResponse, Http404, HttpResponse, StreamingHttpResponse
from django.utils._os import safe_join
from django.views.decorators.clickjacking import xframe_options_sameorigin
from django.views.decorators.http import require_safe

_RANGE = re.compile(r"bytes=(\d*)-(\d*)")
_CHUNK = 64 * 1024


def _read_range(path, start, length):
    with open(path, "rb") as fh:
        fh.seek(start)
        remaining = length
        while remaining > 0:
            chunk = fh.read(min(_CHUNK, remaining))
            if not chunk:
                break
            remaining -= len(chunk)
            yield chunk


@xframe_options_sameorigin
@require_safe
def serve_media(request, path):
    try:
        full_path = safe_join(settings.MEDIA_ROOT, path)
    except SuspiciousFileOperation:
        raise Http404("Not found")
    if not os.path.isfile(full_path):
        raise Http404("Not found")

    size = os.path.getsize(full_path)
    content_type = mimetypes.guess_type(full_path)[0] or "application/octet-stream"
    if full_path.lower().endswith(".mov"):
        content_type = "video/mp4"  # lets Chrome/Firefox play H.264 .mov recordings

    match = _RANGE.fullmatch(request.headers.get("Range", "").strip())
    if match and size > 0:
        first, last = match.groups()
        if first == "" and last == "":
            match = None
        elif first == "":  # "bytes=-500" means the last 500 bytes
            start, end = max(size - int(last), 0), size - 1
        else:
            start = int(first)
            end = min(int(last), size - 1) if last else size - 1
        if match and (start >= size or start > end):
            response = HttpResponse(status=416)
            response["Content-Range"] = f"bytes */{size}"
            return response

    if match and size > 0:
        length = end - start + 1
        body = _read_range(full_path, start, length) if request.method == "GET" else []
        response = StreamingHttpResponse(body, status=206, content_type=content_type)
        response["Content-Length"] = str(length)
        response["Content-Range"] = f"bytes {start}-{end}/{size}"
    else:
        response = FileResponse(open(full_path, "rb"), content_type=content_type)
        response["Content-Length"] = str(size)

    response["Accept-Ranges"] = "bytes"
    response["Cache-Control"] = "public, max-age=3600"
    return response
