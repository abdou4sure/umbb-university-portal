document.addEventListener("DOMContentLoaded", () => {
    const deleteForms = document.querySelectorAll("form[data-confirm-delete]");
    deleteForms.forEach((form) => {
        form.addEventListener("submit", (event) => {
            const title = form.getAttribute("data-confirm-title") || "this announcement";
            const confirmed = window.confirm(
                `Are you sure you want to permanently delete "${title}"? This action cannot be undone.`
            );
            if (!confirmed) {
                event.preventDefault();
            }
        });
    });
});
