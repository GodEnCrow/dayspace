(() => {

    const dialog = document.querySelector("#action-dialog");
    const title = document.querySelector("#dialog-title");
    const description = document.querySelector("#dialog-description");
    const field = document.querySelector("#dialog-field");
    const input = document.querySelector("#dialog-input");
    const confirmButton = document.querySelector("#dialog-confirm");


    // Универсальное модальное окно
    window.showActionDialog = function ({
        heading,
        text = "",
        value = null,
        buttonText = "Подтвердить",
        danger = false
    }) {

        title.textContent = heading;
        description.textContent = text;

        const hasInput = value !== null;

        field.hidden = !hasInput;
        input.disabled = !hasInput;
        input.value = hasInput ? value : "";

        confirmButton.textContent = buttonText;

        confirmButton.classList.toggle(
            "danger-button",
            danger
        );

        dialog.returnValue = "";

        return new Promise((resolve) => {

            dialog.addEventListener("close", () => {

                if (dialog.returnValue !== "confirm") {
                    resolve(null);
                    return;
                }

                resolve(
                    hasInput
                        ? input.value.trim()
                        : true
                );

            }, { once: true });

            dialog.showModal();

            if (hasInput) {
                input.focus();
                input.select();
            } else {
                dialog.querySelector(
                    '[value="cancel"]'
                ).focus();
            }

        });

    };


    // Подтверждение сброса адаптации
    document.querySelectorAll(
        "form[data-confirm]"
    ).forEach((form) => {

        form.addEventListener("submit", async (event) => {

            if (form.dataset.confirmed === "true") {
                delete form.dataset.confirmed;
                return;
            }

            event.preventDefault();

            const confirmed = await window.showActionDialog({
                heading: "Сбросить адаптацию?",
                text: form.dataset.confirm,
                buttonText: "Сбросить",
                danger: true
            });

            if (confirmed === true) {

                form.dataset.confirmed = "true";
                form.requestSubmit();

            }

        });

    });

})();