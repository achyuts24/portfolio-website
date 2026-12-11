from django.contrib import messages
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from .forms import ContactForm
from .models import Project


def _published():
    return Project.objects.filter(is_published=True).prefetch_related("media")


def home(request):
    if request.method == "POST":
        form = ContactForm(request.POST)
        if form.is_valid():
            if not form.is_spam():
                form.save()
            messages.success(request, "Thanks for your message! I'll get back to you soon.")
            return redirect(reverse("portfolio:home") + "#contact")
    else:
        form = ContactForm()

    featured = _published().filter(is_featured=True)
    return render(request, "portfolio/home.html", {
        "projects": featured if featured.exists() else _published(),
        "form": form,
    })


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
