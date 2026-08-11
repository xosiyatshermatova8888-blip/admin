document.getElementById("login-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const errorBox = document.getElementById("login-error");
  const btn = document.getElementById("login-btn");
  errorBox.style.display = "none";
  btn.disabled = true;
  try {
    const resp = await fetch("/api/auth/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        username: document.getElementById("username").value.trim(),
        password: document.getElementById("password").value,
      }),
    });
    const data = await resp.json().catch(() => null);
    if (!resp.ok) {
      throw new Error(data && data.detail ? data.detail : "Kirishda xatolik yuz berdi");
    }
    window.location.href = "/dashboard";
  } catch (err) {
    errorBox.textContent = err.message;
    errorBox.style.display = "block";
    btn.disabled = false;
  }
});