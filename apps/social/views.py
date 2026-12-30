from django.shortcuts import render
from apps.social.models import Publication
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Count, Exists, OuterRef
from apps.social.models import PublicationLike

from django.shortcuts import get_object_or_404, redirect
from django.views.decorators.http import require_POST

from apps.social.models import Publication
from apps.social.services import (
    like_publication as like_publication_service,
    unlike_publication as unlike_publication_service,
)


@login_required
def feed(request):
    publications = (
    Publication.objects
    .order_by("-created_at")
    .select_related("author")
    .prefetch_related("media")
    .annotate(
        likes_count=Count("likes")
    )
    .annotate(
        is_liked=Exists(
            PublicationLike.objects.filter(
                publication=OuterRef("pk"),
                user=request.user,
            )
        )
    )
)
    paginator = Paginator(publications, 20 )   
    requested_page = request.GET.get("page")
    publications = paginator.get_page(requested_page)

    return render(
        request,
        "social/feed.html",
        {"publications": publications},
    )


@login_required
@require_POST
def like_publication(request, publication_id):
    publication = get_object_or_404(Publication, id=publication_id)
    like_publication_service(request.user, publication)
    return redirect("social:feed")


@login_required
@require_POST
def unlike_publication(request, publication_id):
    publication = get_object_or_404(Publication, id=publication_id)
    unlike_publication_service(request.user, publication)
    return redirect("social:feed")