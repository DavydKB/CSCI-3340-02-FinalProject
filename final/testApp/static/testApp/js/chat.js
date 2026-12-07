let messagesContainer;
let messagesUrl;
let chatForm;
let conversationId = null;

function displayMessages(messages) {
    const wasNearBottom =
        messagesContainer.scrollHeight -
        messagesContainer.scrollTop -
        messagesContainer.clientHeight < 100;

    messagesContainer.replaceChildren();

    if (messages.length === 0) {
        const emptyMessage = document.createElement("p");
        emptyMessage.textContent = "No messages yet.";
        messagesContainer.appendChild(emptyMessage);
        return;
    }

    messages.forEach(function(message) {
        const row = document.createElement("div");
        row.className = "message-row " +
            (message.is_sender ? "sent" : "received");

        const profilePicture = document.createElement("img");
        if (message.profile_picture) {
            profilePicture.src = message.profile_picture;
            profilePicture.alt = "Profile Picture";
            profilePicture.className = "chat-profile-picture";
        } else {
            const profileIcon = document.createElement("i");
            profileIcon.className = "fa-solid fa-circle-user fa-2x chat-profile-icon";
            row.appendChild(profileIcon);
        }
        if (message.profile_picture) {
            row.appendChild(profilePicture);
        }

        const bubble = document.createElement("div");
        bubble.className = "message-bubble";

        const sender = document.createElement("strong");
        sender.textContent = message.sender;

        bubble.appendChild(sender);

        if (message.body) {
            const body = document.createElement("p");
            body.className = "mb-1";
            body.textContent = message.body;
            bubble.appendChild(body);
        }

        if (message.file_url) {
            const link = document.createElement("a");
            link.href = message.file_url;
            link.target = "_blank";
            link.rel = "noopener noreferrer";

            const filename = decodeURIComponent(
                message.file_url.split("/").pop()
            );

            const extension = filename.split(".").pop().toLowerCase();
            const imageExtensions = ["jpg", "jpeg", "png", "gif", "webp"];

            if (imageExtensions.includes(extension)) {
                const image = document.createElement("img");
                image.src = message.file_url;
                image.alt = "Image attachment";
                image.className = "chat-image";
                link.appendChild(image);
            } else {
                link.textContent = filename;
            }

            bubble.appendChild(link);
        }

        const date = document.createElement("small");
        date.className = "text-muted";
        date.textContent = message.date_sent;

        bubble.appendChild(date);
        row.appendChild(bubble);
        messagesContainer.appendChild(row);
    });

    if (wasNearBottom) {
        messagesContainer.scrollTop = messagesContainer.scrollHeight;
    }
}

async function refreshMessages() {
    if (!messagesContainer || !messagesUrl) {
    return;
    }

    try {
        const response = await fetch(messagesUrl);

        if (!response.ok) {
            return;
        }

        const data = await response.json();
        if (data.latest_message) {
            const activeConversation = document.querySelector(
                '[data-conversation-id="' + conversationId + '"]'
            );

            if (activeConversation) {
                const preview = activeConversation.querySelector(".conversation-preview");
                const date = activeConversation.querySelector(".conversation-date");

                if (preview) {
                    preview.textContent = data.latest_message.body;
                }

                if (date) {
                    date.textContent = data.latest_message.date_sent;
                }
            }
        }
        
        displayMessages(data.messages);
    } catch (error) {
        console.error("Unable to refresh messages:", error);
    }
}

function initializeChatPanel() {
    messagesContainer = document.getElementById("messages");
    chatForm = document.getElementById("chat-form");

    if (!messagesContainer) {
        messagesUrl = null;
        return;
    }

    messagesUrl = messagesContainer.dataset.url;
    conversationId = messagesContainer.dataset.url.match(/messages\/(\d+)\/updates\//)[1];
    messagesContainer.scrollTop = messagesContainer.scrollHeight;

    chatForm.addEventListener("submit", async function(event) {
        event.preventDefault();

        const formData = new FormData(chatForm);
        const submitButton = chatForm.querySelector('button[type="submit"]');

        submitButton.disabled = true;

        try {
            const response = await fetch(chatForm.action || window.location.href, {
                method: "POST",
                body: formData,
                headers: {
                    "X-Requested-With": "XMLHttpRequest"
                }
            });

            if (!response.ok) {
                throw new Error("Message could not be sent.");
            }

            chatForm.reset();
            await refreshMessages();
            messagesContainer.scrollTop = messagesContainer.scrollHeight;

        } catch (error) {
            console.error(error);
            alert("Unable to send message. Please try again.");
        } finally {
            submitButton.disabled = false;
        }
    });
}

function initializeNewChat() {
    const newChatButton = document.getElementById("new-chat-button");
    const newChatForm = document.getElementById("new-chat-form");

    if (!newChatButton || !newChatForm) {
        return;
    }

    newChatButton.addEventListener("click", function() {
        newChatForm.hidden = !newChatForm.hidden;

        if (!newChatForm.hidden) {
            newChatForm.querySelector('input[name="username"]').focus();
        }
    });

    newChatForm.addEventListener("submit", async function(event) {
        event.preventDefault();

        const formData = new FormData(newChatForm);
        const errorElement = document.getElementById("new-chat-error");

        errorElement.textContent = "";

        try {
            const response = await fetch(newChatForm.dataset.url, {
                method: "POST",
                body: formData,
                headers: {
                    "X-Requested-With": "XMLHttpRequest"
                }
            });

            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.error);
            }

            const conversationResponse = await fetch(data.url);

            if (!conversationResponse.ok) {
                throw new Error("Unable to open conversation.");
            }

            const html = await conversationResponse.text();
            const documentPage = new DOMParser().parseFromString(html, "text/html");

            const newListPanel = documentPage.querySelector(".chat-list-panel");
            const newWindowPanel = documentPage.querySelector(".chat-window-panel");

            document.querySelector(".chat-list-panel").innerHTML = newListPanel.innerHTML;
            document.querySelector(".chat-window-panel").innerHTML = newWindowPanel.innerHTML;

            window.history.pushState({}, "", data.url);

            initializeChatPanel();
            initializeNewChat();

        } catch (error) {
            errorElement.textContent = error.message;
        }
    });
}

initializeChatPanel();
initializeNewChat();

setInterval(refreshMessages, 3000);