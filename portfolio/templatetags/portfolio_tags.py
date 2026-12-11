from django import template
from django.utils.html import escape
from django.utils.safestring import mark_safe

register = template.Library()


@register.filter
def prose(text):
    """Blank lines -> paragraphs; lines starting with '- ' or '* ' -> bullet lists."""
    if not text:
        return ""
    html = []
    for block in text.replace("\r\n", "\n").split("\n\n"):
        lines = [line.rstrip() for line in block.strip().split("\n") if line.strip()]
        # Group consecutive lines into runs of plain text and runs of bullets,
        # so "Intro sentence:" followed by "- item" lines becomes a paragraph plus a list.
        runs = []
        for line in lines:
            is_bullet = line.lstrip().startswith(("- ", "* "))
            if runs and runs[-1][0] == is_bullet:
                runs[-1][1].append(line)
            else:
                runs.append((is_bullet, [line]))
        for is_bullet, run in runs:
            if is_bullet:
                html.append("<ul>" + "".join(f"<li>{escape(l.lstrip()[2:])}</li>" for l in run) + "</ul>")
            else:
                html.append("<p>" + "<br>".join(escape(l) for l in run) + "</p>")
    return mark_safe("".join(html))
