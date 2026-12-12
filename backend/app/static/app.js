const state = {
  user: null,
  roles: [],
  wallet: null,
};

const feedback = document.getElementById("app-feedback");
const TYPE_LABELS = {
  TRANSFER: "Transfert",
  DEPOSIT: "Dépôt",
  WITHDRAWAL: "Retrait",
};

function showFeedback(message, kind = "") {
  feedback.textContent = message;
  feedback.className = `feedback ${kind}`.trim();
  feedback.hidden = false;
  window.clearTimeout(showFeedback.timer);
  showFeedback.timer = window.setTimeout(() => {
    feedback.hidden = true;
  }, 6000);
}

function newIdempotencyKey() {
  if (window.crypto && typeof window.crypto.randomUUID === "function") {
    return window.crypto.randomUUID();
  }
  return `key-${Date.now()}-${Math.random().toString(36).slice(2, 12)}`;
}

function formatMoney(value) {
  const number = Number(value ?? 0);
  return new Intl.NumberFormat("fr-FR", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(Number.isFinite(number) ? number : 0);
}

function formatDate(value) {
  if (!value) return "—";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return date.toLocaleString("fr-FR", {
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

function makeElement(tag, className, text) {
  const element = document.createElement(tag);
  if (className) element.className = className;
  if (text !== undefined && text !== null) element.textContent = text;
  return element;
}

function statusBadge(status) {
  const value = (status || "UNKNOWN").toUpperCase();
  return makeElement("span", `status-pill status-${value.toLowerCase()}`, value);
}

async function api(path, options = {}) {
  const request = { ...options, headers: { ...(options.headers || {}) } };
  if (request.body !== undefined) {
    request.headers["Content-Type"] = "application/json";
    request.body = JSON.stringify(request.body);
  }

  const response = await fetch(path, request);
  let data = {};
  try {
    data = await response.json();
  } catch (_error) {
    data = {};
  }

  if (response.status === 401) {
    window.location.assign("/login");
    throw new Error("Session expirée.");
  }
  if (!response.ok) {
    throw new Error(data?.error?.message || "Une erreur est survenue.");
  }
  return data;
}

function isAgentOrAdmin() {
  return state.roles.includes("AGENT") || state.roles.includes("ADMIN");
}

function updateIdentity() {
  const role = state.roles.includes("ADMIN")
    ? "ADMIN"
    : state.roles.includes("AGENT")
      ? "AGENT"
      : "CLIENT";
  const badge = document.getElementById("user-role");
  badge.textContent = role;
  badge.classList.toggle("agent", role === "AGENT");
  badge.classList.toggle("admin", role === "ADMIN");
  document.getElementById("user-name").textContent = state.user.full_name;
  document.getElementById("user-phone").textContent = state.user.phone;
}

async function loadSession() {
  const data = await api("/auth/me");
  state.user = data.user;
  state.roles = data.roles || [];
  updateIdentity();
}

async function loadWallet() {
  const data = await api("/wallet");
  state.wallet = data.wallet;
  document.getElementById("balance").textContent = formatMoney(data.wallet.balance);
  document.getElementById("wallet-number").textContent = data.wallet.wallet_number;
  const status = document.getElementById("wallet-status");
  status.textContent = data.wallet.status;
  status.className = `status-pill status-${String(data.wallet.status).toLowerCase()}`;
}

function historyItem(transaction) {
  const item = makeElement("article", "history-item");
  const meta = makeElement("div", "meta");
  const title = TYPE_LABELS[transaction.type] || transaction.type;
  meta.append(makeElement("strong", "", title));
  meta.append(
    makeElement(
      "small",
      "",
      `${formatDate(transaction.created_at)} · ${transaction.reference}`,
    ),
  );
  if (transaction.counterparty) {
    meta.append(makeElement("small", "", `Contrepartie : ${transaction.counterparty}`));
  }

  const right = makeElement("div", "request-actions");
  const direction = transaction.direction;
  const sign = direction === "CREDIT" ? "+" : direction === "DEBIT" ? "−" : "";
  const amountClass =
    direction === "CREDIT"
      ? "amount-positive"
      : direction === "DEBIT"
        ? "amount-negative"
        : "";
  right.append(
    makeElement(
      "strong",
      amountClass,
      `${sign}${formatMoney(transaction.amount)} ${transaction.currency}`,
    ),
  );
  right.append(statusBadge(transaction.status));
  item.append(meta, right);
  return item;
}

async function loadHistory() {
  const container = document.getElementById("history");
  try {
    const data = await api("/wallet/transactions?per_page=30");
    container.replaceChildren();
    if (!data.items.length) {
      container.append(makeElement("p", "empty", "Aucune opération pour le moment."));
      return;
    }
    data.items.forEach((transaction) => container.append(historyItem(transaction)));
  } catch (error) {
    container.replaceChildren(makeElement("p", "empty", error.message));
  }
}

function pendingFirst(items) {
  const pending = new Set(["SUBMITTED", "APPROVED", "PENDING", "PROCESSING"]);
  return [...items].sort((left, right) => {
    const leftPending = pending.has(left.status) ? 0 : 1;
    const rightPending = pending.has(right.status) ? 0 : 1;
    if (leftPending !== rightPending) return leftPending - rightPending;
    return String(right.requested_at).localeCompare(String(left.requested_at));
  });
}

function requestItem(request, kind) {
  const item = makeElement("article", "request-item");
  const meta = makeElement("div", "meta");

  const who =
    request.customer_name && request.customer_phone
      ? `${request.customer_name} · ${request.customer_phone}`
      : request.customer_phone || request.wallet_number || "Portefeuille";
  meta.append(makeElement("strong", "", `${formatMoney(request.amount)} ${request.currency || "XAF"}`));
  meta.append(makeElement("small", "", who));
  meta.append(
    makeElement(
      "small",
      "",
      `${request.reference} · ${formatDate(request.requested_at)}`,
    ),
  );

  const actions = makeElement("div", "request-actions");
  actions.append(statusBadge(request.status));

  const canApprove =
    isAgentOrAdmin() && ["SUBMITTED", "APPROVED"].includes(request.status);
  if (canApprove) {
    const button = makeElement("button", "btn btn-primary btn-small", "Approuver");
    button.type = "button";
    button.addEventListener("click", async () => {
      button.disabled = true;
      button.textContent = "Traitement…";
      try {
        await api(
          `/wallet/${kind}/${encodeURIComponent(request.reference)}/approve`,
          { method: "POST", body: { idempotency_key: newIdempotencyKey() } },
        );
        showFeedback(
          `${kind === "deposits" ? "Dépôt" : "Retrait"} ${request.reference} approuvé.`,
          "success",
        );
        await Promise.all([loadWallet(), loadHistory(), loadRequests()]);
      } catch (error) {
        showFeedback(error.message, "error");
        button.disabled = false;
        button.textContent = "Approuver";
      }
    });
    actions.append(button);
  }

  item.append(meta, actions);
  return item;
}

async function loadRequests() {
  const deposits = document.getElementById("deposit-requests");
  const withdrawals = document.getElementById("withdrawal-requests");
  try {
    const [depositData, withdrawalData] = await Promise.all([
      api("/wallet/deposits?per_page=50"),
      api("/wallet/withdrawals?per_page=50"),
    ]);

    const scopeText =
      depositData.scope === "all"
        ? "Vue agent/admin : toutes les demandes."
        : "Vos demandes de dépôt et de retrait.";
    document.getElementById("requests-scope").textContent = scopeText;

    deposits.replaceChildren();
    const depositItems = pendingFirst(depositData.items || []);
    if (!depositItems.length) {
      deposits.append(makeElement("p", "empty", "Aucune demande de dépôt."));
    } else {
      depositItems.forEach((request) =>
        deposits.append(requestItem(request, "deposits")),
      );
    }

    withdrawals.replaceChildren();
    const withdrawalItems = pendingFirst(withdrawalData.items || []);
    if (!withdrawalItems.length) {
      withdrawals.append(makeElement("p", "empty", "Aucune demande de retrait."));
    } else {
      withdrawalItems.forEach((request) =>
        withdrawals.append(requestItem(request, "withdrawals")),
      );
    }
  } catch (error) {
    deposits.replaceChildren(makeElement("p", "empty", error.message));
    withdrawals.replaceChildren(makeElement("p", "empty", error.message));
  }
}

function activatePanel(name) {
  document.querySelectorAll("[data-panel]").forEach((button) => {
    button.classList.toggle("is-active", button.dataset.panel === name);
  });
  document.querySelectorAll("[data-panel-content]").forEach((panel) => {
    panel.classList.toggle("is-active", panel.dataset.panelContent === name);
  });
  if (name === "requests") loadRequests();
  if (name === "history") loadHistory();
  if (name === "transfer" || name === "deposit" || name === "withdrawal") loadWallet();
}

document.querySelectorAll("[data-panel]").forEach((button) => {
  button.addEventListener("click", () => activatePanel(button.dataset.panel));
});

document.getElementById("refresh-requests").addEventListener("click", loadRequests);
document.getElementById("refresh-history").addEventListener("click", loadHistory);

document.getElementById("transfer-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = event.currentTarget;
  const button = form.querySelector("button[type='submit']");
  button.disabled = true;
  try {
    const data = await api("/wallet/transfer", {
      method: "POST",
      body: {
        receiver_phone: form.receiver_phone.value.trim(),
        amount: form.amount.value,
        description: form.description.value.trim() || null,
        idempotency_key: newIdempotencyKey(),
      },
    });
    showFeedback(`Transfert ${data.transaction.reference} effectué.`, "success");
    form.amount.value = "";
    form.description.value = "";
    await Promise.all([loadWallet(), loadHistory()]);
  } catch (error) {
    showFeedback(error.message, "error");
  } finally {
    button.disabled = false;
  }
});

document.getElementById("deposit-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = event.currentTarget;
  const button = form.querySelector("button[type='submit']");
  button.disabled = true;
  try {
    const data = await api("/wallet/deposits", {
      method: "POST",
      body: {
        amount: form.amount.value,
        idempotency_key: newIdempotencyKey(),
      },
    });
    showFeedback(
      `Demande de dépôt ${data.deposit.reference} créée. Un agent doit l'approuver.`,
      "success",
    );
    form.amount.value = "";
    await Promise.all([loadWallet(), loadRequests()]);
    activatePanel("requests");
  } catch (error) {
    showFeedback(error.message, "error");
  } finally {
    button.disabled = false;
  }
});

document.getElementById("withdrawal-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = event.currentTarget;
  const button = form.querySelector("button[type='submit']");
  button.disabled = true;
  try {
    const data = await api("/wallet/withdrawals", {
      method: "POST",
      body: {
        amount: form.amount.value,
        idempotency_key: newIdempotencyKey(),
      },
    });
    showFeedback(
      `Demande de retrait ${data.withdrawal.reference} créée. Un agent doit l'approuver.`,
      "success",
    );
    form.amount.value = "";
    await Promise.all([loadWallet(), loadRequests()]);
    activatePanel("requests");
  } catch (error) {
    showFeedback(error.message, "error");
  } finally {
    button.disabled = false;
  }
});

document.getElementById("logout").addEventListener("click", async () => {
  try {
    await api("/auth/logout", { method: "POST" });
  } catch (_error) {
    // Redirect anyway: the local session is no longer usable.
  }
  window.location.assign("/login");
});

async function init() {
  try {
    await loadSession();
    await Promise.all([loadWallet(), loadHistory(), loadRequests()]);
  } catch (error) {
    showFeedback(error.message, "error");
  }
}

init();
