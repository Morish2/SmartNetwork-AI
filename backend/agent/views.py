# backend/agent/views.py
from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from .analyzer import analyze
from .llm import explain


@login_required
def analyze_config(request):
    context = {"config": "", "problems": None, "explanation": None}
    if request.method == "POST":
        config = request.POST.get("config", "").strip()
        context["config"] = config
        if config:
            problems = analyze(config)
            context["problems"] = problems
            context["explanation"] = explain(config, problems)
    return render(request, "agent/analyze.html", context)