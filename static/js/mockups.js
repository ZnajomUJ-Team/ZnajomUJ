// Behaviour used only by the screen mockups: character counters and a fake "saved" message.
document.addEventListener("DOMContentLoaded", () => {
  document.querySelectorAll("[data-counter-for]").forEach((counter) => {
    const field = document.getElementById(counter.dataset.counterFor);
    if (!field) return;
    const update = () => {
      counter.textContent = `${field.value.length} / ${field.maxLength}`;
    };
    field.addEventListener("input", update);
    update();
  });

  document.querySelectorAll("form[data-mockup]").forEach((form) => {
    form.addEventListener("submit", (event) => {
      event.preventDefault();
      const status = form.querySelector("[data-mockup-status]");
      if (!status) return;
      status.className = "alert alert-success";
      status.textContent = form.dataset.mockupMessage || "To makieta: nic nie zostało zapisane.";
    });
  });
});
