document.querySelectorAll(".like-button, .comment-like-button").forEach(button=>{
    button.addEventListener("click", async()=>{
        const response = await fetch(button.dataset.url,{
            method: "POST",
            headers: {
                "X-CSRFToken": document.querySelector("[name=csrfmiddlewaretoken]").value,
                "X-Requested-With": "XMLHttpRequest"
            }
        });

        if(response.ok){
            const data = await response.json();

            button.dataset.liked = data.liked;
            const icon = button.querySelector(".like-icon");
            icon.classList.toggle("fa-solid", data.liked);
            icon.classList.toggle("fa-regular", !data.liked);
            button.querySelector(".like-count").textContent = data.like_count;
        }
    });
});