const form = document.querySelector("#home-form");
const input = document.querySelector("#home-input");
const error = document.querySelector("#home-error");

const isAddress = (text) => !/\s/.test(text) && (/^h(tt|xx)ps?:\/\//i.test(text) || /^[\w-]+(\.[\w-]+)+([/?#]|$)/.test(text));

form.addEventListener("submit", (event) => {
  event.preventDefault();
  const text = input.value.trim();
  error.hidden = Boolean(text);
  if (!text) {
    error.textContent = "Paste a message or a web address first.";
    input.focus();
    return;
  }
  sessionStorage.setItem("pending-check", text);
  window.location.assign(isAddress(text) ? "/url" : "/message");
});
