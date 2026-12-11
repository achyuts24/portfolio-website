import re

from django.contrib import messages
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render

from .forms import ContactForm
from .models import Project, SiteProfile


def _published():
    return Project.objects.filter(is_published=True).prefetch_related("media")


def home(request):
    featured = _published().filter(is_featured=True)
    return render(request, "portfolio/home.html", {
        "projects": featured if featured.exists() else _published(),
    })


def about(request):
    return render(request, "portfolio/about.html")


def skills(request):
    """Core skills from the profile, plus every tool used in the projects and where."""
    projects = list(_published())
    core = []
    for skill in SiteProfile.load().skill_list:
        name = skill.split(" (")[0]  # "MCP (Model Context Protocol)" -> "MCP"
        whole_word = re.compile(rf"\b{re.escape(name)}\b", re.IGNORECASE)
        used_in = [p for p in projects
                   if any(whole_word.search(t) for t in p.tech_list)
                   or whole_word.search(f"{p.title} {p.summary} {p.description}")]
        core.append({"name": skill, "projects": used_in})
    tools = {}
    for project in projects:
        for tech in project.tech_list:
            tools.setdefault(tech, []).append(project)
    tools = sorted(tools.items(), key=lambda item: (-len(item[1]), item[0].lower()))
    return render(request, "portfolio/skills.html", {"core": core, "tools": tools})


def resume(request):
    return render(request, "portfolio/resume.html")


def contact(request):
    if request.method == "POST":
        form = ContactForm(request.POST)
        if form.is_valid():
            if not form.is_spam():
                form.save()
            messages.success(request, "Thanks for your message! I'll get back to you soon.")
            return redirect("portfolio:contact")
    else:
        form = ContactForm()
    return render(request, "portfolio/contact.html", {"form": form})


def project_list(request):
    projects = _published()
    category = request.GET.get("category", "")
    valid = dict(Project.Category.choices)
    if category in valid:
        projects = projects.filter(category=category)
    used = set(_published().values_list("category", flat=True))
    categories = [(value, label) for value, label in Project.Category.choices if value in used]
    return render(request, "portfolio/project_list.html", {
        "projects": projects,
        "categories": categories,
        "active_category": category if category in valid else "",
    })


def project_detail(request, slug):
    project = get_object_or_404(_published(), slug=slug)
    ordered = list(_published())
    index = next(i for i, p in enumerate(ordered) if p.pk == project.pk)
    return render(request, "portfolio/project_detail.html", {
        "project": project,
        "prev_project": ordered[index - 1] if index > 0 else None,
        "next_project": ordered[index + 1] if index + 1 < len(ordered) else None,
    })


def project_workflow(request, slug):
    """Download the (cleaned) n8n workflow so visitors can import it into their own n8n."""
    project = get_object_or_404(_published(), slug=slug)
    if not project.workflow_json:
        raise Http404("No workflow")
    response = HttpResponse(project.workflow_json, content_type="application/json")
    response["Content-Disposition"] = f'attachment; filename="{project.slug}-workflow.json"'
    return response
