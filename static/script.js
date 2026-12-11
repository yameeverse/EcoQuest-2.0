// Mobile navigation menu
const menuToggle = document.getElementById("menuToggle");
const navLinks = document.getElementById("navLinks");

if (menuToggle && navLinks) {
    menuToggle.addEventListener("click", function () {
        navLinks.classList.toggle("show");
    });
}


// Automatically hide notification messages
document.addEventListener("DOMContentLoaded", function () {
    const messages = document.querySelectorAll(".flash-message");
    const scanIndicator = document.getElementById("scanIndicator");
    const scanStatus = document.getElementById("scanStatus");

    messages.forEach(function (message) {
        setTimeout(function () {
            message.style.opacity = "0";

            setTimeout(function () {
                message.remove();
            }, 500);
        }, 4000);
    });
});


// Confirm before approving or rejecting a collection
const reviewForms = document.querySelectorAll(".review-form");

reviewForms.forEach(function (form) {
    form.addEventListener("submit", function (event) {
        const action = event.submitter
            ? event.submitter.value
            : "";

        let message = "Are you sure you want to continue?";

        if (action === "approve") {
            message = "Approve this collection and award points?";
        } else if (action === "reject") {
            message = "Are you sure you want to reject this collection?";
        }

        if (!confirm(message)) {
            event.preventDefault();
        }
    });
});


// Calculate the estimated points for bottle submissions
const bottleInput = document.getElementById("bottle_count");
const pointsPreview = document.getElementById("pointsPreview");

if (bottleInput && pointsPreview) {
    function updatePoints() {
        let count = Number(bottleInput.value);

        if (count < 0 || !Number.isFinite(count)) {
            count = 0;
        }

        pointsPreview.textContent = count * 10;
    }

    bottleInput.addEventListener("input", updatePoints);
    updatePoints();
}


// Show or hide passwords
const passwordButtons = document.querySelectorAll(".toggle-password");

passwordButtons.forEach(function (button) {
    button.addEventListener("click", function () {
        const input = document.getElementById(
            button.dataset.target
        );

        if (input) {
            if (input.type === "password") {
                input.type = "text";
                button.textContent = "Hide";
            } else {
                input.type = "password";
                button.textContent = "Show";
            }
        }
    });
});