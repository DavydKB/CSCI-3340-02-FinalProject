from django import forms
from django.contrib.auth import logout, update_session_auth_hash, login, get_user_model
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth.decorators import login_required #Need to login to see page.
from django.core.validators import validate_email
from django.core.exceptions import ValidationError
from django.shortcuts import render,redirect,get_object_or_404
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.db.models import Q, Count, Max, F
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.contrib import messages
from .models import Club, Event, Post, PostMedia, Comment, CommentMedia, Conversation, Message, Profile
from .forms import *
def home(request):
    if request.user.is_authenticated:
        return redirect("feed")
    form = CustomLoginForm()
    return render(request, "testApp/login/home.html", {"form": form})

def register(request):
    if request.method == 'POST':
        form = CustomRegisterForm(request.POST)

        if form.is_valid():
            user = form.save()
            login(request,user)
            return redirect('feed')
    else:
        form = CustomRegisterForm()
        
    return render(request, "testApp/login/register.html", {"form": form})

def _delete_expired_events():
    Event.objects.filter(end_time__lte=timezone.now()).delete()

@login_required
def feed(request):
    _delete_expired_events()

    if request.method == "POST":
        form = PostForm(request.POST)
        if form.is_valid():
            post = form.save(commit=False)
            post.author = request.user
            post.save()

            media_files = request.FILES.getlist("media")
            validated_media = []

            try:
                for media_file in media_files:
                    media_type = validate_media_file(media_file)
                    validated_media.append((media_file, media_type))
            except ValidationError as error:
                messages.error(request, error.message)
                next_url = request.POST.get("next")

                if next_url and url_has_allowed_host_and_scheme(
                    next_url,
                    allowed_hosts={request.get_host()}
                ):
                    return redirect(next_url)

                return redirect("feed")

            post = form.save(commit=False)
            post.author = request.user
            post.save()

            for media_file, media_type in validated_media:
                PostMedia.objects.create(
                    post=post,
                    file=media_file,
                    media_type=media_type
                )
    else:
        form = PostForm()

    posts = Post.objects.order_by("-date_created")
    upcoming_events = Event.objects.filter(
        end_time__gt=timezone.now()
    ).order_by(
        F("start_time").asc(nulls_last=True),
        "end_time"
    )[:5]

    my_clubs = request.user.clubs.all().order_by("name")[:5]

    return render(request, "testApp/feed.html", {
        "posts": posts,
        "form": form,
        "upcoming_events": upcoming_events,
        "my_clubs": my_clubs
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
                try:
                    media_type = validate_media_file(media_file)
                except ValidationError as error:
                    messages.error(request, error.message)
                    return redirect("post_detail", post_id=post.id)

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
        else:
            messages.error(
                request,
                form.errors.get("body", ["Please enter a valid comment."])[0]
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
def inbox(request):
    User = get_user_model()

    if request.method == "GET" and request.GET.get("search_users") == "1":
        query = request.GET.get("q", "").strip()

        users = User.objects.exclude(id=request.user.id)

        if query:
            users = users.filter(
                Q(username__icontains=query) |
                Q(profile__name__icontains=query)
            )

        results = []

        for user in users.order_by("username")[:20]:
            profile = getattr(user, "profile", None)

            results.append({
                "username": user.username,
                "name": profile.name if profile and profile.name else user.username,
                "profile_picture": profile.profile_picture.url if profile and profile.profile_picture else None
            })

        return JsonResponse({"users": results})

    if request.method == "POST":
        usernames = list(dict.fromkeys(
            username.strip()
            for username in request.POST.getlist("usernames")
            if username.strip()
        ))

        group_name = request.POST.get("group_name", "").strip()

        if not usernames:
            return JsonResponse({"error": "Select at least one person."}, status=400)

        if len(group_name) > 100:
            return JsonResponse({"error": "Group name cannot exceed 100 characters."}, status=400)

        recipients = list(User.objects.filter(username__in=usernames))

        if len(recipients) != len(usernames):
            return JsonResponse({"error": "One or more users could not be found."}, status=400)

        if len(recipients) == 1:
            recipient = recipients[0]

            conversation = Conversation.objects.annotate(
                participant_count=Count("participants")
            ).filter(
                participants=request.user
            ).filter(
                participants=recipient
            ).filter(
                participant_count=2
            ).first()

            if not conversation:
                conversation = Conversation.objects.create()
                conversation.participants.add(request.user, recipient)

        else:
            conversation = Conversation.objects.create(
                name=group_name,
                group_chat=True,
                created_by=request.user
            )
            conversation.participants.add(request.user, *recipients)

        return JsonResponse({
            "success": True,
            "url": f"/messages/{conversation.id}/"
        })

    conversations = request.user.conversations.annotate(
        latest_message_time=Max("messages__date_sent")
    ).prefetch_related(
        "participants"
    ).order_by(
        F("latest_message_time").desc(nulls_last=True),
        "-date_created"
    )

    return render(request, "testApp/chat/inbox.html", {
        "conversations": conversations
    })


@login_required
def chat_detail(request, conversation_id):
    conversation = get_object_or_404(
        Conversation,
        id=conversation_id,
        participants=request.user
    )

    if request.method == "POST":
        body = request.POST.get("body", "").strip()
        uploaded_file = request.FILES.get("file")

        if body or uploaded_file:
            Message.objects.create(
                conversation=conversation,
                sender=request.user,
                body=body,
                file=uploaded_file
            )

        if request.headers.get("x-requested-with") == "XMLHttpRequest":
            return JsonResponse({"success": True})

        return redirect("chat_detail", conversation_id=conversation.id)

    messages = conversation.messages.select_related("sender").all()

    conversations = request.user.conversations.annotate(
        latest_message_time=Max("messages__date_sent")
    ).prefetch_related(
        "participants"
    ).order_by(
        F("latest_message_time").desc(nulls_last=True),
        "-date_created"
    )

    return render(request, "testApp/chat/chat_detail.html", {
        "conversation": conversation,
        "messages": messages,
        "conversations": conversations
    })

@login_required
def get_messages(request, conversation_id):
    conversation = get_object_or_404(
        Conversation,
        id=conversation_id,
        participants=request.user
    )

    messages = conversation.messages.select_related("sender").all()

    data = []

    for message in messages:
        data.append({
            "sender": message.sender.username,
            "body": message.body,
            "date_sent": message.date_sent.strftime("%b %d, %Y - %I:%M %p").replace(" - 0", " - "),
            "file_url": message.file.url if message.file else None,
            "is_sender": message.sender == request.user,
            "id": message.id,
            "profile_picture": message.sender.profile.profile_picture.url if hasattr(message.sender, "profile") and message.sender.profile.profile_picture else None,
        })

    return JsonResponse({
        "messages": data,
        "latest_message": {
            "body": messages.last().body or "Attachment",
            "sender": messages.last().sender.username,
            "is_sender": messages.last().sender == request.user,
            "date_sent": messages.last().date_sent.strftime("%b %d, %Y - %I:%M %p").replace(" - 0", " - ")
        } if messages.exists() else None
    })

@login_required
def manage_group(request, conversation_id):
    if request.method != "POST":
        return redirect("chat_detail", conversation_id=conversation_id)

    conversation = get_object_or_404(
        Conversation,
        id=conversation_id,
        participants=request.user
    )

    if not conversation.is_group:
        return redirect("chat_detail", conversation_id=conversation.id)

    action = request.POST.get("action")

    if action == "leave":
        conversation.participants.remove(request.user)

        remaining = conversation.participants.order_by("id")

        if not remaining.exists():
            conversation.delete()
        elif conversation.created_by_id == request.user.id or not conversation.created_by_id:
            conversation.created_by = remaining.first()
            conversation.save(update_fields=["created_by"])

        return redirect("inbox")

    if not conversation.created_by_id:
        conversation.created_by = request.user
        conversation.group_chat = True
        conversation.save(update_fields=["created_by", "group_chat"])

    if conversation.created_by_id != request.user.id:
        return redirect("chat_detail", conversation_id=conversation.id)

    if action == "rename":
        name = request.POST.get("group_name", "").strip()

        if name and len(name) <= 100:
            conversation.name = name
            conversation.save(update_fields=["name"])

    elif action == "add":
        User = get_user_model()

        usernames = list(dict.fromkeys(
            username.strip()
            for username in request.POST.get("usernames", "").split(",")
            if username.strip()
        ))

        users = list(User.objects.filter(username__in=usernames))

        if usernames and len(users) == len(usernames):
            conversation.participants.add(*users)

    elif action == "remove":
        user_id = request.POST.get("user_id")

        if user_id and str(request.user.id) != user_id:
            conversation.participants.remove(user_id)

    return redirect("chat_detail", conversation_id=conversation.id)

@login_required
def search(request):
    _delete_expired_events()

    query = request.GET.get("q", "").strip()
    active_type = request.GET.get("type", "all")
    search_types = {
        "all": "All",
        "posts": "Posts",
        "users": "Users",
        "clubs": "Clubs",
        "events": "Events",
    }
    if active_type not in search_types:
        active_type = "all"

    posts = Post.objects.none()
    users = get_user_model().objects.none()
    clubs = Club.objects.none()
    events = Event.objects.none()

    if query:
        posts = Post.objects.filter(
            Q(title__icontains=query)
            | Q(body__icontains=query)
            | Q(author__username__icontains=query)
            | Q(author__profile__name__icontains=query)
        ).select_related("author").order_by("-date_created")
        users = get_user_model().objects.filter(
            Q(username__icontains=query)
            | Q(profile__name__icontains=query)
            | Q(profile__bio__icontains=query)
        ).select_related("profile").order_by("username")
        clubs = Club.objects.filter(
            Q(name__icontains=query) | Q(description__icontains=query)
        ).order_by("name")
        events = Event.objects.filter(
            Q(name__icontains=query) | Q(description__icontains=query),
            end_time__gt=timezone.now(),
        ).order_by("start_time")

    counts = {
        "posts": posts.count(),
        "users": users.count(),
        "clubs": clubs.count(),
        "events": events.count(),
    }
    counts["all"] = sum(counts.values())

    return render(request, "testApp/search.html", {
        "query": query,
        "active_type": active_type,
        "search_types": search_types,
        "counts": counts,
        "posts": posts,
        "users": users,
        "clubs": clubs,
        "events": events,
    })

@login_required
def user_detail(request, username):
    profile_user = get_object_or_404(
        get_user_model().objects.select_related("profile"),
        username=username
    )

    profile, created = Profile.objects.get_or_create(
        user=profile_user,
        defaults={"name": profile_user.username}
    )

    if request.method == "POST" and request.user == profile_user:

        if "change_picture" in request.POST:
            picture = request.FILES.get("profile_picture")

            if picture:
                try:
                    picture = forms.ImageField().clean(picture)
                    profile.profile_picture = picture
                    profile.save()
                    messages.success(request, "Profile picture updated!")
                except ValidationError:
                    messages.error(request, "Please upload a valid image.")

            return redirect("user_detail", username=username)

        elif "edit_profile" in request.POST:
            name = request.POST.get("name", "").strip()
            bio = request.POST.get("bio", "").strip()

            if not name or len(name) > 50:
                messages.error(request, "Please enter a valid name.")
                return redirect("user_detail", username=username)

            profile.name = name
            profile.bio = bio
            profile.save()

            messages.success(request, "Profile updated successfully!")
            return redirect("user_detail", username=username)

    is_own_profile = request.user == profile_user
    tab = request.GET.get("tab", "posts")

    if tab not in ["posts", "replies", "likes"]:
        tab = "posts"

    if tab == "likes" and not is_own_profile:
        tab = "posts"

    posts = Post.objects.none()
    replies = Comment.objects.none()

    if tab == "posts":
        posts = profile_user.posts.order_by("-date_created")

    elif tab == "replies":
        replies = Comment.objects.filter(
            author=profile_user
        ).select_related(
            "post",
            "post__author",
            "parent",
            "parent__author"
        ).prefetch_related(
            "media",
            "likes"
        ).order_by("-date_created")

    elif tab == "likes" and is_own_profile:
        posts = profile_user.liked_posts.order_by("-date_created")

    return render(request, "testApp/user_detail.html", {
        "profile_user": profile_user,
        "posts": posts,
        "replies": replies,
        "active_tab": tab,
        "is_own_profile": is_own_profile
    })

@login_required
def events(request):
    _delete_expired_events()

    if request.method == "POST":
        form = EventForm(request.POST, request.FILES)
        if form.is_valid():
            event = form.save(commit=False)
            event.created_by = request.user
            event.save()
            event.participants.add(request.user)
            return redirect("event_page")
    else:
        form = EventForm()

    query = request.GET.get("q", "").strip()
    status = request.GET.get("status", "upcoming")
    events = Event.objects.filter(end_time__gt=timezone.now())

    if query:
        events = events.filter(
            Q(name__icontains=query) | Q(description__icontains=query)
        )

    if status != "upcoming":
        status = "all"

    events = events.order_by(
        F("start_time").asc(nulls_last=True),
        "end_time"
    )

    return render(request, "testApp/events.html", {
        "events": events,
        "form": form,
        "query": query,
        "status": status,
    })

@login_required
def event_detail(request, event_id):
    _delete_expired_events()
    event = get_object_or_404(Event, id=event_id, end_time__gt=timezone.now())
    form = EventForm(instance=event)

    return render(request, "testApp/event_detail.html", {
        "event": event,
        "form": form,
        "is_participant": event.participants.filter(id=request.user.id).exists(),
        "participant_count": event.participants.count(),
        "is_creator": event.created_by_id == request.user.id,
    })

@login_required
@require_POST
def edit_event(request, event_id):
    event = get_object_or_404(Event, id=event_id, created_by=request.user)
    form = EventForm(request.POST, request.FILES, instance=event)

    if form.is_valid():
        form.save()
        return redirect("event_detail", event_id=event.id)

    return render(request, "testApp/event_detail.html", {
        "event": event,
        "form": form,
        "is_participant": event.participants.filter(id=request.user.id).exists(),
        "participant_count": event.participants.count(),
        "is_creator": True,
    })

@login_required
@require_POST
def join_event(request, event_id):
    _delete_expired_events()
    event = get_object_or_404(
        Event,
        id=event_id,
        end_time__gt=timezone.now(),
    )
    event.participants.add(request.user)
    return redirect("event_detail", event_id=event.id)

@login_required
@require_POST
def leave_event(request, event_id):
    _delete_expired_events()
    event = get_object_or_404(
        Event,
        id=event_id,
        end_time__gt=timezone.now(),
    )
    event.participants.remove(request.user)
    return redirect("event_detail", event_id=event.id)

@login_required
@require_POST
def delete_event(request, event_id):
    _delete_expired_events()
    event = get_object_or_404(Event, id=event_id, created_by=request.user)
    event.delete()
    return redirect("event_page")

@login_required
def clubs(request):
    if request.method == "POST":
        form = ClubForm(request.POST, request.FILES)
        if form.is_valid():
            club = form.save(commit=False)
            club.created_by = request.user
            club.save()
            club.members.add(request.user)
            return redirect("club_search")
    else:
        form = ClubForm()

    query = request.GET.get("q", "").strip()
    my_clubs = request.user.clubs.all().order_by("name")

    clubs = Club.objects.exclude(members=request.user)

    if query:
        clubs = clubs.filter(
            Q(name__icontains=query) | Q(description__icontains=query)
        )

    clubs = clubs.order_by("name")

    return render(request, "testApp/clubs.html", {
        "clubs": clubs,
        "my_clubs": my_clubs,
        "form": form,
        "query": query,
    })

@login_required
def club_detail(request, club_id):
    club = get_object_or_404(Club, id=club_id)
    form = ClubForm(instance=club)

    return render(request, "testApp/club_detail.html", {
        "club": club,
        "form": form,
        "is_member": club.members.filter(id=request.user.id).exists(),
        "member_count": club.members.count(),
        "members": club.members.all(),
        "is_owner": club.created_by_id == request.user.id,
    })

@login_required
@require_POST
def edit_club(request, club_id):
    club = get_object_or_404(Club, id=club_id, created_by=request.user)
    form = ClubForm(request.POST, request.FILES, instance=club)

    if form.is_valid():
        form.save()
        return redirect("club_detail", club_id=club.id)

    return render(request, "testApp/club_detail.html", {
        "club": club,
        "form": form,
        "is_member": club.members.filter(id=request.user.id).exists(),
        "member_count": club.members.count(),
        "members": club.members.all(),
        "is_owner": True,
    })

@login_required
@require_POST
def join_club(request, club_id):
    club = get_object_or_404(Club, id=club_id)
    club.members.add(request.user)
    return redirect("club_detail", club_id=club.id)

@login_required
@require_POST
def leave_club(request, club_id):
    club = get_object_or_404(Club, id=club_id)
    club.members.remove(request.user)
    return redirect("club_detail", club_id=club.id)

@login_required
@require_POST
def remove_club_member(request, club_id, user_id):
    club = get_object_or_404(Club, id=club_id, created_by=request.user)
    member = get_object_or_404(club.members, id=user_id)
    club.members.remove(member)
    return redirect("club_detail", club_id=club.id)

@login_required
def post_detail(request, post_id):
    post = get_object_or_404(Post, id=post_id)

    return render(request, "testApp/post.html", {
        "post": post
    })

@login_required
def settings(request):
    profile, created = Profile.objects.get_or_create(
        user=request.user,
        defaults={"name": request.user.username}
    )

    if request.method == "POST":

        if "change_name" in request.POST:
            name = request.POST.get("name", "").strip()

            if name and len(name) <= 50:
                profile.name = name
                profile.save()
                messages.success(request, "Name updated successfully!")

            return redirect("settings")

        elif "change_email" in request.POST:
            email = request.POST.get("email", "").strip()

            try:
                validate_email(email)
            except ValidationError:
                messages.error(request, "Invalid email address.")
                return redirect("settings")

            if len(email) > 254:
                messages.error(request, "Email is too long.")

            elif get_user_model().objects.filter(
                email__iexact=email
            ).exclude(id=request.user.id).exists():
                messages.error(request, "Email is already in use.")

            else:
                request.user.email = email
                request.user.save(update_fields=["email"])
                messages.success(request, "Email updated successfully!")

            return redirect("settings")
        
        elif "change_password" in request.POST:
            form = PasswordChangeForm(request.user, request.POST)

            if form.is_valid():
                user = form.save()
                update_session_auth_hash(request, user)
                messages.success(request, "Password updated successfully!")
            else:
                for errors in form.errors.values():
                    for error in errors:
                        messages.error(request, error)

            return redirect("settings")
        
        elif "delete_account" in request.POST:
            password = request.POST.get("password")

            if request.user.check_password(password):
                user = request.user
                logout(request)
                user.delete()
                return redirect("home")

            else:
                messages.error(request, "Incorrect password.")

            return redirect("settings")
        
    return render(request, "testApp/settings.html", {
        "profile": profile
    })