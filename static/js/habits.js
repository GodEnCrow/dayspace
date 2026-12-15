const section = document.querySelector("#habits-section");
const form = document.querySelector("#habit-form");
const nameInput = document.querySelector("#habit-name");
const errorBox = document.querySelector("#habit-error");

const selectedDate = section.dataset.date;

const csrfToken = form.querySelector(
    "[name=csrfmiddlewaretoken]"
).value;


// Отправка запроса к API
async function apiRequest(url, method, data = null) {
    const options = {
        method: method,
        headers: {
            "Content-Type": "application/json",
            "X-CSRFToken": csrfToken
        }
    };

    if (data !== null) {
        options.body = JSON.stringify(data);
    }

    const response = await fetch(url, options);

    if (!response.ok) {
        const error = await response.json().catch(() => null);

        const message = error
            ? Object.values(error).flat().join(" ")
            : `Ошибка сервера: ${response.status}`;

        throw new Error(message);
    }

    if (response.status === 204) {
        return null;
    }

    return await response.json();
}


// Выполнение действия и обработка ошибок
async function runAction(control, url, method, data = null) {
    errorBox.textContent = "";
    control.disabled = true;

    try {
        await apiRequest(url, method, data);
        window.location.reload();
        return true;
    } catch (error) {
        errorBox.textContent =
            "Не удалось выполнить действие: " + error.message;

        return false;
    } finally {
        control.disabled = false;
    }
}


// Создание привычки
form.addEventListener("submit", async (event) => {
    event.preventDefault();

    const name = nameInput.value.trim();

    if (!name) {
        errorBox.textContent = "Введите название привычки.";
        return;
    }

    await runAction(
        form.querySelector("button"),
        form.dataset.url,
        "POST",
        { name: name }
    );
});


// Отметка выполнения
document.querySelectorAll(".habit-checkbox").forEach(
    (checkbox) => {
        checkbox.addEventListener("change", async () => {
            const completed = checkbox.checked;

            const success = await runAction(
                checkbox,
                checkbox.dataset.url,
                "POST",
                {
                    date: selectedDate,
                    completed: completed
                }
            );

            if (!success) {
                checkbox.checked = !completed;
            }
        });
    }
);


// Редактирование привычки
document.querySelectorAll(".edit-habit").forEach(
    (button) => {

        button.addEventListener("click", async () => {

            const row = button.closest(".habit-row");

            const oldName = row.querySelector(
                ".habit-name"
            ).textContent.trim();

            const newName = await window.showActionDialog({
                heading: "Изменить привычку",
                text: "Введите новое название привычки.",
                value: oldName,
                buttonText: "Сохранить"
            });

            if (newName === null) {
                return;
            }

            if (!newName) {

                errorBox.textContent =
                    "Название не может быть пустым.";

                return;
            }

            await runAction(
                button,
                row.dataset.url,
                "PATCH",
                { name: newName }
            );

        });

    }
);


// Архивирование привычки
document.querySelectorAll(".delete-habit").forEach(
    (button) => {

        button.addEventListener("click", async () => {

            const row = button.closest(".habit-row");

            const name = row.querySelector(
                ".habit-name"
            ).textContent.trim();

            const confirmed = await window.showActionDialog({
                heading: "Удалить привычку?",
                text: `«${name}» будет перемещена в архив. История выполнения сохранится.`,
                buttonText: "Удалить",
                danger: true
            });

            if (confirmed !== true) {
                return;
            }

            await runAction(
                button,
                row.dataset.url,
                "DELETE"
            );

        });

    }
);