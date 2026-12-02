from django.shortcuts import render,redirect,get_object_or_404
from django.utils import timezone
from django.db.models import Q
from .models import Club, Event, Post, PostMedia, Comment, CommentMedia
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required #Need to login to see page.
from .forms import *
from django.http import JsonResponse

def home(request):
    if request.user.is_authenticated:
        return redirect("feed")
    form = CustomLoginForm()
    return render(request, "testApp/home.html", {"form": form})

def register(request):
    if request.method == 'POST':
        form = CustomRegisterForm(request.POST)

        if form.is_valid():
            user = form.save()
            login(request,user)
            return redirect('feed')
    else:
        form = CustomRegisterForm()
        
    return render(request, "testApp/register.html", {"form": form})

@login_required
def feed(request):
    if request.method == "POST":
        form = PostForm(request.POST)
        if form.is_valid():
            post = form.save(commit=False)
            post.author = request.user
            post.save()

            media_files = request.FILES.getlist("media")

            for media_file in media_files:
                if media_file.content_type.startswith("image/"):
                    media_type = "image"
                else:
                    media_type = "video"

                PostMedia.objects.create(
                    post=post,
                    file=media_file,
                    media_type=media_type
                )

            return redirect("feed")
    else:
        form = PostForm()

    posts = Post.objects.order_by("-date_created")
    upcoming_events = Event.objects.filter(
        start_time__gte=timezone.now()
    ).order_by("start_time")[:5]

    return render(request, "testApp/feed.html", {
        "posts": posts,
        "form": form,
        "upcoming_events": upcoming_events
    })

@login_required
def like_post(request, post_id):
    post = get_object_or_404(Post, id=post_id)

    if request.method == "POST":
        if request.user in post.likes.all():
            post.likes.remove(request.user)
            liked = False
        else:
            post.likes.add(request.user)
            liked = True

        return JsonResponse({
            "liked": liked,
            "like_count": post.likes.count()
        })

@login_required
def add_comment(request, post_id):
    post = get_object_or_404(Post, id=post_id)

    if request.method == "POST":
        form = CommentForm(request.POST)

        if form.is_valid():
            media_file = request.FILES.get("media")
            media_type = None

            if media_file:
                if media_file.content_type.startswith("image/"):
                    media_type = "image"
                elif media_file.content_type.startswith("video/"):
                    media_type = "video"
                else:
                    return redirect("post_detail", post_id=post.id)

            comment = form.save(commit=False)
            comment.post = post
            comment.author = request.user

            parent_id = request.POST.get("parent_id")

            if parent_id:
                parent = get_object_or_404(
                    Comment,
                    id=parent_id,
                    post=post
                )
                comment.parent = parent

            comment.save()

            if media_file:
                CommentMedia.objects.create(
                    comment=comment,
                    file=media_file,
                    media_type=media_type
                )

    return redirect("post_detail", post_id=post.id)

@login_required
def like_comment(request, comment_id):
    comment = get_object_or_404(Comment, id=comment_id)

    if request.method == "POST":
        if request.user in comment.likes.all():
            comment.likes.remove(request.user)
            liked = False
        else:
            comment.likes.add(request.user)
            liked = True

        return JsonResponse({
            "liked": liked,
            "like_count": comment.likes.count()
        })
    
@login_required
def profile(request):
    return render(request, "testApp/profile.html")

@login_required
def events(request):
    if request.method == "POST":
        form = EventForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect("event_page")
    else:
        form = EventForm()

    query = request.GET.get("q", "").strip()
    status = request.GET.get("status", "upcoming")
    events = Event.objects.all()

    if query:
        events = events.filter(
            Q(name__icontains=query) | Q(description__icontains=query)
        )

    now = timezone.now()
    if status == "upcoming":
        events = events.filter(
            Q(start_time__gte=now) | Q(start_time__isnull=True)
        ).order_by("start_time")
    elif status == "past":
        events = events.filter(start_time__lt=now).order_by("-start_time")
    else:
        status = "all"
        events = events.order_by("-start_time")

    return render(request, "testApp/events.html", {
        "events": events,
        "form": form,
        "query": query,
        "status": status,
    })

@login_required
def clubs(request):
    if request.method == "POST":
        form = ClubForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect("club_search")
    else:
        form = ClubForm()

    query = request.GET.get("q", "").strip()
    clubs = Club.objects.all()
    if query:
        clubs = clubs.filter(
            Q(name__icontains=query) | Q(description__icontains=query)
        )
    clubs = clubs.order_by("name")

    return render(request, "testApp/clubs.html", {
        "clubs": clubs,
        "form": form,
        "query": query,
    })

@login_required
def post_detail(request, post_id):
    post = get_object_or_404(Post, id=post_id)

    return render(request, "testApp/post.html", {
        "post": post
    })