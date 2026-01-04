document.addEventListener("DOMContentLoaded", function () {
    const buttons = document.querySelectorAll("button");

    buttons.forEach(btn => {
        btn.addEventListener("click", () => {
            btn.classList.add("disabled");
            setTimeout(() => btn.classList.remove("disabled"), 1000);
        });
    });
});
