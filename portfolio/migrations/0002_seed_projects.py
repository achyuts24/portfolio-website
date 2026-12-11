"""
Starter content: the five projects the assignment requires.

The text is a starting point. Rewrite it in your own words in the admin
(/admin/portfolio/project/) and add your videos, screenshots and links there.
"""

from django.db import migrations

PROJECTS = [
    {
        "title": "Handyman Service AI Agent (n8n)",
        "slug": "n8n-handyman-agent",
        "category": "automation",
        "order": 1,
        "summary": "An n8n agent workflow that handles customer requests for a handyman business: it understands the job, answers questions and books the work automatically.",
        "technologies": "n8n, AI Agent, LLM, Webhooks, Workflow Automation",
        "problem": "Small service businesses lose customers when nobody is available to answer an inquiry, quote a job or book an appointment.",
        "description": (
            "My mid-term project: an AI agent built in n8n that works as the front desk for a handyman business.\n\n"
            "- Receives a customer request through a trigger node\n"
            "- An AI Agent node works out what the customer needs and answers questions about services\n"
            "- Tools connected to the agent look up and record information\n"
            "- Sends the customer a confirmation\n\n"
            "Edit this description in the admin to match exactly what your workflow does, and upload your demo recording below."
        ),
        "what_i_learned": "How to design an agent workflow visually, connect an LLM to real tools, and test each node of an automation.",
        "live_url_label": "View workflow",
    },
    {
        "title": "AI Job Search Agent (LangChain)",
        "slug": "langchain-job-search-agent",
        "category": "agent",
        "order": 2,
        "summary": "A LangChain agent that searches for jobs matching a candidate's skills and goals, then summarizes the best openings.",
        "technologies": "Python, LangChain, LLM, Tools / Function Calling, Prompt Engineering",
        "problem": "Job hunting means trawling many listings by hand. An agent can search, filter and summarize them for you.",
        "description": (
            "Built in class: a LangChain agent that takes a job seeker's request and uses tools to find matching jobs.\n\n"
            "- Takes a natural-language request (role, location, skills)\n"
            "- The agent decides which tools to call to search for listings\n"
            "- Filters and ranks the results against the candidate's profile\n"
            "- Returns a clear summary with links to apply\n\n"
            "Edit this description in the admin and add your demo recording."
        ),
        "what_i_learned": "How LangChain agents reason about which tool to use, and how prompts and tool descriptions shape the agent's behaviour.",
    },
    {
        "title": "Movie Trailer Website",
        "slug": "movie-trailer",
        "category": "web",
        "order": 3,
        "summary": "A movie trailer project that showcases films and plays their trailers.",
        "technologies": "Python, HTML, CSS, JavaScript",
        "description": (
            "A website that displays a collection of movies and plays each one's trailer when selected.\n\n"
            "Edit this description in the admin, upload a screen recording of it in action, "
            "and add the live link if it is hosted online."
        ),
    },
    {
        "title": "Handwritten Digit Classifier (Machine Learning)",
        "slug": "handwritten-digit-classifier",
        "category": "ml",
        "order": 4,
        "summary": "A machine-learning classification model trained to recognize handwritten digits 0–9, evaluated with a confusion matrix.",
        "technologies": "Python, scikit-learn, NumPy, Matplotlib, Jupyter",
        "problem": "Teach a computer to read handwritten numbers, and measure exactly where it gets confused.",
        "description": (
            "A classification model trained on images of handwritten digits (0–9).\n\n"
            "- Loaded and explored the digit image dataset\n"
            "- Split the data into training and test sets\n"
            "- Trained a classification model and measured its accuracy on unseen digits\n"
            "- Plotted a confusion matrix showing which digits the model mixes up, revealing where it needs more training\n\n"
            "Upload your confusion matrix as an image below, and add your accuracy score here."
        ),
        "what_i_learned": "The full ML workflow (prepare data, train, evaluate), and how a confusion matrix shows more than a single accuracy number.",
    },
    {
        "title": "Pickleball Project",
        "slug": "pickleball",
        "category": "web",
        "order": 5,
        "summary": "My pickleball project. Follow the link to try it live.",
        "technologies": "Python, Django, HTML, CSS",
        "description": "Describe your pickleball project here in the admin and paste its live link in the 'Live URL' field.",
        "live_url_label": "Open the pickleball project",
    },
]


def seed(apps, schema_editor):
    Project = apps.get_model("portfolio", "Project")
    SiteProfile = apps.get_model("portfolio", "SiteProfile")
    SiteProfile.objects.get_or_create(pk=1)
    for data in PROJECTS:
        Project.objects.get_or_create(slug=data["slug"], defaults=data)


def unseed(apps, schema_editor):
    Project = apps.get_model("portfolio", "Project")
    Project.objects.filter(slug__in=[p["slug"] for p in PROJECTS]).delete()


class Migration(migrations.Migration):
    dependencies = [("portfolio", "0001_initial")]
    operations = [migrations.RunPython(seed, unseed)]
