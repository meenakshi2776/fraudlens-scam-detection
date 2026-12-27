import { adviceList, el, request, tone } from "./common.js";

const filters = {
  q: document.querySelector("#q"),
  category: document.querySelector("#category"),
  kind: document.querySelector("#kind"),
};
const scans = document.querySelector("#scans");
const status = document.querySelector("#status");
const error = document.querySelector("#history-error");
const clearAll = document.querySelector("#clear-all");
const dialog = document.querySelector("#confirm-clear");
const dates = new Intl.DateTimeFormat("en-IN", { dateStyle: "medium", timeStyle: "short" });
let latest = 0;

function scanRow(scan) {
  const remove = el("button", { type: "button", class: "link" }, "Delete");
  const when = dates.format(new Date(scan.created_at * 1000));
  remove.setAttribute("aria-label", `Delete scan from ${when}`);
  remove.addEventListener("click", () => act(() => request(`/api/history/${scan.id}`, { method: "DELETE" })));
  return el(
    "article",
    { class: `scan ${tone(scan.category)}` },
    el("div", {}, el("p", { class: "tag" }, scan.category), el("p", { class: "when" }, `Score ${scan.score}`)),
    el(
      "div",
      {},
      el("p", { class: "when" }, `${scan.kind === "url" ? "URL" : "Message"}, ${when}${scan.uncertain ? ", uncertain result" : ""}`),
      scan.excerpt ? el("p", {}, scan.excerpt) : null,
      el("p", {}, scan.indicators.length ? scan.indicators.join(". ") + "." : "No specific warning signs."),
      el("details", {}, el("summary", {}, "Recommended actions"), adviceList(scan.actions)),
    ),
    remove,
  );
}

function emptyState(filtered) {
  return filtered
    ? el("div", { class: "empty" }, el("h2", {}, "No scans match"), el("p", {}, "Try a different word or set both filters to Any."))
    : el(
        "div",
        { class: "empty" },
        el("h2", {}, "No scans yet"),
        el("p", {}, "Check a ", el("a", { href: "/message" }, "message"), " or a ", el("a", { href: "/url" }, "web address"), " and the result will appear here."),
      );
}

async function load() {
  const ticket = ++latest;
  const query = new URLSearchParams();
  for (const [name, field] of Object.entries(filters)) {
    if (field.value.trim()) query.set(name, field.value.trim());
  }
  const body = await request(`/api/history?${query}`);
  if (ticket !== latest) return; // a newer search has started
  const filtered = query.size > 0;
  const total = body.scans.length;
  scans.replaceChildren(...(total ? body.scans.map(scanRow) : [emptyState(filtered)]));
  status.textContent = total ? `${total} ${total === 1 ? "scan" : "scans"}` : "";
  clearAll.hidden = total === 0 && !filtered;
}

async function act(change = null) {
  error.hidden = true;
  try {
    if (change) await change();
    await load();
  } catch (problem) {
    status.textContent = "";
    error.textContent = problem.message;
    error.hidden = false;
  }
}

let timer;
filters.q.addEventListener("input", () => {
  clearTimeout(timer);
  timer = setTimeout(() => act(), 200);
});
filters.category.addEventListener("change", () => act());
filters.kind.addEventListener("change", () => act());
document.querySelector("#filters").addEventListener("submit", (event) => event.preventDefault());
clearAll.addEventListener("click", () => {
  dialog.returnValue = "cancel";
  dialog.showModal();
});
dialog.addEventListener("close", () => {
  if (dialog.returnValue === "clear") act(() => request("/api/history", { method: "DELETE" }));
});
act();
