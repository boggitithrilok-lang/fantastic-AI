const chatList = document.getElementById("chatList");
const messagesEl = document.getElementById("messages");
const welcome = document.getElementById("welcome");
const input = document.getElementById("messageInput");
const form = document.getElementById("chatForm");
const sendButton = document.getElementById("sendButton");
const sidebar = document.getElementById("sidebar");
let currentChatId = null;

async function api(url, options = {}) {
  const response = await fetch(url, {
    headers: { "Content-Type": "application/json" },
    ...options
  });
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || "Something went wrong.");
  return data;
}

function showWelcome(show) {
  welcome.style.display = show ? "block" : "none";
}

function addMessage(role, content) {
  showWelcome(false);
  const item = document.createElement("div");
  item.className = `message ${role}`;
  const avatar = document.createElement("div");
  avatar.className = "avatar";
  avatar.textContent = role === "user" ? "You" : "✦";
  const body = document.createElement("div");
  body.className = "message-content";
  body.textContent = content;
  item.append(avatar, body);
  messagesEl.appendChild(item);
  document.getElementById("conversation").scrollTop =
    document.getElementById("conversation").scrollHeight;
}

async function refreshChats() {
  const chats = await api("/api/chats");
  chatList.replaceChildren();
  chats.forEach(chat => {
    const row = document.createElement("div");
    row.className = "chat-item";
    const open = document.createElement("button");
    open.className = "chat-open";
    open.textContent = chat.title || "New chat";
    open.onclick = () => loadChat(chat.id);
    const del = document.createElement("button");
    del.className = "chat-delete";
    del.textContent = "×";
    del.title = "Delete chat";
    del.onclick = async () => {
      if (!confirm("Delete this conversation?")) return;
      await api(`/api/chats/${chat.id}`, { method: "DELETE" });
      if (currentChatId === chat.id) {
        currentChatId = null;
        messagesEl.replaceChildren();
        showWelcome(true);
      }
      refreshChats();
    };
    row.append(open, del);
    chatList.append(row);
  });
}

async function startNewChat() {
  const result = await api("/api/chats", { method: "POST", body: "{}" });
  currentChatId = result.id;
  messagesEl.replaceChildren();
  showWelcome(true);
  await refreshChats();
  input.focus();
  sidebar.classList.remove("open");
}

async function loadChat(id) {
  currentChatId = id;
  const messages = await api(`/api/chats/${id}/messages`);
  messagesEl.replaceChildren();
  messages.forEach(message => addMessage(message.role, message.content));
  showWelcome(messages.length === 0);
  sidebar.classList.remove("open");
}

async function sendMessage(text) {
  const message = text.trim();
  if (!message) return;
  if (!currentChatId) await startNewChat();

  addMessage("user", message);
  input.value = "";
  input.style.height = "auto";
  sendButton.disabled = true;

  const typing = document.createElement("div");
  typing.className = "typing";
  typing.textContent = "Thinking…";
  messagesEl.append(typing);

  try {
    const result = await api("/api/chat", {
      method: "POST",
      body: JSON.stringify({ chat_id: currentChatId, message })
    });
    typing.remove();
    addMessage("assistant", result.answer);
    await refreshChats();
  } catch (error) {
    typing.remove();
    addMessage("assistant", `Error: ${error.message}`);
  } finally {
    sendButton.disabled = false;
    input.focus();
  }
}

form.addEventListener("submit", event => {
  event.preventDefault();
  sendMessage(input.value);
});

input.addEventListener("input", () => {
  input.style.height = "auto";
  input.style.height = `${Math.min(input.scrollHeight, 160)}px`;
});

input.addEventListener("keydown", event => {
  if (event.key === "Enter" && !event.shiftKey) {
    event.preventDefault();
    form.requestSubmit();
  }
});

document.getElementById("newChat").onclick = startNewChat;
document.getElementById("menuButton").onclick = () => sidebar.classList.toggle("open");
document.querySelectorAll(".suggestion").forEach(button => {
  button.addEventListener("click", () => sendMessage(button.textContent));
});

(async function init() {
  await refreshChats();
  await startNewChat();
})();
