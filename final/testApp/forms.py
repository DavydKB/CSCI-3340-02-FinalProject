from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth import get_user_model
from django.contrib.auth import authenticate
from .models import Club, Event, Post, Comment
from pathlib import Path
from PIL import Image, UnidentifiedImageError

def validate_media_file(upload, allow_images=True, allow_videos=True):
    extension = Path(upload.name).suffix.lower()

    image_extensions = {".jpg", ".jpeg", ".png", ".gif", ".webp"}
    video_signatures = {
        ".mp4": b"ftyp",
        ".m4v": b"ftyp",
        ".mov": b"ftyp",
        ".webm": b"\x1a\x45\xdf\xa3"
    }

    if allow_images and extension in image_extensions:
        try:
            upload.seek(0)
            image = Image.open(upload)
            image.verify()
            upload.seek(0)
            return "image"
        except (UnidentifiedImageError, OSError, ValueError):
            upload.seek(0)
            raise forms.ValidationError("The uploaded image is not a valid image file.")

    if allow_videos and extension in video_signatures:
        upload.seek(0)
        header = upload.read(16)
        upload.seek(0)

        signature = video_signatures[extension]

        if extension == ".webm" and header.startswith(signature):
            return "video"

        if extension != ".webm" and header[4:8] == signature:
            return "video"

        raise forms.ValidationError("The uploaded video is not a valid supported video file.")

    raise forms.ValidationError(
        "Unsupported file type. Use JPG, PNG, GIF, WebP, MP4, WebM, or MOV files."
    )

User = get_user_model()

class CustomLoginForm(AuthenticationForm):
    username = forms.CharField(
        label = "Username or Email",
        widget = forms.TextInput(attrs={
            "placeholder": "Username or Email",
            "class": "form-control"
        }),
        max_length=20,
    )

    def clean(self):
        username_or_email = self.cleaned_data.get("username")
        password = self.cleaned_data.get("password")
        if username_or_email and password:
            user = User.objects.filter(
                email__iexact=username_or_email
            ).first()

            if user:
                username_or_email = user.get_username()

            self.user_cache = authenticate(
                self.request,
                username=username_or_email,
                password=password
            )

            if self.user_cache is None:
                raise self.get_invalid_login_error()

            self.confirm_login_allowed(self.user_cache)

        return self.cleaned_data

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["username"].widget.attrs.update({
            "placeholder": "Username or Email",
            "class": "form-control"
        })

        self.fields["password"].widget.attrs.update({
            "placeholder": "Password",
            "class": "form-control"
        })

class CustomRegisterForm(UserCreationForm):
    email = forms.EmailField(required = True)
    username = forms.CharField(
        max_length = 20,
        required = True
    )
    class Meta:
        model = User
        fields = ["username", "email", "password1", "password2"]

    def clean_email(self): #sees if email is already used
        email = self.cleaned_data["email"]

        if User.objects.filter(email__iexact = email).exists():
            raise forms.ValidationError("This email is already registered.")

        return email
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        for field in self.fields.values():
            field.widget.attrs.update({
                "class": "form-control"
            })


class PostForm(forms.ModelForm):
    class Meta:
        model = Post
        fields = ["title", "body"]
        widgets = {
            "title": forms.TextInput(attrs={"maxlength": 50}),
        }


class EventForm(forms.ModelForm):
    start_time = forms.DateTimeField(
        required=True,
        input_formats=["%Y-%m-%dT%H:%M"],
        widget=forms.DateTimeInput(
            attrs={"type": "datetime-local"},
            format="%Y-%m-%dT%H:%M",
        ),
    )

    end_time = forms.DateTimeField(
        required=True,
        input_formats=["%Y-%m-%dT%H:%M"],
        widget=forms.DateTimeInput(
            attrs={"type": "datetime-local"},
            format="%Y-%m-%dT%H:%M",
        ),
    )

    class Meta:
        model = Event
        fields = ["name", "description", "image", "start_time", "end_time"]
        widgets = {
            "name": forms.TextInput(attrs={
                "placeholder": "Event name",
                "maxlength": 50,
            }),
            "description": forms.Textarea(attrs={
                "placeholder": "Add event details…",
                "rows": 4,
            }),
            "image": forms.ClearableFileInput(attrs={
                "accept": "image/*"
            }),
        }

    def clean(self):
        cleaned_data = super().clean()
        start_time = cleaned_data.get("start_time")
        end_time = cleaned_data.get("end_time")

        if start_time and end_time and end_time <= start_time:
            self.add_error("end_time", "The end time must be after the start time.")

        return cleaned_data


class ClubForm(forms.ModelForm):
    class Meta:
        model = Club
        fields = ["name", "description", "image"]
        widgets = {
            "name": forms.TextInput(attrs={
                "placeholder": "Club name",
                "maxlength": 50,
            }),
            "description": forms.Textarea(attrs={
                "placeholder": "What does this club do?",
                "rows": 4,
            }),
            "image": forms.ClearableFileInput(attrs={
                "accept": "image/*"
            }),
        }
        
class CommentForm(forms.ModelForm):
    body = forms.CharField(
        max_length=250,
        widget=forms.Textarea(attrs={"maxlength": 250}),
        error_messages={
            "max_length": "Comments must be 250 characters or fewer."
        }
    )

    class Meta:
        model = Comment
        fields = ["body"]
