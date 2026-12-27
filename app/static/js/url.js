import { setUpChecker } from "./checker.js";

setUpChecker({
  endpoint: "/api/urls/analyze",
  field: "url",
  emptyMessage: "Enter a website address to check.",
  busyLabel: "Checking…",
});
