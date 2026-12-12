const feedback = document.getElementById("auth-feedback");
const loginForm = document.getElementById("login-form");
const registerForm = document.getElementById("register-form");

function showFeedback(message, kind = "") {
  feedback.textContent = message;
  feedback.className = `feedback ${kind}`.trim();
  feedback.hidden = false;
}

function hideFeedback() {
  feedback.hidden = true;
}

async function postJson(path, body) {
  const response = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  let data = {};
  try {
    data = await response.json();
  } catch (_error) {
    data = {};
  }
  if (!response.ok) {
    throw new Error(data?.error?.message || "Une erreur est survenue.");
  }
  return data;
}

function setBusy(form, busy) {
  const button = form.querySelector("button[type='submit']");
  button.disabled = busy;
  button.dataset.label = button.dataset.label || button.textContent;
  button.textContent = busy ? "Veuillez patienter…" : button.dataset.label;
}

document.querySelectorAll("[data-auth-tab]").forEach((button) => {
  button.addEventListener("click", () => {
    document.querySelectorAll("[data-auth-tab]").forEach((item) => {
      item.classList.toggle("is-active", item === button);
    });
    const isLogin = button.dataset.authTab === "login";
    loginForm.hidden = !isLogin;
    registerForm.hidden = isLogin;
    hideFeedback();
  });
});

loginForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  hideFeedback();
  setBusy(loginForm, true);
  try {
    await postJson("/auth/login", {
      phone: loginForm.phone.value.trim(),
      password: loginForm.password.value,
    });
    window.location.assign("/app");
  } catch (error) {
    showFeedback(error.message, "error");
    setBusy(loginForm, false);
  }
});

registerForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  hideFeedback();
  setBusy(registerForm, true);
  try {
    await postJson("/auth/register", {
      full_name: registerForm.full_name.value.trim(),
      phone: registerForm.phone.value.trim(),
      email: registerForm.email.value.trim() || null,
      password: registerForm.password.value,
    });
    window.location.assign("/app");
  } catch (error) {
    showFeedback(error.message, "error");
    setBusy(registerForm, false);
  }
});
