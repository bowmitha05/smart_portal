const chatbotToggle = document.getElementById("chatbot-toggle");
const chatbotPopup = document.getElementById("chatbot-popup");
const chatbotClose = document.getElementById("chatbot-close");

if (chatbotToggle) {
    chatbotToggle.addEventListener("click", () => {
        chatbotPopup.classList.toggle("hidden");
    });
}

if (chatbotClose) {
    chatbotClose.addEventListener("click", () => {
        chatbotPopup.classList.add("hidden");
    });
}

async function sendMessage() {
    const input = document.getElementById("user-input");
    const chatBox = document.getElementById("chat-box");
    const message = input.value.trim();

    if (!message) return;

    chatBox.innerHTML += `<div class="msg user">${message}</div>`;
    input.value = "";

    try {
        const response = await fetch("/chatbot", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({ message: message })
        });

        const data = await response.json();
        chatBox.innerHTML += `<div class="msg bot">${data.reply.replace(/\n/g, "<br>")}</div>`;
        chatBox.scrollTop = chatBox.scrollHeight;
    } catch (error) {
        chatBox.innerHTML += `<div class="msg bot">Something went wrong. Please try again.</div>`;
    }
}

document.addEventListener("DOMContentLoaded", () => {
    const input = document.getElementById("user-input");
    if (input) {
        input.addEventListener("keypress", function (e) {
            if (e.key === "Enter") {
                sendMessage();
            }
        });
    }
});
function sendExample(text){
document.querySelector("#message-input").value = text;
sendMessage();
}