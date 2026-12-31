"""All web addresses. /api/ belongs to Django, everything else belongs to React."""
from django.http import HttpResponse
from django.shortcuts import render
from django.template import TemplateDoesNotExist
from django.urls import include, path, re_path
from django.views.decorators.cache import never_cache


@never_cache
def react_page(request):
    """Every page gets the same index.html. React Router then shows the right screen."""
    try:
        return render(request, "index.html")
    except TemplateDoesNotExist:
        return HttpResponse(
            "The React pages are not built yet. Run 'npm run build' in the frontend folder, "
            "or open http://localhost:5173 while 'npm run dev' is running.",
            status=503,
        )


urlpatterns = [
    path("api/", include("invoices.api.urls")),
    re_path(r"^(?!api/|static/).*$", react_page),
]
