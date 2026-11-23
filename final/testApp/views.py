from django.shortcuts import render,redirect
from .models import Post, PostMedia
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required #Need to login to see page.
from .forms import *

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

    return render(request, "testApp/feed.html", {
        "posts": posts,
        "form": form
    })

@login_required
def profile(request):
    return render(request, "testApp/profile.html")

@login_required
def events(request):
    return render(request, "testApp/events.html")

#def club