const API = "";
const $ = (id) => document.getElementById(id);
let currentUser = null;
let latestResumeText = "";

function toast(message) {
  const el = $("toast"); el.textContent = message; el.classList.add("show");
  setTimeout(() => el.classList.remove("show"), 3200);
}
async function api(path, options = {}) {
  const config = { credentials: "include", ...options };
  if (config.body && !(config.body instanceof FormData)) {
    config.headers = { "Content-Type": "application/json", ...(config.headers || {}) };
  }
  const response = await fetch(API + path, config);
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.detail || "Something went wrong. Please try again.");
  return data;
}
function showAuth(register = false) {
  $("login-form").classList.toggle("hidden", register);
  $("register-form").classList.toggle("hidden", !register);
  $("auth-title").textContent = register ? "Create your account" : "Sign in to your space";
  $("auth-subtitle").textContent = register ? "Start building a career that fits you." : "Continue building a career that fits you.";
  $("switch-copy").textContent = register ? "Already have an account?" : "New to CareerLens?";
  $("switch-auth").textContent = register ? "Sign in" : "Create an account";
}
function renderSavedProfile(profile = {}) {
  let box = $("saved-profile-summary");
  if (!box) {
    box = document.createElement("div");
    box.id = "saved-profile-summary";
    box.className = "result-box";
    box.style.marginTop = "18px";
    $("profile-form").parentNode.appendChild(box);
  }
  const hasData = profile.education || profile.interests || profile.skills || profile.experience;
  if (!hasData && !profile.full_name) {
    box.classList.add("hidden");
    return;
  }
  box.classList.remove("hidden");
  box.innerHTML = `
    <div style="font-weight:700; margin-bottom:10px; font-size:15px;">Saved Profile Summary</div>
    <div style="display:grid; gap:6px; font-size:14px;">
      <div><strong>Full name:</strong> ${escapeHtml(profile.full_name || "—")}</div>
      <div><strong>Education:</strong> ${escapeHtml(profile.education || "—")}</div>
      <div><strong>Career interests:</strong> ${escapeHtml(profile.interests || "—")}</div>
      <div><strong>Skills:</strong> ${escapeHtml(profile.skills || "—")}</div>
      <div><strong>Experience / projects:</strong> ${escapeHtml(profile.experience || "—")}</div>
    </div>
  `;
}
function enterApp(user, profile = {}) {
  currentUser = user;
  const displayName = profile.full_name || user.name;
  $("auth-screen").classList.add("hidden"); $("app").classList.remove("hidden");
  $("top-name").textContent = displayName; $("welcome-name").textContent = displayName.split(" ")[0];
  $("avatar").textContent = displayName.charAt(0).toUpperCase();
  $("profile-name").value = displayName;
  $("profile-education").value = profile.education || "";
  $("profile-interests").value = profile.interests || "";
  $("profile-skills").value = profile.skills || "";
  $("profile-experience").value = profile.experience || "";
  renderSavedProfile(profile);
  loadActivity();
}
function navigate(page) {
  document.querySelectorAll(".page").forEach(p => p.classList.remove("active"));
  $("page-" + page).classList.add("active");
  document.querySelectorAll(".nav-item").forEach(b => b.classList.toggle("active", b.dataset.page === page));
  const active = document.querySelector(`.nav-item[data-page="${page}"]`);
  $("page-name").textContent = active ? active.textContent.trim() : "Overview";
  $("sidebar").classList.remove("open");
}
async function loadActivity() {
  try {
    const data = await api("/api/activity");
    $("activity-list").innerHTML = data.items.length ? data.items.map(item =>
      `<div class="activity-row"><b>${escapeHtml(item.activity_type)}</b><small>${escapeHtml(item.created_at)}</small></div>`
    ).join("") : '<div class="empty-state">No activity yet. Try one of the career tools above.</div>';
  } catch {}
}
function escapeHtml(value) {
  return String(value || "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
}
function showResult(id, text) {
  const el = $(id); el.classList.remove("hidden"); el.textContent = text;
}
async function withLoading(form, buttonText, task) {
  const button = form.querySelector("button[type=submit],button:not([type])");
  const original = button.textContent; button.disabled = true; button.textContent = "Working...";
  try { await task(); } catch (err) { toast(err.message); }
  finally { button.disabled = false; button.textContent = original; }
}
const topProfileBadge = $("top-name")?.parentElement?.parentElement || $("top-name")?.parentElement;
if (topProfileBadge) {
  topProfileBadge.style.cursor = "pointer";
  topProfileBadge.title = "View My Profile";
  topProfileBadge.addEventListener("click", () => navigate("profile"));
}
$("switch-auth").addEventListener("click", function (event) {
    event.preventDefault();
    const registerForm = $("register-form");
    const isRegisterHidden = registerForm.classList.contains("hidden");
    showAuth(isRegisterHidden);
});
$("login-form").addEventListener("submit", async e => {
  e.preventDefault();
  await withLoading(e.currentTarget, "", async () => {
    const data = await api("/api/login", {method:"POST", body:JSON.stringify({email:$("login-email").value,password:$("login-password").value})});
    const me = await api("/api/me"); enterApp(data.user, me.profile); toast("Welcome back!");
  });
});
$("register-form").addEventListener("submit", async e => {
  e.preventDefault();
  await withLoading(e.currentTarget, "", async () => {
    const data = await api("/api/register", {method:"POST",body:JSON.stringify({name:$("register-name").value,email:$("register-email").value,password:$("register-password").value})});
    const me = await api("/api/me"); enterApp(data.user, me.profile); toast("Your account is ready!");
  });
});
$("logout-btn").addEventListener("click", async () => {
  try { await api("/api/logout",{method:"POST"}); } catch {}
  $("app").classList.add("hidden"); $("auth-screen").classList.remove("hidden"); showAuth(false);
});
document.querySelectorAll(".nav-item").forEach(b => b.addEventListener("click", () => navigate(b.dataset.page)));
document.querySelectorAll("[data-go]").forEach(b => b.addEventListener("click", () => navigate(b.dataset.go)));
$("menu-toggle").addEventListener("click", () => $("sidebar").classList.toggle("open"));
$("profile-form").addEventListener("submit", async e => {
  e.preventDefault();
  await withLoading(e.currentTarget, "", async () => {
    const payload = {
      full_name:$("profile-name").value, education:$("profile-education").value,
      interests:$("profile-interests").value, skills:$("profile-skills").value,
      experience:$("profile-experience").value
    };
    await api("/api/profile",{method:"PUT",body:JSON.stringify(payload)});
    const displayName = payload.full_name || currentUser.name;
    $("top-name").textContent = displayName;
    $("welcome-name").textContent = displayName.split(" ")[0];
    $("avatar").textContent = displayName.charAt(0).toUpperCase();
    renderSavedProfile(payload);
    toast("Profile saved successfully.");
  });
});
$("resume-file").addEventListener("change", e => $("file-name").textContent = e.target.files[0]?.name || "No file selected");
$("resume-form").addEventListener("submit", async e => {
  e.preventDefault();
  await withLoading(e.currentTarget, "", async () => {
    const file = $("resume-file").files[0]; if (!file) throw new Error("Choose your resume first.");
    const form = new FormData(); form.append("file", file);
    showResult("resume-result", "Analyzing your resume with IBM Granite...");
    const data = await api("/api/resume/analyze",{method:"POST",body:form});
    latestResumeText = data.resume_text; showResult("resume-result", data.answer); await loadActivity();
  });
});
$("match-form").addEventListener("submit", async e => {
  e.preventDefault();
  await withLoading(e.currentTarget, "", async () => {
    showResult("match-result","Comparing your resume and job description with IBM Granite...");
    const data = await api("/api/job-match",{method:"POST",body:JSON.stringify({resume_text:$("match-resume").value,job_description:$("job-description").value})});
    showResult("match-result",data.answer); await loadActivity();
  });
});
$("roadmap-form").addEventListener("submit", async e => {
  e.preventDefault();
  await withLoading(e.currentTarget, "", async () => {
    showResult("roadmap-result","Creating your personalized roadmap with IBM Granite...");
    const data = await api("/api/roadmap",{method:"POST",body:JSON.stringify({text:$("roadmap-goal").value})});
    showResult("roadmap-result",data.answer); await loadActivity();
  });
});
$("interview-form").addEventListener("submit", async e => {
  e.preventDefault();
  await withLoading(e.currentTarget, "", async () => {
    showResult("interview-result","Preparing interview practice with IBM Granite...");
    const data = await api("/api/interview",{method:"POST",body:JSON.stringify({text:$("interview-role").value})});
    showResult("interview-result",data.answer); await loadActivity();
  });
});
function addMessage(text, who) {
  const div = document.createElement("div"); div.className = "message " + who; div.textContent = text;
  $("chat-messages").appendChild(div); $("chat-messages").scrollTop = $("chat-messages").scrollHeight;
}
$("chat-form").addEventListener("submit", async e => {
  e.preventDefault(); const message = $("chat-message").value.trim(); if (!message) return;
  $("chat-message").value = ""; addMessage(message,"user");
  const pending = document.createElement("div"); pending.className="message assistant"; pending.textContent="Thinking..."; $("chat-messages").appendChild(pending);
  try {
    const data = await api("/api/chat",{method:"POST",body:JSON.stringify({message})});
    pending.textContent = data.answer; await loadActivity();
  } catch(err) { pending.textContent = err.message; }
  $("chat-messages").scrollTop = $("chat-messages").scrollHeight;
});
(async function init() {
  try { const data = await api("/api/me"); enterApp(data.user,data.profile); }
  catch { showAuth(false); }
})();

$("roadmap-form").addEventListener("submit", async e => {
  e.preventDefault();
  await withLoading(e.currentTarget, "", async () => {
    showResult("roadmap-result","Creating your personalized roadmap with IBM Granite...");
    const data = await api("/api/roadmap",{method:"POST",body:JSON.stringify({text:$("roadmap-goal").value})});
    showResult("roadmap-result",data.answer); await loadActivity();
  });
});
$("interview-form").addEventListener("submit", async e => {
  e.preventDefault();
  await withLoading(e.currentTarget, "", async () => {
    showResult("interview-result","Preparing interview practice with IBM Granite...");
    const data = await api("/api/interview",{method:"POST",body:JSON.stringify({text:$("interview-role").value})});
    showResult("interview-result",data.answer); await loadActivity();
  });
});
function addMessage(text, who) {
  const div = document.createElement("div"); div.className = "message " + who; div.textContent = text;
  $("chat-messages").appendChild(div); $("chat-messages").scrollTop = $("chat-messages").scrollHeight;
}
$("chat-form").addEventListener("submit", async e => {
  e.preventDefault(); const message = $("chat-message").value.trim(); if (!message) return;
  $("chat-message").value = ""; addMessage(message,"user");
  const pending = document.createElement("div"); pending.className="message assistant"; pending.textContent="Thinking..."; $("chat-messages").appendChild(pending);
  try {
    const data = await api("/api/chat",{method:"POST",body:JSON.stringify({message})});
    pending.textContent = data.answer; await loadActivity();
  } catch(err) { pending.textContent = err.message; }
  $("chat-messages").scrollTop = $("chat-messages").scrollHeight;
});
(async function init() {
  try { const data = await api("/api/me"); enterApp(data.user,data.profile); }
  catch { showAuth(false); }
})();
