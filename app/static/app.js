const uploadForm = document.querySelector("#upload-form");
const chatForm = document.querySelector("#chat-form");
const statusNode = document.querySelector("#upload-status");
const documentList = document.querySelector("#document-list");
const messages = document.querySelector("#messages");

async function parseResponse(response) {
  const data = await response.json();
  if (!response.ok) throw new Error(data.detail || "请求失败");
  return data;
}

async function loadDocuments() {
  const documents = await fetch("/api/documents").then(parseResponse);
  documentList.innerHTML = documents.map(doc => `<li><span>${doc.filename}</span><span class="badge">${doc.status} · ${doc.chunk_count} 个片段</span></li>`).join("");
}

uploadForm.addEventListener("submit", async event => {
  event.preventDefault();
  const button = uploadForm.querySelector("button");
  const file = document.querySelector("#file").files[0];
  const formData = new FormData();
  formData.append("file", file);
  button.disabled = true;
  statusNode.textContent = "正在解析、切分并向量化文档……";
  try {
    const doc = await fetch("/api/documents", { method: "POST", body: formData }).then(parseResponse);
    statusNode.textContent = `处理完成：${doc.filename}，生成 ${doc.chunk_count} 个文本片段。`;
    await loadDocuments();
  } catch (error) { statusNode.textContent = error.message; }
  finally { button.disabled = false; }
});

function appendMessage(text, type, sources = []) {
  const article = document.createElement("article");
  article.className = `message ${type}`;
  article.textContent = text;
  if (sources.length) {
    const sourceNode = document.createElement("div");
    sourceNode.className = "sources";
    sourceNode.textContent = sources.map((source, index) => `[来源${index + 1}] ${source.filename}：${source.content}`).join("\n\n");
    article.appendChild(sourceNode);
  }
  messages.appendChild(article);
  messages.scrollTop = messages.scrollHeight;
}

chatForm.addEventListener("submit", async event => {
  event.preventDefault();
  const input = document.querySelector("#question");
  const button = chatForm.querySelector("button");
  const question = input.value.trim();
  appendMessage(question, "user"); input.value = ""; button.disabled = true;
  try {
    const result = await fetch("/api/chat", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ question, session_id: "web-demo" }) }).then(parseResponse);
    appendMessage(result.answer, "assistant", result.sources);
  } catch (error) { appendMessage(`请求失败：${error.message}`, "assistant"); }
  finally { button.disabled = false; }
});

loadDocuments().catch(() => {});
