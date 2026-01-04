function toggleChat() {
    const chat = document.getElementById("chatbot-container");
    chat.style.display = chat.style.display === "flex" ? "none" : "flex";
}

function sendMessage() {
    const input = document.getElementById("chat-input");
    const message = input.value.trim();
    if (!message) return;

    const body = document.getElementById("chatbot-body");
    body.innerHTML += `<div><b>You:</b> ${message}</div>`;
    input.value = "";

    fetch("/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message })
    })
        .then(res => res.json())
        .then(data => {
            body.innerHTML += `<div><b>Bot:</b> ${data.reply}</div>`;
            body.scrollTop = body.scrollHeight;
        });
}

document.querySelectorAll(".rating-stars").forEach(container => {
    const stars = container.querySelectorAll(".star");
    const planType = container.dataset.plan;

    stars.forEach(star => {
        star.addEventListener("mouseover", () => {
            highlight(stars, star.dataset.value);
        });

        star.addEventListener("mouseout", () => {
            clearHover(stars);
        });

        star.addEventListener("click", () => {
            select(stars, star.dataset.value);
            savePlanRating(planType, star.dataset.value);
        });
    });
});

function highlight(stars, value) {
    stars.forEach(s =>
        s.classList.toggle("hovered", s.dataset.value <= value)
    );
}

function clearHover(stars) {
    stars.forEach(s => s.classList.remove("hovered"));
}

function select(stars, value) {
    stars.forEach(s =>
        s.classList.toggle("selected", s.dataset.value <= value)
    );
}

function savePlanRating(planType, rating) {
    fetch("/rate_plan", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
            plan_type: planType,
            rating: rating
        })
    });
}

