const api = {
  health: () => request("/api/health"),
  search: (query) => request(`/api/search?q=${encodeURIComponent(query)}`),
  article: (url) => request(`/api/article?url=${encodeURIComponent(url)}`),
  chat: (question) =>
    request("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question }),
    }),
};

const state = {
  selectedUrl: "",
  mode: "chatbot",
};

const elements = {
  statusKiwix: document.querySelector("#status-kiwix"),
  statusOllama: document.querySelector("#status-ollama"),
  modeButtons: [...document.querySelectorAll(".mode-button")],
  modeLinks: [...document.querySelectorAll("[data-mode-link]")],
  modeViews: [...document.querySelectorAll("[data-view]")],
  promptButtons: [...document.querySelectorAll("[data-prompt]")],
  searchForm: document.querySelector("#search-form"),
  searchInput: document.querySelector("#search-input"),
  resultsList: document.querySelector("#results-list"),
  reader: document.querySelector("#article-reader"),
  chatForm: document.querySelector("#chat-form"),
  chatInput: document.querySelector("#chat-input"),
  chatLog: document.querySelector("#chat-log"),
  charCount: document.querySelector("#char-count"),
  localUrl: document.querySelector("#local-url"),
  lanUrl: document.querySelector("#lan-url"),
};

bootstrap();

function bootstrap() {
  wireModes();
  wirePrompts();
  wireSearch();
  wireChat();
  setNetworkUrls();
  refreshHealth();
  setInterval(refreshHealth, 30000);

  const params = new URLSearchParams(window.location.search);
  const initialQuery = params.get("q");
  const hashMode = window.location.hash.replace("#", "");
  setMode(["chatbot", "biblioteca", "red"].includes(hashMode) ? hashMode : "chatbot");

  if (initialQuery) {
    elements.searchInput.value = initialQuery;
    setMode("biblioteca");
    performSearch(initialQuery);
  }
}

function wireModes() {
  elements.modeButtons.forEach((button) => {
    button.addEventListener("click", () => setMode(button.dataset.mode));
  });

  elements.modeLinks.forEach((link) => {
    link.addEventListener("click", (event) => {
      event.preventDefault();
      setMode(link.dataset.modeLink);
    });
  });
}

function setMode(mode) {
  state.mode = mode;
  elements.modeViews.forEach((view) => view.classList.toggle("active", view.dataset.view === mode));
  elements.modeButtons.forEach((button) => {
    const active = button.dataset.mode === mode;
    button.classList.toggle("active", active);
    button.setAttribute("aria-selected", String(active));
  });
  elements.modeLinks.forEach((link) => {
    link.classList.toggle("active", link.dataset.modeLink === mode);
  });
  window.history.replaceState({}, "", `${window.location.pathname}${window.location.search}#${mode}`);
}

function wirePrompts() {
  elements.promptButtons.forEach((button) => {
    button.addEventListener("click", () => {
      elements.chatInput.value = button.dataset.prompt;
      updateCharCount();
      elements.chatInput.focus();
    });
  });
}

function wireSearch() {
  elements.searchForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    await performSearch(elements.searchInput.value.trim());
  });
}

function wireChat() {
  elements.chatInput.addEventListener("input", updateCharCount);
  updateCharCount();

  elements.chatForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const question = elements.chatInput.value.trim();
    if (!question) return;

    appendUserMessage(question);
    elements.chatInput.value = "";
    updateCharCount();
    const button = elements.chatForm.querySelector("button");
    button.disabled = true;
    button.textContent = "Consultando...";

    const thinking = appendAssistantLoading();
    try {
      const response = await api.chat(question);
      renderAssistantAnswer(thinking, response);
    } catch (error) {
      renderAssistantError(thinking, `No pude consultar el backend: ${error.message}`);
    } finally {
      button.disabled = false;
      button.textContent = "Enviar";
    }
  });
}

async function refreshHealth() {
  try {
    const health = await api.health();
    setStatus(elements.statusKiwix, health.kiwix_ready, "Wikipedia lista", "Kiwix sin ZIM");
    setStatus(elements.statusOllama, health.ollama_ready, `Modelo ${health.ollama_model}`, "Ollama no disponible");
  } catch {
    setStatus(elements.statusKiwix, false, "Wikipedia lista", "Backend no disponible");
    setStatus(elements.statusOllama, false, "Modelo listo", "Backend no disponible");
  }
}

async function performSearch(query) {
  if (!query) return;
  setMode("biblioteca");
  elements.resultsList.innerHTML = loadingMarkup("Buscando en Wikipedia local...");
  elements.reader.innerHTML = placeholderMarkup("Selecciona un articulo", "Los resultados apareceran a la izquierda.");

  const url = new URL(window.location.href);
  url.searchParams.set("q", query);
  url.hash = "biblioteca";
  window.history.replaceState({}, "", url);

  try {
    const results = await api.search(query);
    renderResults(results);
  } catch (error) {
    elements.resultsList.innerHTML = emptyMarkup("No se pudo buscar", error.message);
  }
}

function renderResults(results) {
  if (!results.length) {
    elements.resultsList.innerHTML = emptyMarkup(
      "Sin resultados",
      "Confirma que el archivo ZIM este en data/zim/ y que Kiwix haya iniciado."
    );
    return;
  }

  elements.resultsList.innerHTML = "";
  results.forEach((result, index) => {
    const item = document.createElement("button");
    item.className = "result-item";
    item.type = "button";
    item.innerHTML = `
      <strong>${escapeHtml(result.title)}</strong>
      <span>${escapeHtml(result.snippet || result.url)}</span>
    `;
    item.addEventListener("click", () => loadArticle(result, item));
    elements.resultsList.appendChild(item);
    if (index === 0) {
      loadArticle(result, item);
    }
  });
}

async function loadArticle(result, item) {
  state.selectedUrl = result.url;
  [...document.querySelectorAll(".result-item")].forEach((node) => node.classList.remove("active"));
  item.classList.add("active");
  renderArticle(result);
}

function renderArticle(article) {
  elements.reader.innerHTML = `
    <div class="reader-header">
      <div>
        <span>Articulo</span>
        <h3>${escapeHtml(article.title)}</h3>
      </div>
      <a class="ghost-button" href="/kiwix${article.url}" target="_blank" rel="noreferrer">Abrir en Kiwix</a>
    </div>
    <div class="article-frame-shell">
      <iframe
        class="article-frame"
        title="Articulo ${escapeHtml(article.title)}"
        src="/kiwix${article.url}"
        loading="lazy"
      ></iframe>
    </div>
  `;
}

function appendUserMessage(text) {
  const message = document.createElement("article");
  message.className = "message user";
  message.innerHTML = `
    <div class="message-label">Tu pregunta</div>
    <p>${escapeHtml(text)}</p>
  `;
  elements.chatLog.appendChild(message);
  scrollChat();
}

function appendAssistantLoading() {
  const message = document.createElement("article");
  message.className = "message assistant";
  message.innerHTML = `
    <div class="message-label">Asistente</div>
    <div class="markdown-body"><p>Estoy buscando fuentes locales y preparando la respuesta...</p></div>
  `;
  elements.chatLog.appendChild(message);
  scrollChat();
  return message;
}

function renderAssistantAnswer(message, response) {
  const sources = response.sources || [];
  message.innerHTML = `
    <div class="message-label">Asistente</div>
    <div class="markdown-body">${renderMarkdown(response.answer || "No se genero respuesta.")}</div>
    ${renderSources(sources)}
  `;
  scrollChat();
}

function renderAssistantError(message, text) {
  message.innerHTML = `
    <div class="message-label">Asistente</div>
    <div class="markdown-body"><p>${escapeHtml(text)}</p></div>
  `;
  scrollChat();
}

function renderSources(sources) {
  if (!sources.length) return "";
  return `
    <div class="source-list" aria-label="Fuentes utilizadas">
      <strong>Fuentes utilizadas</strong>
      <div>
        ${sources
          .map(
            (source, index) => `
              <a class="source-card" href="/kiwix${source.url}" target="_blank" rel="noreferrer">
                <span>${index + 1}</span>
                <strong>${escapeHtml(source.title)}</strong>
                <small>${escapeHtml(source.excerpt || source.url)}</small>
              </a>
            `
          )
          .join("")}
      </div>
    </div>
  `;
}

function renderMarkdown(markdown) {
  const lines = String(markdown).split(/\r?\n/);
  const html = [];
  let listOpen = false;
  let orderedOpen = false;
  let codeOpen = false;
  let codeLines = [];

  for (let index = 0; index < lines.length; index += 1) {
    const rawLine = lines[index];
    const line = rawLine.trim();

    if (line.startsWith("```")) {
      if (codeOpen) {
        html.push(`<pre><code>${escapeHtml(codeLines.join("\n"))}</code></pre>`);
        codeLines = [];
        codeOpen = false;
      } else {
        closeLists();
        codeOpen = true;
      }
      continue;
    }

    if (codeOpen) {
      codeLines.push(rawLine);
      continue;
    }

    if (!line) {
      closeLists();
      continue;
    }

    if (isTableStart(lines, index)) {
      closeLists();
      const table = collectTable(lines, index);
      html.push(renderTable(table.rows));
      index = table.nextIndex - 1;
      continue;
    }

    const blockMath = line.match(/^\$\$(.+)\$\$$/) || line.match(/^\\\[(.+)\\\]$/);
    if (blockMath) {
      closeLists();
      html.push(`<div class="math-block">${renderMath(blockMath[1])}</div>`);
      continue;
    }

    const heading = line.match(/^(#{1,3})\s+(.+)$/);
    if (heading) {
      closeLists();
      const level = heading[1].length + 2;
      html.push(`<h${level}>${inlineMarkdown(heading[2])}</h${level}>`);
      continue;
    }

    const bullet = line.match(/^[-*]\s+(.+)$/);
    if (bullet) {
      if (orderedOpen) {
        html.push("</ol>");
        orderedOpen = false;
      }
      if (!listOpen) {
        html.push("<ul>");
        listOpen = true;
      }
      html.push(`<li>${inlineMarkdown(bullet[1])}</li>`);
      continue;
    }

    const ordered = line.match(/^\d+\.\s+(.+)$/);
    if (ordered) {
      if (listOpen) {
        html.push("</ul>");
        listOpen = false;
      }
      if (!orderedOpen) {
        html.push("<ol>");
        orderedOpen = true;
      }
      html.push(`<li>${inlineMarkdown(ordered[1])}</li>`);
      continue;
    }

    closeLists();
    html.push(`<p>${inlineMarkdown(line)}</p>`);
  }

  if (codeOpen) html.push(`<pre><code>${escapeHtml(codeLines.join("\n"))}</code></pre>`);
  closeLists();
  return html.join("");

  function closeLists() {
    if (listOpen) {
      html.push("</ul>");
      listOpen = false;
    }
    if (orderedOpen) {
      html.push("</ol>");
      orderedOpen = false;
    }
  }
}

function inlineMarkdown(value) {
  const placeholders = [];
  let text = String(value).replace(/\\\((.+?)\\\)|\$(.+?)\$/g, (_, parenMath, dollarMath) => {
    const token = `@@MATH_${placeholders.length}@@`;
    placeholders.push(renderMath(parenMath || dollarMath));
    return token;
  });

  text = escapeHtml(text)
    .replace(/`([^`]+)`/g, "<code>$1</code>")
    .replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>")
    .replace(/\*([^*]+)\*/g, "<em>$1</em>")
    .replace(/\[([^\]]+)\]\((https?:\/\/[^)]+)\)/g, '<a href="$2" target="_blank" rel="noreferrer">$1</a>');

  placeholders.forEach((math, index) => {
    text = text.replace(`@@MATH_${index}@@`, `<span class="math-inline">${math}</span>`);
  });
  return text;
}

function isTableStart(lines, index) {
  if (index + 1 >= lines.length) return false;
  const current = lines[index].trim();
  const separator = lines[index + 1].trim();
  return current.includes("|") && /^\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)+\|?$/.test(separator);
}

function collectTable(lines, startIndex) {
  const rows = [];
  let index = startIndex;
  while (index < lines.length && lines[index].includes("|") && lines[index].trim()) {
    if (index !== startIndex + 1) {
      rows.push(splitTableRow(lines[index]));
    }
    index += 1;
  }
  return { rows, nextIndex: index };
}

function splitTableRow(row) {
  return row
    .trim()
    .replace(/^\|/, "")
    .replace(/\|$/, "")
    .split("|")
    .map((cell) => cell.trim());
}

function renderTable(rows) {
  if (!rows.length) return "";
  const [head, ...body] = rows;
  return `
    <div class="table-wrap">
      <table>
        <thead><tr>${head.map((cell) => `<th>${inlineMarkdown(cell)}</th>`).join("")}</tr></thead>
        <tbody>${body
          .map((row) => `<tr>${row.map((cell) => `<td>${inlineMarkdown(cell)}</td>`).join("")}</tr>`)
          .join("")}</tbody>
      </table>
    </div>
  `;
}

function renderMath(value) {
  let text = escapeHtml(String(value).trim());
  const symbols = {
    "\\alpha": "α",
    "\\beta": "β",
    "\\gamma": "γ",
    "\\delta": "δ",
    "\\Delta": "Δ",
    "\\lambda": "λ",
    "\\mu": "μ",
    "\\pi": "π",
    "\\sigma": "σ",
    "\\theta": "θ",
    "\\times": "×",
    "\\cdot": "·",
    "\\pm": "±",
    "\\leq": "≤",
    "\\geq": "≥",
    "\\neq": "≠",
    "\\approx": "≈",
    "\\infty": "∞",
    "\\sum": "Σ",
  };

  Object.entries(symbols).forEach(([latex, symbol]) => {
    text = text.replaceAll(latex, symbol);
  });

  text = text.replace(/\\frac\{([^{}]+)\}\{([^{}]+)\}/g, '<span class="frac"><span>$1</span><span>$2</span></span>');
  text = text.replace(/\\sqrt\{([^{}]+)\}/g, "√<span class=\"radicand\">$1</span>");
  text = text.replace(/\^\{([^{}]+)\}/g, "<sup>$1</sup>");
  text = text.replace(/_\{([^{}]+)\}/g, "<sub>$1</sub>");
  text = text.replace(/\^([A-Za-z0-9+\-=]+)/g, "<sup>$1</sup>");
  text = text.replace(/_([A-Za-z0-9+\-=]+)/g, "<sub>$1</sub>");
  text = text.replace(/\\left|\\right/g, "");
  return text;
}

function updateCharCount() {
  elements.charCount.textContent = `${elements.chatInput.value.length}/${elements.chatInput.maxLength}`;
}

function setStatus(element, ready, okText, errorText) {
  element.textContent = ready ? okText : errorText;
  element.classList.toggle("pending", false);
  element.classList.toggle("error", !ready);
}

function setNetworkUrls() {
  const { protocol, hostname, port } = window.location;
  const suffix = port ? `:${port}` : "";
  elements.localUrl.textContent = "http://localhost:8080";
  elements.lanUrl.textContent = hostname && hostname !== "localhost" ? `${protocol}//${hostname}${suffix}` : "http://IP-DEL-EQUIPO:8080";
}

async function request(path, options = {}) {
  const response = await fetch(path, options);
  if (!response.ok) {
    let detail = response.statusText;
    try {
      const body = await response.json();
      detail = body.detail || detail;
    } catch {
      detail = await response.text();
    }
    throw new Error(detail || "Solicitud fallida");
  }
  return response.json();
}

function scrollChat() {
  elements.chatLog.scrollTop = elements.chatLog.scrollHeight;
}

function loadingMarkup(text) {
  return `<div class="empty-state"><strong>${escapeHtml(text)}</strong><span>Un momento...</span></div>`;
}

function emptyMarkup(title, text) {
  return `<div class="empty-state"><strong>${escapeHtml(title)}</strong><span>${escapeHtml(text)}</span></div>`;
}

function placeholderMarkup(title, text) {
  return `<div class="reader-placeholder"><span>${escapeHtml(title)}</span><p>${escapeHtml(text)}</p></div>`;
}

function escapeHtml(value) {
  return String(value)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#039;");
}
