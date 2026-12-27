import { setUpChecker } from "./checker.js";

const count = document.querySelector("#count");

setUpChecker({
  endpoint: "/api/messages/analyze",
  field: "text",
  emptyMessage: "Paste a message to check.",
  busyLabel: "Checking…",
  onInput: (text) => {
    count.textContent = text.length.toLocaleString("en-IN");
  },
});
