const refreshForm = document.querySelector(
    "#news-refresh-form"
);

const refreshButton = document.querySelector(
    "#news-refresh-button"
);

const refreshButtonText = document.querySelector(
    "#refresh-button-text"
);

const newsLoading = document.querySelector(
    "#news-loading"
);


if (refreshForm && refreshButton && refreshButtonText && newsLoading) {

    refreshForm.addEventListener("submit", () => {

        refreshButton.disabled = true;

        refreshButtonText.textContent =
            "Обновление...";

        newsLoading.hidden = false;

        refreshForm.setAttribute(
            "aria-busy",
            "true"
        );

    });


    window.addEventListener("pageshow", () => {

        refreshButton.disabled = false;

        refreshButtonText.textContent =
            "Обновить новости";

        newsLoading.hidden = true;

        refreshForm.removeAttribute("aria-busy");

    });

}