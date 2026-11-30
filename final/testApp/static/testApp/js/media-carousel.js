document.querySelectorAll(".post-media-container").forEach(function(container) {
    const media = Array.from(container.children).filter(function(element) {
        return element.matches("img, video");
    });
    
    if (media.length === 0) {
        return;
    }

    const viewport = document.createElement("div");
    viewport.className = "carousel-viewport";

    const track = document.createElement("div");
    track.className = "carousel-track";

    const controls = document.createElement("div");
    controls.className = "carousel-dots";

    let currentIndex = 0;
    let previous;
    let next;

    media.forEach(function(element, index) {
        const slide = document.createElement("div");
        slide.className = "carousel-slide";

        slide.appendChild(element);
        track.appendChild(slide);

        const dot = document.createElement("button");
        dot.type = "button";
        dot.className = "carousel-dot";
        dot.setAttribute("aria-label", "Go to slide " + (index + 1));

        dot.addEventListener("click", function(event) {
            event.stopPropagation();
            showSlide(index);
        });

        controls.appendChild(dot);
    });

    function showSlide(index) {
        currentIndex = Math.max(0, Math.min(index, media.length - 1));
        track.style.transform = "translateX(-" + currentIndex * 100 + "%)";

        controls.querySelectorAll(".carousel-dot").forEach(function(dot, dotIndex) {
            dot.classList.toggle("active", dotIndex === currentIndex);
        });

        if (previous && next) {
            previous.style.display = currentIndex === 0 ? "none" : "block";
            next.style.display = currentIndex === media.length - 1 ? "none" : "block";
        }
    }

    viewport.appendChild(track);
    container.replaceChildren(viewport);

    if (media.length > 1) {
        previous = document.createElement("button");
        previous.type = "button";
        previous.className = "carousel-control carousel-previous";
        previous.innerHTML = "&#10094;";
        previous.setAttribute("aria-label", "Previous image");

        next = document.createElement("button");
        next.type = "button";
        next.className = "carousel-control carousel-next";
        next.innerHTML = "&#10095;";
        next.setAttribute("aria-label", "Next image");

        previous.addEventListener("click", function(event) {
            event.stopPropagation();
            showSlide(currentIndex - 1);
        });

        next.addEventListener("click", function(event) {
            event.stopPropagation();
            showSlide(currentIndex + 1);
        });

        container.appendChild(previous);
        container.appendChild(next);
        container.appendChild(controls);
    }

    showSlide(0);
});