const form = document.querySelector(".contact-form");
const note = document.querySelector(".form-note");
const submitButton = form.querySelector('button[type="submit"]');
const endpoint = form.dataset.formspreeEndpoint;

form.addEventListener("submit", async (event) => {
  event.preventDefault();

  if (!endpoint || endpoint.includes("your_form_id")) {
    note.textContent =
      "Ajoutez d'abord votre identifiant Formspree dans le fichier index.html.";
    return;
  }

  const data = new FormData(form);

  note.textContent = "Envoi en cours...";
  submitButton.disabled = true;

  try {
    const response = await fetch(endpoint, {
      method: "POST",
      headers: {
        Accept: "application/json",
      },
      body: data,
    });

    const result = await response.json();

    if (!response.ok) {
      throw new Error(result.errors?.[0]?.message || result.error || "L'envoi a echoue.");
    }

    note.textContent = "Merci, votre demande a bien été envoyée.";
    form.reset();
  } catch (error) {
    note.textContent = error.message;
  } finally {
    submitButton.disabled = false;
  }
});
