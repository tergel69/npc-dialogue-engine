/* ── Infinite NPC Dialogue Engine — Web Client ──────────── */

const API = window.location.origin;

// ── State ──────────────────────────────────────────────────
let npcs = [];
let activeNpcId = null;
let conversations = {}; // npcId -> [{role, text, meta}]
let gossipLog = [];
let infoOpen = false;
let sending = false;

// ── NPC Avatar helpers ─────────────────────────────────────
const AVATARS = {
  innkeeper: { emoji: "🍺", bg: "#3a2820" },
  blacksmith: { emoji: "⚒️", bg: "#2a2020" },
  herbalist: { emoji: "🌿", bg: "#1a2a20" },
  mage: { emoji: "✨", bg: "#201a2a" },
  guard: { emoji: "🛡️", bg: "#1a2030" },
  captain: { emoji: "🛡️", bg: "#1a2030" },
  merchant: { emoji: "💰", bg: "#2a2a1a" },
  thief: { emoji: "🗡️", bg: "#2a1a20" },
  priest: { emoji: "🙏", bg: "#2a2a30" },
  farmer: { emoji: "🌾", bg: "#2a3020" },
  default: { emoji: "👤", bg: "#1e2230" },
};

function getAvatar(npc) {
  const occ = (npc.occupation || "").toLowerCase();
  for (const [key, val] of Object.entries(AVATARS)) {
    if (key !== "default" && occ.includes(key)) return val;
  }
  return AVATARS.default;
}

const MOOD_COLORS = {
  happy: "var(--mood-happy)",
  sad: "var(--mood-sad)",
  angry: "var(--mood-angry)",
  neutral: "var(--mood-neutral)",
  excited: "var(--mood-excited)",
  fearful: "var(--mood-fearful)",
  suspicious: "var(--mood-suspicious)",
  friendly: "var(--mood-friendly)",
};

const MOOD_EMOJI = {
  happy: "😊",
  sad: "😢",
  angry: "😠",
  neutral: "😐",
  excited: "🤩",
  fearful: "😨",
  suspicious: "🤨",
  friendly: "😄",
};

// ── API Calls ──────────────────────────────────────────────
async function api(path, opts = {}) {
  const url = `${API}${path}`;
  const res = await fetch(url, {
    headers: { "Content-Type": "application/json", ...opts.headers },
    ...opts,
  });
  if (!res.ok) {
    const err = await res.text();
    throw new Error(`API ${res.status}: ${err}`);
  }
  return res.json();
}

async function fetchNPCs() {
  npcs = await api("/api/npcs");
  renderNPCList();
  document.getElementById("npc-count").textContent = `${npcs.length} NPCs`;
}

async function fetchHealth() {
  const h = await api("/api/health");
  const badge = document.getElementById("llm-status");
  badge.textContent = "Free · No API Keys";
  badge.className = "status-badge active";
}

async function fetchGossipLog() {
  gossipLog = await api("/api/dialogue/gossip/log?limit=20");
  renderGossipFeed();
}

async function sendMessage(npcId, playerMessage, playerName) {
  return api("/api/dialogue", {
    method: "POST",
    body: JSON.stringify({
      npc_id: npcId,
      player_message: playerMessage,
      player_name: playerName,
    }),
  });
}

async function triggerGossip() {
  const event = await api("/api/dialogue/gossip", { method: "POST" });
  gossipLog.push(event);
  renderGossipFeed();
  return event;
}

async function createNPC(data) {
  const npc = await api("/api/npcs", {
    method: "POST",
    body: JSON.stringify(data),
  });
  npcs.push(npc);
  renderNPCList();
  document.getElementById("npc-count").textContent = `${npcs.length} NPCs`;
  return npc;
}

async function fetchNPCMemories(npcId) {
  return api(`/api/npcs/${npcId}/memories?limit=10`);
}

// ── Rendering ──────────────────────────────────────────────
function renderNPCList() {
  const list = document.getElementById("npc-list");
  list.innerHTML = npcs
    .map((npc) => {
      const av = getAvatar(npc);
      const isActive = npc.id === activeNpcId;
      const moodColor = MOOD_COLORS[npc.mood] || MOOD_COLORS.neutral;
      const moodEmoji = MOOD_EMOJI[npc.mood] || "😐";
      return `
      <div class="npc-card ${isActive ? "active" : ""}" data-id="${npc.id}">
        <div class="npc-avatar" style="background:${av.bg}">${av.emoji}</div>
        <div class="npc-card-info">
          <div class="npc-card-name">${esc(npc.name)}</div>
          <div class="npc-card-role">${esc(npc.occupation)}</div>
        </div>
        <span class="npc-card-mood" style="color:${moodColor}">${moodEmoji} ${npc.mood}</span>
      </div>`;
    })
    .join("");

  list.querySelectorAll(".npc-card").forEach((card) => {
    card.addEventListener("click", () => selectNPC(card.dataset.id));
  });
}

function selectNPC(npcId) {
  activeNpcId = npcId;
  const npc = npcs.find((n) => n.id === npcId);
  if (!npc) return;

  document.getElementById("no-npc-selected").classList.add("hidden");
  document.getElementById("dialogue-container").classList.remove("hidden");

  const av = getAvatar(npc);
  document.getElementById("active-npc-avatar").textContent = av.emoji;
  document.getElementById("active-npc-avatar").style.background = av.bg;
  document.getElementById("active-npc-name").textContent = npc.name;
  document.getElementById("active-npc-occupation").textContent = npc.occupation;

  const moodBadge = document.getElementById("active-npc-mood");
  moodBadge.textContent = `${MOOD_EMOJI[npc.mood] || "😐"} ${npc.mood}`;
  moodBadge.style.color = MOOD_COLORS[npc.mood] || MOOD_COLORS.neutral;

  document.getElementById("active-npc-location").textContent = `📍 ${npc.location || "Unknown"}`;

  renderMessages();
  renderNPCList();
  document.getElementById("player-message").focus();
}

function renderMessages() {
  const container = document.getElementById("dialogue-messages");
  const msgs = conversations[activeNpcId] || [];
  if (msgs.length === 0) {
    const npc = npcs.find((n) => n.id === activeNpcId);
    container.innerHTML = `
      <div class="message system">
        You approach <strong>${esc(npc?.name || "the NPC")}</strong> at ${esc(npc?.location || "their location")}...
      </div>`;
    return;
  }
  container.innerHTML = msgs
    .map((m) => {
      if (m.role === "system") {
        return `<div class="message system">${esc(m.text)}</div>`;
      }
      const isPlayer = m.role === "player";
      return `
      <div class="message ${isPlayer ? "player" : "npc"}">
        <div class="msg-name">${esc(m.name)}</div>
        <div class="msg-text">${esc(m.text)}</div>
        ${m.meta ? `<div class="msg-meta">${esc(m.meta)}</div>` : ""}
      </div>`;
    })
    .join("");
  container.scrollTop = container.scrollHeight;
}

function renderGossipFeed() {
  const feed = document.getElementById("gossip-feed");
  if (gossipLog.length === 0) {
    feed.innerHTML = '<p class="gossip-empty">No gossip yet. NPCs will start chatting soon...</p>';
    return;
  }
  feed.innerHTML = gossipLog
    .slice()
    .reverse()
    .map(
      (g) => `
    <div class="gossip-item">
      <div class="gossip-actors">${esc(g.source_npc_name)} → ${esc(g.target_npc_name)}</div>
      <div>${esc(g.content)}</div>
      ${g.opinion_formed ? `<div style="color:var(--text-dim);font-style:italic;margin-top:2px">${esc(g.target_npc_name)} thinks: "${esc(g.opinion_formed)}"</div>` : ""}
    </div>`
    )
    .join("");
}

function renderInfoPanel(npc, memories) {
  const content = document.getElementById("info-content");
  const p = npc.personality;

  const traitBar = (name, val) => `
    <div class="trait-bar">
      <span class="trait-name">${name}</span>
      <div class="trait-fill"><div class="trait-fill-inner" style="width:${val * 100}%"></div></div>
      <span style="font-family:var(--font-mono);font-size:0.75rem;width:28px;text-align:right">${val.toFixed(2)}</span>
    </div>`;

  let relHtml = "<p style='color:var(--text-dim);font-size:0.82rem'>No relationships yet.</p>";
  if (Object.keys(npc.relationships).length > 0) {
    relHtml = Object.entries(npc.relationships)
      .map(([entity, score]) => {
        const cls = score >= 0 ? "positive" : "negative";
        return `<div class="relationship-item"><span>${esc(entity)}</span><span class="rel-score ${cls}">${score >= 0 ? "+" : ""}${score.toFixed(2)}</span></div>`;
      })
      .join("");
  }

  let opinionsHtml = "<p style='color:var(--text-dim);font-size:0.82rem'>No opinions formed yet.</p>";
  if (Object.keys(npc.opinions).length > 0) {
    opinionsHtml =
      "<ul>" +
      Object.entries(npc.opinions)
        .map(([e, o]) => `<li><strong>${esc(e)}</strong>: ${esc(o)}</li>`)
        .join("") +
      "</ul>";
  }

  let memHtml = "<p style='color:var(--text-dim);font-size:0.82rem'>No memories yet.</p>";
  if (memories.length > 0) {
    memHtml = memories
      .map(
        (m) => `
      <div class="memory-item">
        <div class="memory-type">${esc(m.memory_type)}</div>
        <div>${esc(m.content)}</div>
      </div>`
      )
      .join("");
  }

  content.innerHTML = `
    <div class="info-section">
      <h4>Backstory</h4>
      <p>${esc(npc.backstory || "Unknown history.")}</p>
    </div>
    <div class="info-section">
      <h4>Personality</h4>
      ${traitBar("Openness", p.openness)}
      ${traitBar("Conscientiousness", p.conscientiousness)}
      ${traitBar("Extraversion", p.extraversion)}
      ${traitBar("Agreeableness", p.agreeableness)}
      ${traitBar("Neuroticism", p.neuroticism)}
    </div>
    <div class="info-section">
      <h4>Quirks</h4>
      ${npc.quirks.length ? "<ul>" + npc.quirks.map((q) => `<li>${esc(q)}</li>`).join("") + "</ul>" : "<p style='color:var(--text-dim);font-size:0.82rem'>None noted.</p>"}
    </div>
    <div class="info-section">
      <h4>Relationships</h4>
      ${relHtml}
    </div>
    <div class="info-section">
      <h4>Opinions</h4>
      ${opinionsHtml}
    </div>
    <div class="info-section">
      <h4>Recent Memories</h4>
      ${memHtml}
    </div>
  `;
}

// ── Event Handlers ─────────────────────────────────────────
async function handleSend() {
  if (sending || !activeNpcId) return;
  const input = document.getElementById("player-message");
  const playerName = document.getElementById("player-name").value.trim() || "Player";
  const message = input.value.trim();
  if (!message) return;

  if (!conversations[activeNpcId]) conversations[activeNpcId] = [];
  conversations[activeNpcId].push({ role: "player", name: playerName, text: message });
  input.value = "";
  renderMessages();

  sending = true;
  document.getElementById("btn-send").disabled = true;

  // Show typing indicator
  const container = document.getElementById("dialogue-messages");
  const typing = document.createElement("div");
  typing.className = "typing-indicator";
  const npc = npcs.find((n) => n.id === activeNpcId);
  typing.textContent = `${npc?.name || "NPC"} is thinking...`;
  container.appendChild(typing);
  container.scrollTop = container.scrollHeight;

  try {
    const response = await sendMessage(activeNpcId, message, playerName);

    typing.remove();

    let meta = "";
    if (response.mood_change) meta += `Mood → ${response.mood_change}`;
    if (response.relationship_change !== 0) {
      meta += `${meta ? " | " : ""}Relationship ${response.relationship_change >= 0 ? "+" : ""}${response.relationship_change.toFixed(2)}`;
    }

    conversations[activeNpcId].push({
      role: "npc",
      name: response.npc_name,
      text: response.message,
      meta: meta || null,
    });
    renderMessages();

    // Refresh NPC data to pick up mood / relationship changes
    await fetchNPCs();
    if (activeNpcId) selectNPC(activeNpcId);
  } catch (err) {
    typing.remove();
    conversations[activeNpcId].push({ role: "system", text: `Error: ${err.message}` });
    renderMessages();
  } finally {
    sending = false;
    document.getElementById("btn-send").disabled = false;
  }
}

async function handleDetailsClick() {
  if (!activeNpcId) return;
  const layout = document.querySelector(".main-layout");
  if (infoOpen) {
    layout.classList.remove("info-open");
    infoOpen = false;
    return;
  }
  const npc = npcs.find((n) => n.id === activeNpcId);
  if (!npc) return;
  const memories = await fetchNPCMemories(activeNpcId);
  renderInfoPanel(npc, memories);
  layout.classList.add("info-open");
  infoOpen = true;
}

function handleCreateModal(show) {
  document.getElementById("create-npc-modal").classList.toggle("hidden", !show);
}

async function handleCreateSubmit(e) {
  e.preventDefault();
  const form = e.target;
  const fd = new FormData(form);
  const data = {
    name: fd.get("name"),
    occupation: fd.get("occupation") || "",
    backstory: fd.get("backstory") || "",
    speech_style: fd.get("speech_style") || "",
    location: fd.get("location") || "",
    quirks: (fd.get("quirks") || "")
      .split(",")
      .map((s) => s.trim())
      .filter(Boolean),
    personality: {
      openness: parseInt(fd.get("openness")) / 100,
      conscientiousness: parseInt(fd.get("conscientiousness")) / 100,
      extraversion: parseInt(fd.get("extraversion")) / 100,
      agreeableness: parseInt(fd.get("agreeableness")) / 100,
      neuroticism: parseInt(fd.get("neuroticism")) / 100,
    },
  };
  await createNPC(data);
  form.reset();
  handleCreateModal(false);
}

async function handleTriggerGossip() {
  const btn = document.getElementById("btn-trigger-gossip");
  btn.disabled = true;
  btn.textContent = "Gossiping...";
  try {
    await triggerGossip();
    // Refresh NPC data to get updated opinions
    await fetchNPCs();
  } catch (err) {
    console.error("Gossip error:", err);
  } finally {
    btn.disabled = false;
    btn.textContent = "Trigger Gossip";
  }
}

// ── Utility ────────────────────────────────────────────────
function esc(str) {
  if (!str) return "";
  const d = document.createElement("div");
  d.textContent = str;
  return d.innerHTML;
}

// ── Range slider live values ───────────────────────────────
document.querySelectorAll('input[type="range"]').forEach((slider) => {
  const valSpan = slider.nextElementSibling;
  slider.addEventListener("input", () => {
    valSpan.textContent = (parseInt(slider.value) / 100).toFixed(1);
  });
});

// ── Wire up events ─────────────────────────────────────────
document.getElementById("btn-send").addEventListener("click", handleSend);
document.getElementById("player-message").addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.shiftKey) {
    e.preventDefault();
    handleSend();
  }
});
document.getElementById("btn-npc-details").addEventListener("click", handleDetailsClick);
document.getElementById("btn-close-info").addEventListener("click", () => {
  document.querySelector(".main-layout").classList.remove("info-open");
  infoOpen = false;
});
document.getElementById("btn-create-npc").addEventListener("click", () => handleCreateModal(true));
document.getElementById("btn-cancel-create").addEventListener("click", () => handleCreateModal(false));
document.querySelector(".modal-backdrop")?.addEventListener("click", () => handleCreateModal(false));
document.getElementById("create-npc-form").addEventListener("submit", handleCreateSubmit);
document.getElementById("btn-trigger-gossip").addEventListener("click", handleTriggerGossip);

// ── Polling ────────────────────────────────────────────────
setInterval(async () => {
  await fetchGossipLog();
  await fetchNPCs();
  // Re-select active NPC to refresh mood display
  if (activeNpcId) {
    const npc = npcs.find((n) => n.id === activeNpcId);
    if (npc) {
      const moodBadge = document.getElementById("active-npc-mood");
      moodBadge.textContent = `${MOOD_EMOJI[npc.mood] || "😐"} ${npc.mood}`;
      moodBadge.style.color = MOOD_COLORS[npc.mood] || MOOD_COLORS.neutral;
    }
  }
}, 15000);

// ── Init ───────────────────────────────────────────────────
(async () => {
  try {
    await fetchHealth();
    await fetchNPCs();
    await fetchGossipLog();
  } catch (err) {
    console.error("Init error:", err);
  }
})();
