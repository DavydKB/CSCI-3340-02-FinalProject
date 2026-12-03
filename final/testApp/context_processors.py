from .forms import PostForm

def post_form(request):
    return {
        "post_form": PostForm()
    }