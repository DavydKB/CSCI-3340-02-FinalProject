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
                const sender = data.latest_message.is_sender
                    ? "You"
                    : data.latest_message.sender;

                preview.textContent = sender + ": " + (data.latest_message.body || "Attachment");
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
    const newChatForm = document.getElementById("new-chat-form");
    const searchInput = document.getElementById("user-search");
    const resultsContainer = document.getElementById("user-search-results");
    const createButton = document.getElementById("create-chat-button");
    const modal = document.getElementById("new-chat-modal");

    if (!newChatForm || !searchInput || !resultsContainer) {
        return;
    }

    const selectedUsers = new Set();

    async function loadUsers(query = "") {
        resultsContainer.replaceChildren();

        try {
            const response = await fetch(
                newChatForm.dataset.url + "?search_users=1&q=" + encodeURIComponent(query)
            );

            if (!response.ok) {
                throw new Error("Unable to load accounts.");
            }

            const data = await response.json();

            if (data.users.length === 0) {
                const emptyMessage = document.createElement("p");
                emptyMessage.className = "text-muted text-center p-3";
                emptyMessage.textContent = "No accounts found.";
                resultsContainer.appendChild(emptyMessage);
                return;
            }

            data.users.forEach(function(user) {
                const label = document.createElement("label");
                label.className = "new-chat-user";

                if (selectedUsers.has(user.username)) {
                    label.classList.add("selected");
                }

                if (user.profile_picture) {
                    const image = document.createElement("img");
                    image.src = user.profile_picture;
                    image.alt = "";
                    image.className = "chat-profile-picture";
                    label.appendChild(image);
                } else {
                    const icon = document.createElement("i");
                    icon.className = "fa-solid fa-circle-user fa-2x chat-profile-icon";
                    label.appendChild(icon);
                }

                const details = document.createElement("div");
                details.className = "new-chat-user-details";

                const name = document.createElement("strong");
                name.textContent = user.name;

                const username = document.createElement("small");
                username.textContent = "@" + user.username;

                details.appendChild(name);
                details.appendChild(username);

                const checkbox = document.createElement("input");
                checkbox.type = "checkbox";
                checkbox.value = user.username;
                checkbox.checked = selectedUsers.has(user.username);

                checkbox.addEventListener("change", function() {
                    if (checkbox.checked) {
                        selectedUsers.add(user.username);
                        label.classList.add("selected");
                    } else {
                        selectedUsers.delete(user.username);
                        label.classList.remove("selected");
                    }

                    createButton.disabled = selectedUsers.size === 0;
                });

                label.appendChild(details);
                label.appendChild(checkbox);
                resultsContainer.appendChild(label);
            });

        } catch (error) {
            console.error(error);
        }
    }

    searchInput.addEventListener("input", function() {
        loadUsers(searchInput.value.trim());
    });

    modal.addEventListener("shown.bs.modal", function() {
        searchInput.focus();
        loadUsers(searchInput.value.trim());
    });

    modal.addEventListener("hidden.bs.modal", function() {
        selectedUsers.clear();
        searchInput.value = "";
        resultsContainer.replaceChildren();
        createButton.disabled = true;
        document.getElementById("new-chat-error").textContent = "";
    });

    newChatForm.addEventListener("submit", async function(event) {
        event.preventDefault();

        const errorElement = document.getElementById("new-chat-error");
        const formData = new FormData(newChatForm);

        errorElement.textContent = "";

        selectedUsers.forEach(function(username) {
            formData.append("usernames", username);
        });

        createButton.disabled = true;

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

            window.location.href = data.url;

        } catch (error) {
            errorElement.textContent = error.message;
            createButton.disabled = false;
        }
    });
}

initializeChatPanel();
initializeNewChat();

setInterval(refreshMessages, 3000);