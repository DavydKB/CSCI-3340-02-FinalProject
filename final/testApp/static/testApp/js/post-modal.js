const overlay = document.getElementById("post-overlay");
const openButton = document.getElementById("open-post");
const closeButton = document.getElementById("close-post");

if (overlay && openButton && closeButton) {
    const composeUrl = "/compose/post/";

    function openPost() {
        if (window.location.pathname !== composeUrl) {
            history.pushState(
                { postComposer: true },
                "",
                composeUrl
            );
        } else {
            history.replaceState(
                { postComposer: true },
                "",
                composeUrl
            );
        }

        overlay.hidden = false;
    }

    function closePost() {
        if (history.state?.postComposer) {
            history.back();
        } else {
            overlay.hidden = true;
        }
    }

    openButton.addEventListener("click", openPost);
    closeButton.addEventListener("click", closePost);

    window.addEventListener("popstate", function() {
        overlay.hidden = !history.state?.postComposer;
    });

    overlay.hidden = !history.state?.postComposer;
}