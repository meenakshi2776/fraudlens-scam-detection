import { adviceList, el, list, tone } from "./common.js";

const CATEGORIES = ["Low Risk", "Medium Risk", "High Risk", "Critical Risk"];

/** Wrap every flagged fragment in <mark>, merging overlaps. */
function markFragments(text, indicators) {
  const lower = text.toLowerCase();
  const ranges = [];
  for (const { fragments } of indicators) {
    for (const fragment of fragments) {
      const start = lower.indexOf(fragment.toLowerCase());
      if (start >= 0) ranges.push([start, start + fragment.length]);
    }
  }
  ranges.sort((a, b) => a[0] - b[0]);

  const output = el("p", { class: "marked", tabindex: "0", "aria-label": "Your message with flagged phrases highlighted" });
  let position = 0;
  for (const [start, end] of ranges) {
    if (end <= position) continue;
    const from = Math.max(start, position);
    output.append(text.slice(position, from), el("mark", {}, text.slice(from, end)));
    position = end;
  }
  output.append(text.slice(position));
  return output;
}

function verdict(result) {
  return el(
    "div",
    { class: `verdict ${tone(result.category)}` },
    el(
      "div",
      { class: "verdict-row" },
      el("h2", {}, result.category),
      el("p", { class: "score" }, "Risk score ", el("strong", {}, String(result.score)), " out of 100"),
    ),
    el("p", {}, result.summary),
    el(
      "ol",
      { class: "scale", "aria-hidden": "true" },
      ...CATEGORIES.map((name) =>
        el("li", { class: name === result.category ? "on" : null }, name.split(" ")[0]),
      ),
    ),
  );
}

function uncertainty(result) {
  if (!result.uncertain) return null;
  return el(
    "div",
    { class: "notice" },
    el("h3", {}, "Treat this result as uncertain"),
    list(result.uncertainty_reasons),
  );
}

function findings(result) {
  const section = el("section", {}, el("h2", {}, "Warning signs found"));
  if (!result.indicators.length) {
    section.append(el("p", {}, "None of the rule-based checks matched."));
    return section;
  }
  section.append(
    el("p", { class: "hint" }, "Found by written rules, separately from the model."),
    el(
      "ul",
      { class: "findings" },
      ...result.indicators.map((item) =>
        el(
          "li",
          {},
          el("h3", {}, item.title),
          item.fragments.length
            ? el("p", { class: "quoted" }, "Found: ", ...item.fragments.flatMap((f, i) => [i ? ", " : "", el("mark", {}, f)]))
            : null,
          el("p", {}, item.explanation),
        ),
      ),
    ),
  );
  return section;
}

function modelView(result) {
  const percent = Math.round(result.model_probability * 100);
  const subject = result.kind === "url" ? "address" : "wording";
  const section = el(
    "section",
    {},
    el("h2", {}, "What the model thinks"),
    el("p", {}, `The trained model gives this ${subject} ${percent} out of 100 for similarity to known ${result.kind === "url" ? "phishing addresses" : "scams"}. This is not the chance that it is a scam.`),
  );
  const pick = (direction) =>
    result.model_terms.filter((t) => t.direction === direction).map((t) => t.term).join(", ");
  const scam = pick("scam");
  const legitimate = pick("legitimate");
  if (scam || legitimate) {
    section.append(
      el(
        "dl",
        { class: "terms" },
        ...(scam ? [el("dt", {}, "Pushed the score up"), el("dd", {}, scam)] : []),
        ...(legitimate ? [el("dt", {}, "Pushed the score down"), el("dd", {}, legitimate)] : []),
      ),
    );
  }
  return section;
}

function linkResults(links) {
  if (!links.length) return null;
  return el(
    "section",
    {},
    el("h2", {}, "Links in this message"),
    el(
      "ul",
      { class: "findings" },
      ...links.map((link) =>
        el(
          "li",
          {},
          el("h3", {}, link.url),
          el("p", {}, `Belongs to ${link.domain}. ${link.category}, score ${link.score}. ${link.reasons.length ? link.reasons.join(". ") + "." : "No specific warning signs."}`),
        ),
      ),
    ),
  );
}

function addressParts(details, text) {
  const encryption = details.https === null ? "Not given" : details.https ? "HTTPS" : "HTTP, not encrypted";
  const rows = [
    ["Address checked", text],
    ["Domain it belongs to", details.domain],
    ["Connection", encryption],
  ];
  return el("dl", { class: "address" }, ...rows.flatMap(([name, value]) => [el("dt", {}, name), el("dd", {}, value)]));
}

export function renderResult(container, result, text) {
  const left = el(
    "div",
    {},
    el(
      "section",
      {},
      el("h2", {}, result.kind === "url" ? "The address" : "Your message, marked up"),
      result.kind === "url" ? addressParts(result.details, text) : markFragments(text, result.indicators),
    ),
    findings(result),
    linkResults(result.links),
  );
  const right = el(
    "div",
    {},
    el("section", {}, el("h2", {}, "What to do"), adviceList(result.actions)),
    result.notes.length ? el("section", {}, el("h2", {}, "Good to know"), list(result.notes, "actions")) : null,
    modelView(result),
  );
  container.replaceChildren(
    ...[verdict(result), uncertainty(result), el("div", { class: "result-grid" }, left, right)].filter(Boolean),
  );
  container.hidden = false;
  container.focus({ preventScroll: true });
  const calm = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  container.scrollIntoView({ behavior: calm ? "auto" : "smooth" });
}
