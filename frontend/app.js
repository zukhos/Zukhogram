const state = {
  me: null,
  users: [],
  messages: [],
  activeUser: null,
};

const el = {
  authView: document.querySelector("#authView"),
  appView: document.querySelector("#appView"),
  authForm: document.querySelector("#authForm"),
  nicknameInput: document.querySelector("#nicknameInput"),
  passwordInput: document.querySelector("#passwordInput"),
  registerButton: document.querySelector("#registerButton"),
  authStatus: document.querySelector("#authStatus"),
  meLabel: document.querySelector("#meLabel"),
  logoutButton: document.querySelector("#logoutButton"),
  refreshButton: document.querySelector("#refreshButton"),
  exportButton: document.querySelector("#exportButton"),
  userSearchInput: document.querySelector("#userSearchInput"),
  usersList: document.querySelector("#usersList"),
  chatTitle: document.querySelector("#chatTitle"),
  chatSubtitle: document.querySelector("#chatSubtitle"),
  messagesList: document.querySelector("#messagesList"),
  messageForm: document.querySelector("#messageForm"),
  messageTextInput: document.querySelector("#messageTextInput"),
  fileInput: document.querySelector("#fileInput"),
  folderInput: document.querySelector("#folderInput"),
  filesSummary: document.querySelector("#filesSummary"),
  messageStatus: document.querySelector("#messageStatus"),
  sendButton: document.querySelector("#sendButton"),
};

function setStatus(node, text, type = "") {
  node.textContent = text || "";
  node.className = `status ${type}`.trim();
}

function formatBytes(bytes) {
  if (!bytes) return "0 Б";
  const units = ["Б", "КБ", "МБ", "ГБ"];
  const index = Math.min(Math.floor(Math.log(bytes) / Math.log(1024)), units.length - 1);
  const value = bytes / 1024 ** index;
  return `${value.toFixed(value >= 10 || index === 0 ? 0 : 1)} ${units[index]}`;
}

function formatDate(value) {
  return new Intl.DateTimeFormat("ru-RU", {
    dateStyle: "short",
    timeStyle: "short",
  }).format(new Date(value));
}

async function api(path, options = {}) {
  const headers = options.body instanceof FormData ? {} : { "Content-Type": "application/json" };
  const response = await fetch(path, {
    credentials: "include",
    ...options,
    headers: { ...headers, ...(options.headers || {}) },
  });

  const text = await response.text();
  const data = text ? JSON.parse(text) : null;
  if (!response.ok) {
    throw new Error(data?.detail || "Запрос не выполнен.");
  }
  return data;
}

function showAuth() {
  state.me = null;
  state.activeUser = null;
  el.authView.classList.remove("hidden");
  el.appView.classList.add("hidden");
}

async function showApp(user) {
  state.me = user;
  el.meLabel.textContent = user.nickname;
  el.authView.classList.add("hidden");
  el.appView.classList.remove("hidden");
  await refreshApp();
}

async function refreshApp() {
  const query = el.userSearchInput.value.trim();
  const [users, messages] = await Promise.all([
    api(`/api/users${query ? `?query=${encodeURIComponent(query)}` : ""}`),
    api("/api/messages"),
  ]);
  state.users = users;
  state.messages = messages;
  renderUsers();
  renderMessages();
}

function renderUsers() {
  el.usersList.innerHTML = "";
  if (!state.users.length) {
    const empty = document.createElement("div");
    empty.className = "empty";
    empty.textContent = "Пользователей пока нет.";
    el.usersList.append(empty);
    return;
  }

  for (const user of state.users) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "user-button";
    if (state.activeUser?.id === user.id) {
      button.classList.add("active");
    }
    button.textContent = user.nickname;
    button.addEventListener("click", () => selectUser(user));
    el.usersList.append(button);
  }
}

function selectUser(user) {
  state.activeUser = user;
  el.chatTitle.textContent = user.nickname;
  el.chatSubtitle.textContent = "Можно отправить текст, файл или папку";
  setStatus(el.messageStatus, "");
  renderUsers();
  renderMessages();
}

function messagesForActiveUser() {
  if (!state.activeUser) return [];
  return state.messages.filter((message) => message.otherUser.id === state.activeUser.id);
}

function renderMessages() {
  el.messagesList.innerHTML = "";

  if (!state.activeUser) {
    const empty = document.createElement("div");
    empty.className = "empty";
    empty.textContent = "Выберите пользователя слева, чтобы открыть чат.";
    el.messagesList.append(empty);
    return;
  }

  const messages = messagesForActiveUser();
  if (!messages.length) {
    const empty = document.createElement("div");
    empty.className = "empty";
    empty.textContent = "Сообщений пока нет.";
    el.messagesList.append(empty);
    return;
  }

  for (const message of messages) {
    el.messagesList.append(createMessageNode(message));
  }
  el.messagesList.scrollTop = el.messagesList.scrollHeight;
}

function createMessageNode(message) {
  const card = document.createElement("article");
  card.className = `message ${message.isMine ? "mine" : ""}`.trim();

  if (message.text) {
    const text = document.createElement("p");
    text.className = "message-text";
    text.textContent = message.text;
    card.append(text);
  }

  if (message.attachments.length) {
    const attachments = document.createElement("div");
    attachments.className = "attachments";
    for (const attachment of message.attachments) {
      const row = document.createElement("div");
      row.className = "attachment";

      const link = document.createElement("a");
      link.href = `/api/messages/${message.id}/attachments/${attachment.id}/download`;
      link.textContent = `${attachment.relativePath} (${formatBytes(attachment.sizeBytes)})`;

      row.append(link);
      attachments.append(row);
    }
    card.append(attachments);
  }

  const meta = document.createElement("div");
  meta.className = "message-meta";
  meta.textContent = `${message.isMine ? "Вы" : message.sender.nickname} · ${formatDate(message.createdAt)}`;
  card.append(meta);

  return card;
}

function selectedUploads() {
  const normalFiles = Array.from(el.fileInput.files || []).map((file) => ({
    file,
    relativePath: file.name,
  }));
  const folderFiles = Array.from(el.folderInput.files || []).map((file) => ({
    file,
    relativePath: file.webkitRelativePath || file.name,
  }));
  return [...normalFiles, ...folderFiles];
}

function updateFilesSummary() {
  const uploads = selectedUploads();
  if (!uploads.length) {
    el.filesSummary.textContent = "";
    return;
  }

  const totalBytes = uploads.reduce((sum, item) => sum + item.file.size, 0);
  el.filesSummary.textContent = `${uploads.length} файлов, ${formatBytes(totalBytes)}`;
}

async function handleAuth(mode) {
  setStatus(el.authStatus, "");
  const nickname = el.nicknameInput.value.trim();
  const password = el.passwordInput.value;

  try {
    const user = await api(`/api/${mode}`, {
      method: "POST",
      body: JSON.stringify({ nickname, password }),
    });
    el.passwordInput.value = "";
    await showApp(user);
  } catch (error) {
    setStatus(el.authStatus, error.message, "error");
  }
}

async function sendMessage(event) {
  event.preventDefault();
  if (!state.activeUser) {
    setStatus(el.messageStatus, "Сначала выберите пользователя.", "error");
    return;
  }

  const text = el.messageTextInput.value.trim();
  const uploads = selectedUploads();
  if (!text && !uploads.length) {
    setStatus(el.messageStatus, "Добавьте текст или файл.", "error");
    return;
  }

  const formData = new FormData();
  formData.append("recipient_nickname", state.activeUser.nickname);
  formData.append("text", text);
  for (const upload of uploads) {
    formData.append("files", upload.file, upload.file.name);
    formData.append("relative_paths", upload.relativePath);
  }

  el.sendButton.disabled = true;
  setStatus(el.messageStatus, "Отправляю...");

  try {
    await api("/api/messages", { method: "POST", body: formData });
    el.messageTextInput.value = "";
    el.fileInput.value = "";
    el.folderInput.value = "";
    updateFilesSummary();
    setStatus(el.messageStatus, "Отправлено.", "success");
    await refreshApp();
  } catch (error) {
    setStatus(el.messageStatus, error.message, "error");
  } finally {
    el.sendButton.disabled = false;
  }
}

el.authForm.addEventListener("submit", (event) => {
  event.preventDefault();
  handleAuth("login");
});

el.registerButton.addEventListener("click", () => handleAuth("register"));

el.logoutButton.addEventListener("click", async () => {
  await api("/api/logout", { method: "POST" });
  showAuth();
});

el.refreshButton.addEventListener("click", refreshApp);
el.exportButton.addEventListener("click", () => {
  window.location.href = "/api/mail/export";
});
el.userSearchInput.addEventListener("input", refreshApp);
el.fileInput.addEventListener("change", updateFilesSummary);
el.folderInput.addEventListener("change", updateFilesSummary);
el.messageForm.addEventListener("submit", sendMessage);

async function boot() {
  try {
    const user = await api("/api/me");
    await showApp(user);
  } catch {
    showAuth();
  }
}

boot();
