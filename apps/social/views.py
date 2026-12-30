from django.shortcuts import render
from apps.social.models import Publication
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator

@login_required
def feed(request):
    publications = Publication.objects.order_by("-created_at").select_related("author").prefetch_related("media") 
    paginator = Paginator(publications, 20 )   
    requested_page = request.GET.get("page")
    publications = paginator.get_page(requested_page)

    return render(
        request,
        "social/feed.html",
        {"publications": publications},
    )