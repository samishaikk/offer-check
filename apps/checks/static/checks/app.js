const form = document.getElementById("scan-form");
const button = document.getElementById("submit-button");
const statusBox = document.getElementById("status");
const resultBox = document.getElementById("result");

const POLL_INTERVAL_MS = 1000;
const MAX_POLLS = 20;

const VERDICT_LABELS = {
  low: "Low risk",
  suspicious: "Suspicious",
  high_risk: "High risk",
};

const SIGNAL_LABELS = {
  FEE_REQUEST: "Asks you to pay",
  TASK_EARNING: "Task-based earning",
  NO_INTERVIEW: "Selection without interview",
  UNREALISTIC_PAY: "Unrealistic pay",
  PERSONAL_DOCS_EARLY: "Asks for personal documents",
  URGENCY: "Pressure to act fast",
  UPI_ID_PRESENT: "Contains a UPI ID",
  CHAT_REDIRECT: "Moves you to WhatsApp/Telegram",
  FAKE_DOCUMENTS: "Sells fake work documents",
  PROXY_INTERVIEW: "Interview as someone else",
  MONEY_MULE: "Asks you to move money for them",
  LOOKALIKE_DOMAIN: "Look-alike website",
  FREE_EMAIL_CLAIMS_COMPANY: "Free email claiming a company",
  OFFICIAL_DOMAIN_MATCH: "Official company email",
  SENDER_NAME_IMPERSONATION: "Sender uses a company's name",
  NEW_DOMAIN: "Newly registered website",
  NO_MX_RECORD: "Domain can't receive email",
  BLOCKLISTED_ENTITY: "Reported by other users",
};

function csrfToken() {
  return document.querySelector('meta[name="csrf-token"]').content;
}

function sleep(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

function showStatus(message, isError = false) {
  statusBox.textContent = message;
  statusBox.classList.toggle("error", isError);
}

function firstError(body) {
  const messages = Object.values(body).flat();
  return messages[0] || "Something went wrong. Please try again.";
}

async function submitScan(inputType, content) {
  const response = await fetch("/api/scans/", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "X-CSRFToken": csrfToken(),
      "X-Client": "web",
    },
    body: JSON.stringify({ input_type: inputType, content }),
  });
  const body = await response.json();
  if (!response.ok) {
    throw new Error(firstError(body));
  }
  return body;
}

async function waitForResult(scanId) {
  for (let attempt = 1; attempt <= MAX_POLLS; attempt++) {
    const response = await fetch(`/api/scans/${scanId}/`);
    const scan = await response.json();
    if (scan.status === "done" || scan.status === "failed") {
      return scan;
    }
    showStatus(`Checking… (${attempt})`);
    await sleep(POLL_INTERVAL_MS);
  }
  throw new Error("This is taking longer than usual. Please try in a bit.");
}

function element(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

function renderSignal(signal) {
  const item = element("li", "signal");
  const points = signal.points > 0 ? `+${signal.points}` : `${signal.points}`;
  item.append(
    element("span", "signal-label", SIGNAL_LABELS[signal.code] || signal.code),
    element("span", "signal-points", points),
    element("span", "signal-evidence", `"${signal.evidence}"`),
  );
  return item;
}

function renderResult(scan) {
  resultBox.replaceChildren();
  if (scan.status === "failed") {
    showStatus("Something went wrong while checking. Please try again.", true);
    return;
  }

  const card = element("div", `card verdict-${scan.verdict}`);
  card.append(element("h2", null, `${VERDICT_LABELS[scan.verdict]} · ${scan.score}/100`));

  const meter = element("div", "meter");
  const fill = element("div", "meter-fill");
  fill.style.width = `${scan.score}%`;
  meter.append(fill);
  card.append(meter, element("p", "advice", scan.advice));

  if (scan.signals.length > 0) {
    card.append(element("h3", null, "Why"));
    const list = element("ul", "signals");
    scan.signals.forEach((signal) => list.append(renderSignal(signal)));
    card.append(list);
  } else {
    card.append(element("p", "muted", "No common warning signs found."));
  }

  resultBox.append(card);
  showStatus("");
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const data = new FormData(form);

  button.disabled = true;
  resultBox.replaceChildren();
  showStatus("Sending…");

  try {
    const created = await submitScan(data.get("input_type"), data.get("content"));
    const scan = await waitForResult(created.id);
    renderResult(scan);
  } catch (error) {
    showStatus(error.message, true);
  } finally {
    button.disabled = false;
  }
});