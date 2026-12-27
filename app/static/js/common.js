/** Create an element. Text is always set as text, so user input is never parsed as HTML. */
export function el(tag, attributes = {}, ...children) {
  const node = document.createElement(tag);
  for (const [name, value] of Object.entries(attributes)) {
    if (value !== null && value !== undefined) node.setAttribute(name, value);
  }
  node.append(...children.filter((child) => child !== null && child !== undefined));
  return node;
}

export function list(items, className) {
  return el("ul", { class: className }, ...items.map((item) => el("li", {}, item)));
}

const REPORTING_PORTAL = "https://cybercrime.gov.in/";

/** Advice list, with the official reporting portal as a working link. */
export function adviceList(items) {
  return list(
    items.map((item) => {
      const [before, after] = item.split(REPORTING_PORTAL);
      if (after === undefined) return item;
      const link = el("a", { href: REPORTING_PORTAL, rel: "noopener" }, REPORTING_PORTAL);
      return el("span", {}, before, link, after);
    }),
    "actions",
  );
}

export const tone = (category) => category.split(" ")[0].toLowerCase();

export async function request(path, options = {}) {
  let response;
  try {
    response = await fetch(path, {
      ...options,
      headers: options.body ? { "Content-Type": "application/json" } : {},
    });
  } catch {
    throw new Error("Could not reach FraudLens. Check your connection and try again.");
  }
  const body = await response.json().catch(() => null);
  if (!response.ok) {
    throw new Error(body?.detail ?? "FraudLens is not responding properly. Try again in a minute.");
  }
  return body;
}
