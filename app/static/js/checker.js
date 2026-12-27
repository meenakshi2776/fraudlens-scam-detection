import { request } from "./common.js";
import { renderResult } from "./result.js";

/** Wire up a checker page. Both checkers share the same markup ids. */
export function setUpChecker({ endpoint, field, emptyMessage, busyLabel, onInput }) {
  const form = document.querySelector("#check-form");
  const input = document.querySelector("#check-input");
  const error = document.querySelector("#check-error");
  const result = document.querySelector("#result");
  const submit = form.querySelector("[type=submit]");
  const label = submit.textContent;

  function showError(message) {
    error.textContent = message;
    error.hidden = !message;
    input.setAttribute("aria-invalid", String(Boolean(message)));
  }

  async function check() {
    const text = input.value.trim();
    if (!text) {
      showError(emptyMessage);
      input.focus();
      return;
    }
    showError("");
    submit.disabled = true;
    submit.textContent = busyLabel;
    try {
      const saveExcerpt = document.querySelector("#save-excerpt").checked;
      const body = JSON.stringify({ [field]: text, save_excerpt: saveExcerpt });
      renderResult(result, await request(endpoint, { method: "POST", body }), text);
    } catch (problem) {
      result.hidden = true;
      showError(problem.message);
      input.focus();
    } finally {
      submit.disabled = false;
      submit.textContent = label;
    }
  }

  function fill(text) {
    input.value = text;
    onInput?.(text);
    showError("");
  }

  form.addEventListener("submit", (event) => {
    event.preventDefault();
    check();
  });
  input.addEventListener("input", () => onInput?.(input.value));
  document.querySelector("#clear").addEventListener("click", () => {
    fill("");
    result.hidden = true;
    input.focus();
  });
  for (const button of document.querySelectorAll("[data-example]")) {
    button.addEventListener("click", () => {
      fill(button.dataset.example);
      check();
    });
  }

  // Text handed over from the home page stays in this tab and is removed at once.
  const pending = sessionStorage.getItem("pending-check");
  if (pending) {
    sessionStorage.removeItem("pending-check");
    fill(pending);
    check();
  }
}
