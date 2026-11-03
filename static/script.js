/**
 * ZORO — Santoryu AI Swordsman & RAG Client Engine
 * Integrates WebSockets, GSAP animations, Markdown parsing, Ember Canvas,
 * and Document Ingestion (PDF & Excel RAG with ChromaDB).
 */

document.addEventListener("DOMContentLoaded", () => {
  // DOM Elements - Chat & System
  const chatStream = document.getElementById("chat-stream");
  const chatTextarea = document.getElementById("chat-textarea");
  const sendBtn = document.getElementById("send-btn");
  const typingIndicator = document.getElementById("typing-indicator");
  const statusDot = document.getElementById("status-dot");
  const statusText = document.getElementById("status-text");
  const statusModel = document.getElementById("status-model");
  const clearChatBtn = document.getElementById("clear-chat-btn");
  const replayIntroBtn = document.getElementById("replay-intro-btn");
  const soundToggleBtn = document.getElementById("sound-toggle-btn");
  const introOverlay = document.getElementById("intro-overlay");
  const introEnterBtn = document.getElementById("intro-enter-btn");
  const screenFlash = document.getElementById("screen-slash-flash");
  const promptChips = document.getElementById("prompt-chips");
  const emberCanvas = document.getElementById("ember-canvas");

  // DOM Elements - RAG Scrolls Drawer
  const scrollsDrawerBtn = document.getElementById("scrolls-drawer-btn");
  const scrollsDrawer = document.getElementById("scrolls-drawer");
  const drawerBackdrop = document.getElementById("drawer-backdrop");
  const closeDrawerBtn = document.getElementById("close-drawer-btn");
  const scrollsCountBadge = document.getElementById("scrolls-count-badge");
  const docCountNum = document.getElementById("doc-count-num");
  const documentsList = document.getElementById("documents-list");
  const emptyDocsState = document.getElementById("empty-docs-state");
  const clearAllDocsBtn = document.getElementById("clear-all-docs-btn");
  const dropZone = document.getElementById("drop-zone");
  const drawerFileInput = document.getElementById("drawer-file-input");
  const fileInputHidden = document.getElementById("file-input-hidden");
  const quickAttachBtn = document.getElementById("quick-attach-btn");
  const uploadProgressBox = document.getElementById("upload-progress-box");
  const progressBladeBar = document.getElementById("progress-blade-bar");
  const uploadStatusMsg = document.getElementById("upload-status-msg");

  // DOM Elements - Lore Dossier Modal
  const zoroDossierModal = document.getElementById("zoro-dossier-modal");
  const dossierBtn = document.getElementById("dossier-btn");
  const brandHeaderTrigger = document.getElementById("brand-header-trigger");
  const closeDossierModalBtn = document.getElementById("close-dossier-modal-btn");

  // DOM Elements - API Key Modal
  const apiKeyModal = document.getElementById("api-key-modal");
  const authKeyBtn = document.getElementById("auth-key-btn");
  const closeKeyModalBtn = document.getElementById("close-key-modal-btn");
  const saveKeyBtn = document.getElementById("save-key-btn");
  const clearSavedKeyBtn = document.getElementById("clear-saved-key-btn");
  const userApiKeyInput = document.getElementById("user-api-key-input");
  const keyValidationFeedback = document.getElementById("key-validation-feedback");

  // Application State
  let socket = null;
  let isGenerating = false;
  let currentZoroBubble = null;
  let currentRawMarkdown = "";
  let currentAvatarRing = null;
  let currentCitations = [];
  let messageHistory = [];
  let soundEnabled = true;
  let audioCtx = null;

  // Configure marked.js options
  if (window.marked) {
    marked.setOptions({
      breaks: true,
      gfm: true,
    });
  }

  /* ==========================================================================
     1. Web Audio API Sword Slash Synthesizer (No external sound files needed!)
     ========================================================================== */

  function getAudioContext() {
    if (!audioCtx) {
      const AudioContextClass = window.AudioContext || window.webkitAudioContext;
      if (AudioContextClass) {
        audioCtx = new AudioContextClass();
      }
    }
    if (audioCtx && audioCtx.state === "suspended") {
      audioCtx.resume();
    }
    return audioCtx;
  }

  function playSwordSlashSound(pitchMultiplier = 1.0) {
    if (!soundEnabled) return;
    try {
      const ctx = getAudioContext();
      if (!ctx) return;

      const duration = 0.22;
      const bufferSize = ctx.sampleRate * duration;
      const buffer = ctx.createBuffer(1, bufferSize, ctx.sampleRate);
      const data = buffer.getChannelData(0);

      // Generate filtered white noise
      for (let i = 0; i < bufferSize; i++) {
        data[i] = Math.random() * 2 - 1;
      }

      const noise = ctx.createBufferSource();
      noise.buffer = buffer;

      // Bandpass filter for metal blade whistle
      const filter = ctx.createBiquadFilter();
      filter.type = "bandpass";
      filter.frequency.setValueAtTime(3200 * pitchMultiplier, ctx.currentTime);
      filter.frequency.exponentialRampToValueAtTime(350, ctx.currentTime + duration);
      filter.Q.setValueAtTime(4.0, ctx.currentTime);

      // Gain envelope for quick sharp attack and decay
      const gain = ctx.createGain();
      gain.gain.setValueAtTime(0.01, ctx.currentTime);
      gain.gain.linearRampToValueAtTime(0.45, ctx.currentTime + 0.03);
      gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + duration);

      noise.connect(filter);
      filter.connect(gain);
      gain.connect(ctx.destination);

      noise.start();
      noise.stop(ctx.currentTime + duration);
    } catch (e) {
      console.warn("Audio synthesis error:", e);
    }
  }

  // Sound toggle button
  if (soundToggleBtn) {
    soundToggleBtn.addEventListener("click", () => {
      soundEnabled = !soundEnabled;
      const slash = document.getElementById("sound-mute-slash");
      const waves = document.getElementById("sound-waves");
      if (slash && waves) {
        slash.style.display = soundEnabled ? "none" : "block";
        waves.style.opacity = soundEnabled ? "1" : "0.2";
      }
      if (soundEnabled) {
        playSwordSlashSound();
      }
    });
  }

  /* ==========================================================================
     2. Floating Green Embers Canvas Background
     ========================================================================== */

  (function initEmberCanvas() {
    if (!emberCanvas) return;
    const ctx = emberCanvas.getContext("2d");
    let width = (emberCanvas.width = window.innerWidth);
    let height = (emberCanvas.height = window.innerHeight);

    window.addEventListener("resize", () => {
      width = emberCanvas.width = window.innerWidth;
      height = emberCanvas.height = window.innerHeight;
    });

    const emberCount = 55;
    const embers = [];
    const colorPalette = [
      "rgba(46, 204, 113, ",
      "rgba(0, 255, 136, ",
      "rgba(30, 143, 78, ",
      "rgba(212, 175, 55, ",
      "rgba(167, 243, 208, ",
    ];

    for (let i = 0; i < emberCount; i++) {
      embers.push({
        x: Math.random() * width,
        y: Math.random() * height,
        radius: Math.random() * 2.2 + 0.6,
        baseAlpha: Math.random() * 0.6 + 0.2,
        speedY: Math.random() * 0.75 + 0.25,
        speedX: (Math.random() - 0.5) * 0.4,
        angle: Math.random() * Math.PI * 2,
        colorBase: colorPalette[Math.floor(Math.random() * colorPalette.length)],
      });
    }

    function animateEmbers() {
      ctx.clearRect(0, 0, width, height);

      for (let i = 0; i < embers.length; i++) {
        const e = embers[i];
        e.y -= e.speedY;
        e.angle += 0.02;
        e.x += Math.sin(e.angle) * 0.35 + e.speedX;

        if (e.y < -10) {
          e.y = height + 10;
          e.x = Math.random() * width;
        }
        if (e.x < -10) e.x = width + 10;
        if (e.x > width + 10) e.x = -10;

        const pulse = Math.sin(e.angle * 2) * 0.2 + 0.8;
        const currentAlpha = e.baseAlpha * pulse;

        // Draw soft glow
        const grad = ctx.createRadialGradient(e.x, e.y, 0, e.x, e.y, e.radius * 3.5);
        grad.addColorStop(0, e.colorBase + currentAlpha + ")");
        grad.addColorStop(1, e.colorBase + "0)");

        ctx.beginPath();
        ctx.arc(e.x, e.y, e.radius * 3.5, 0, Math.PI * 2);
        ctx.fillStyle = grad;
        ctx.fill();

        // Center core
        ctx.beginPath();
        ctx.arc(e.x, e.y, e.radius, 0, Math.PI * 2);
        ctx.fillStyle = "#ffffff";
        ctx.fill();
      }

      requestAnimationFrame(animateEmbers);
    }

    animateEmbers();
  })();

  /* ==========================================================================
     3. GSAP Intro Sword Slash Sequence
     ========================================================================== */

  function triggerIntroAnimation(autoDismiss = false) {
    if (!window.gsap) {
      if (introOverlay) introOverlay.classList.add("hidden");
      return;
    }

    introOverlay.classList.remove("hidden");
    introOverlay.style.opacity = "1";
    introOverlay.style.visibility = "visible";

    const s1 = document.getElementById("intro-slash-1");
    const s2 = document.getElementById("intro-slash-2");
    const s3 = document.getElementById("intro-slash-3");
    const content = document.getElementById("intro-content");

    gsap.set([s1, s2, s3], { scaleX: 0, opacity: 0 });
    gsap.set(content, { opacity: 0, y: 25, scale: 0.95 });

    const tl = gsap.timeline();

    // Slash 1: Diagonal Right-Down Cut
    tl.to(s1, {
      opacity: 1,
      scaleX: 1,
      duration: 0.16,
      ease: "power4.inOut",
      onStart: () => {
        playSwordSlashSound();
        triggerScreenShake(3);
      },
    })
    .to(s1, { opacity: 0, duration: 0.25, ease: "power2.out" })

    // Slash 2: Cross Upward Cut
    .to(s2, {
      opacity: 1,
      scaleX: 1,
      duration: 0.14,
      ease: "power4.inOut",
      onStart: () => {
        playSwordSlashSound(1.2);
        triggerScreenShake(4);
      },
    }, "-=0.08")
    .to(s2, { opacity: 0, duration: 0.25, ease: "power2.out" })

    // Slash 3: Heavy Horizontal Finishing Slash (Oni Giri)
    .to(s3, {
      opacity: 1,
      scaleX: 1,
      duration: 0.18,
      ease: "power4.inOut",
      onStart: () => {
        playSwordSlashSound(0.9);
        triggerScreenShake(6);
        triggerScreenFlash();
      },
    }, "-=0.06")
    .to(s3, { opacity: 0.6, duration: 0.1 })
    .to(s3, { opacity: 0, duration: 0.35 })

    // Reveal Intro Content with green aura surge
    .to(content, {
      opacity: 1,
      y: 0,
      scale: 1,
      duration: 0.7,
      ease: "back.out(1.4)",
    }, "-=0.2");

    if (autoDismiss) {
      tl.to({}, { duration: 1.5 })
        .to(introOverlay, {
          opacity: 0,
          duration: 0.6,
          ease: "power2.inOut",
          onComplete: () => {
            introOverlay.classList.add("hidden");
          },
        });
    }
  }

  function closeIntro() {
    playSwordSlashSound();
    triggerScreenFlash();
    gsap.to(introOverlay, {
      opacity: 0,
      scale: 1.05,
      duration: 0.5,
      ease: "power2.inOut",
      onComplete: () => {
        introOverlay.classList.add("hidden");
        gsap.set(introOverlay, { scale: 1 });
        chatTextarea.focus();
      },
    });
  }

  if (introEnterBtn) {
    introEnterBtn.addEventListener("click", closeIntro);
  }

  if (replayIntroBtn) {
    replayIntroBtn.addEventListener("click", () => {
      triggerIntroAnimation(false);
    });
  }

  // Start intro sequence on load
  triggerIntroAnimation(false);

  /* ==========================================================================
     4. Screen Shake & Screen Flash Feedback Utilities
     ========================================================================== */

  function triggerScreenShake(intensity = 4) {
    if (!window.gsap) return;
    const target = document.querySelector(".app-layout") || document.body;
    gsap.killTweensOf(target);
    gsap.fromTo(
      target,
      { x: -intensity, y: intensity * 0.4 },
      {
        x: intensity,
        y: -intensity * 0.4,
        duration: 0.04,
        repeat: 5,
        yoyo: true,
        ease: "power1.inOut",
        onComplete: () => {
          gsap.set(target, { x: 0, y: 0 });
        },
      }
    );
  }

  function triggerScreenFlash() {
    if (!screenFlash) return;
    screenFlash.classList.add("active");
    setTimeout(() => {
      screenFlash.classList.remove("active");
    }, 120);
  }

  /* ==========================================================================
     5. WebSocket Connection & Lifecycle Management
     ========================================================================== */

  function updateStatus(state, message, modelName) {
    statusDot.className = "status-dot";
    if (state === "online") {
      statusDot.classList.add("online");
      statusText.textContent = "DOJO READY";
    } else if (state === "connecting") {
      statusDot.classList.add("pulse");
      statusText.textContent = "SEEKING OLLAMA...";
    } else {
      statusText.textContent = "OFFLINE";
    }
    if (modelName) {
      statusModel.textContent = modelName;
    }
  }

  function getSavedApiKey() {
    return (localStorage.getItem("zoro_api_key") || "").trim();
  }

  async function authFetch(url, options = {}) {
    const key = getSavedApiKey();
    const headers = new Headers(options.headers || {});
    if (key) {
      headers.set("X-API-Key", key);
    }
    const finalOptions = {
      ...options,
      headers: headers,
    };
    try {
      const res = await fetch(url, finalOptions);
      if (res.status === 401) {
        openKeyModal("Blade blocked (401): Valid passkey required for this action.");
      }
      return res;
    } catch (err) {
      console.warn("authFetch network issue:", err);
      throw err;
    }
  }

  function initWebSocket() {
    const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
    const host = window.location.host;
    const key = getSavedApiKey();
    const wsUrl = key
      ? `${protocol}//${host}/ws?api_key=${encodeURIComponent(key)}`
      : `${protocol}//${host}/ws`;

    updateStatus("connecting");
    socket = new WebSocket(wsUrl);

    socket.onopen = () => {
      console.log("Connected to Zoro WebSocket dojo.");
      updateStatus("online");
      fetchDocuments();
    };

    socket.onmessage = (event) => {
      try {
        const data = jsonParseSafe(event.data);
        handleServerEvent(data);
      } catch (err) {
        console.error("Failed to parse WebSocket message:", err);
      }
    };

    socket.onerror = (err) => {
      console.warn("WebSocket error:", err);
      updateStatus("offline");
    };

    socket.onclose = (event) => {
      console.warn("WebSocket closed. Code:", event.code);
      updateStatus("offline");
      setTimeout(initWebSocket, 3000);
    };
  }

  function reconnectWebSocket() {
    if (socket) {
      try {
        socket.onclose = null; // avoid double trigger
        socket.close();
      } catch (e) {}
    }
    initWebSocket();
  }

  function jsonParseSafe(str) {
    try {
      return JSON.parse(str);
    } catch {
      return {};
    }
  }

  /* ==========================================================================
     6. Server Event Dispatcher & Token Streaming
     ========================================================================== */

  function handleServerEvent(data) {
    const { type, content, full_text, message, model_name, citations, total_documents } = data;

    switch (type) {
      case "welcome":
        if (model_name) statusModel.textContent = model_name;
        if (total_documents !== undefined) updateScrollsCountBadge(total_documents);
        updateStatus("online");
        break;

      case "start":
        hideTypingIndicator();
        currentRawMarkdown = "";
        currentCitations = citations || [];
        currentZoroBubble = createZoroMessageBubble();
        if (currentZoroBubble) {
          const avatar = currentZoroBubble.parentElement.querySelector(".zoro-avatar");
          if (avatar) {
            avatar.classList.add("streaming-aura");
            currentAvatarRing = avatar;
          }
        }
        break;

      case "chunk":
        if (currentZoroBubble && content) {
          currentRawMarkdown += content;
          renderMarkdownContent(currentZoroBubble, currentRawMarkdown);
          scrollToBottom();
        }
        break;

      case "done":
        if (currentAvatarRing) {
          currentAvatarRing.classList.remove("streaming-aura");
          currentAvatarRing = null;
        }
        if (currentZoroBubble) {
          renderMarkdownContent(currentZoroBubble, full_text || currentRawMarkdown);
          enhanceCodeBlocks(currentZoroBubble);
          renderCitations(currentZoroBubble.parentElement, citations || currentCitations);
          messageHistory.push({
            role: "assistant",
            content: full_text || currentRawMarkdown,
          });
        }
        isGenerating = false;
        hideTypingIndicator();
        scrollToBottom();
        break;

      case "error":
        hideTypingIndicator();
        if (currentAvatarRing) {
          currentAvatarRing.classList.remove("streaming-aura");
          currentAvatarRing = null;
        }
        if (data.code === "AUTH_REQUIRED") {
          openKeyModal("A valid API key is required to access Zoro's dojo.");
        }
        appendErrorMessage(message || "A clash interrupted the reply.");
        isGenerating = false;
        break;

      case "cleared":
        messageHistory = [];
        console.log("Chat history cleared on server.");
        break;

      case "pong":
        break;

      default:
        console.log("Unhandled event:", data);
    }
  }

  /* ==========================================================================
     7. Message Bubble Creation & Entrance Animations
     ========================================================================== */

  function appendUserMessage(text) {
    const timeStr = getCurrentTime();
    const row = document.createElement("div");
    row.className = "message-row user-row";

    row.innerHTML = `
      <div class="avatar-wrap">
        <div class="user-avatar" title="Crewmate">
          <svg class="user-avatar-svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"></path>
            <circle cx="12" cy="7" r="4"></circle>
          </svg>
        </div>
        <span class="avatar-label">CREW</span>
      </div>
      <div class="bubble user-bubble">
        <div class="bubble-header">
          <span class="speaker-name">CREWMATE</span>
          <span class="timestamp">${timeStr}</span>
        </div>
        <div class="bubble-content">
          <p>${escapeHtml(text)}</p>
        </div>
      </div>
    `;

    chatStream.appendChild(row);
    scrollToBottom();

    if (window.gsap) {
      gsap.fromTo(
        row,
        { x: 45, opacity: 0 },
        { x: 0, opacity: 1, duration: 0.35, ease: "power2.out" }
      );
    }

    messageHistory.push({ role: "user", content: text });
  }

  function createZoroMessageBubble() {
    const timeStr = getCurrentTime();
    const row = document.createElement("div");
    row.className = "message-row zoro-row";

    row.innerHTML = `
      <div class="avatar-wrap">
        <div class="zoro-avatar">
          <svg viewBox="0 0 64 64" fill="none" xmlns="http://www.w3.org/2000/svg" class="avatar-svg">
            <circle cx="32" cy="32" r="30" fill="#0d1f14" stroke="#1e8f4e" stroke-width="2" />
            <path d="M12 28 C12 18, 22 10, 32 10 C42 10, 52 18, 52 28 C52 30, 48 33, 32 33 C16 33, 12 30, 12 28 Z" fill="#134e2b" stroke="#2ecc71" stroke-width="1.2" />
            <path d="M10 28 L54 28" stroke="#0b0f0c" stroke-width="2" />
            <path d="M16 28 C16 45, 24 54, 32 54 C40 54, 48 45, 48 28 Z" fill="#c49a75" />
            <line x1="38" y1="29" x2="43" y2="41" stroke="#5a221b" stroke-width="1.8" stroke-linecap="round" />
            <path d="M22 34 L28 33" stroke="#1a202c" stroke-width="2" stroke-linecap="round" />
            <path d="M19 30 L29 32" stroke="#0e3a1f" stroke-width="2.5" stroke-linecap="round" />
            <path d="M35 32 L45 30" stroke="#0e3a1f" stroke-width="2.5" stroke-linecap="round" />
            <line x1="26" y1="46" x2="36" y2="46" stroke="#2d1d19" stroke-width="2" stroke-linecap="round" />
            <g class="zoro-earrings">
              <path d="M49 39 L49 46" stroke="#d4af37" stroke-width="1.8" stroke-linecap="round" />
              <circle cx="49" cy="46" r="1.5" fill="#f1c40f" />
              <path d="M51 38 L51 45" stroke="#d4af37" stroke-width="1.8" stroke-linecap="round" />
              <circle cx="51" cy="45" r="1.5" fill="#f1c40f" />
              <path d="M53 37 L53 44" stroke="#d4af37" stroke-width="1.8" stroke-linecap="round" />
              <circle cx="53" cy="44" r="1.5" fill="#f1c40f" />
            </g>
          </svg>
          <div class="avatar-aura-ring"></div>
        </div>
        <span class="avatar-label">ZORO</span>
      </div>
      <div class="bubble zoro-bubble slash-reveal-enter">
        <div class="bubble-header">
          <span class="speaker-name">RORONOA ZORO</span>
          <span class="timestamp">${timeStr}</span>
        </div>
        <div class="bubble-content markdown-body">
          <p><span class="cursor-blink">&#9608;</span></p>
        </div>
        <div class="bubble-slash-accent" aria-hidden="true"></div>
      </div>
    `;

    chatStream.appendChild(row);
    scrollToBottom();

    return row.querySelector(".bubble-content");
  }

  function renderCitations(bubbleElement, citations) {
    if (!citations || citations.length === 0) return;
    const bubble = bubbleElement.querySelector(".bubble");
    if (!bubble) return;

    // Check if citations box already rendered
    if (bubble.querySelector(".citations-box")) return;

    const box = document.createElement("div");
    box.className = "citations-box";
    box.innerHTML = `<span class="citations-label">📜 SCROLL SOURCES:</span>`;

    // De-duplicate labels
    const seen = new Set();
    citations.forEach((c) => {
      const label = c.label || "Document";
      if (!seen.has(label)) {
        seen.add(label);
        const pill = document.createElement("span");
        pill.className = "citation-pill";
        pill.textContent = label;
        pill.title = "Retrieved from ChromaDB vector search";
        box.appendChild(pill);
      }
    });

    bubble.appendChild(box);
  }

  function appendErrorMessage(errorText) {
    const timeStr = getCurrentTime();
    const row = document.createElement("div");
    row.className = "message-row zoro-row";

    row.innerHTML = `
      <div class="avatar-wrap">
        <div class="zoro-avatar">
          <svg viewBox="0 0 64 64" fill="none" class="avatar-svg">
            <circle cx="32" cy="32" r="30" fill="#2d1414" stroke="#e74c3c" stroke-width="2" />
            <path d="M20 20 L44 44M44 20 L20 44" stroke="#e74c3c" stroke-width="3" stroke-linecap="round" />
          </svg>
        </div>
        <span class="avatar-label">ALERT</span>
      </div>
      <div class="bubble zoro-bubble" style="border-left-color: #e74c3c; border-color: rgba(231, 76, 60, 0.45);">
        <div class="bubble-header">
          <span class="speaker-name" style="color: #ff6b6b;">BLADE DEFLECTED</span>
          <span class="timestamp">${timeStr}</span>
        </div>
        <div class="bubble-content" style="color: #ffcdd2;">
          <p>${escapeHtml(errorText)}</p>
        </div>
      </div>
    `;

    chatStream.appendChild(row);
    scrollToBottom();
  }

  /* ==========================================================================
     8. Markdown Rendering & Code Block Enhancements
     ========================================================================== */

  function renderMarkdownContent(container, markdownText) {
    if (!container) return;
    if (window.marked) {
      try {
        container.innerHTML = marked.parse(markdownText);
      } catch (e) {
        container.innerText = markdownText;
      }
    } else {
      container.innerText = markdownText;
    }
  }

  function enhanceCodeBlocks(container) {
    if (!container) return;
    const preBlocks = container.querySelectorAll("pre");

    preBlocks.forEach((pre) => {
      if (pre.parentElement.classList.contains("code-block-wrapper")) return;

      const code = pre.querySelector("code");
      const codeText = code ? code.innerText : pre.innerText;

      let lang = "CODE";
      if (code && code.className) {
        const match = code.className.match(/language-(\w+)/);
        if (match) lang = match[1].toUpperCase();
      }

      const wrapper = document.createElement("div");
      wrapper.className = "code-block-wrapper";

      const header = document.createElement("div");
      header.className = "code-header-bar";
      header.innerHTML = `
        <span class="code-lang-label">${lang}</span>
        <button class="copy-code-btn" type="button">COPY</button>
      `;

      pre.parentNode.insertBefore(wrapper, pre);
      wrapper.appendChild(header);
      wrapper.appendChild(pre);

      const copyBtn = header.querySelector(".copy-code-btn");
      copyBtn.addEventListener("click", async () => {
        try {
          await navigator.clipboard.writeText(codeText);
          copyBtn.textContent = "COPIED!";
          copyBtn.style.color = "var(--zoro-laser)";
          setTimeout(() => {
            copyBtn.textContent = "COPY";
            copyBtn.style.color = "";
          }, 2000);
        } catch {
          copyBtn.textContent = "FAILED";
        }
      });
    });
  }

  /* ==========================================================================
     9. Typing Indicator Controls
     ========================================================================== */

  function showTypingIndicator() {
    if (!typingIndicator) return;
    typingIndicator.style.display = "flex";
    chatStream.appendChild(typingIndicator);
    scrollToBottom();
  }

  function hideTypingIndicator() {
    if (!typingIndicator) return;
    typingIndicator.style.display = "none";
  }

  /* ==========================================================================
     10. Sending Messages & Slash Triggers
     ========================================================================== */

  function sendMessage() {
    if (isGenerating) return;
    const text = chatTextarea.value.trim();
    if (!text) return;

    if (!socket || socket.readyState !== WebSocket.OPEN) {
      appendErrorMessage("Not connected to Zoro's dojo. Checking connection...");
      return;
    }

    playSwordSlashSound();
    triggerScreenFlash();
    triggerScreenShake(3);

    appendUserMessage(text);

    chatTextarea.value = "";
    adjustTextareaHeight();

    showTypingIndicator();
    isGenerating = true;

    const payload = {
      type: "message",
      content: text,
      history: messageHistory.slice(-10),
    };
    socket.send(JSON.stringify(payload));
  }

  if (sendBtn) {
    sendBtn.addEventListener("click", sendMessage);
  }

  chatTextarea.addEventListener("input", adjustTextareaHeight);
  chatTextarea.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  });

  function adjustTextareaHeight() {
    chatTextarea.style.height = "auto";
    const nextHeight = Math.min(chatTextarea.scrollHeight, 140);
    chatTextarea.style.height = `${nextHeight}px`;
  }

  /* ==========================================================================
     11. Prompt Starter Chips
     ========================================================================== */

  if (promptChips) {
    promptChips.addEventListener("click", (e) => {
      const chip = e.target.closest(".chip-btn");
      if (!chip) return;
      const prompt = chip.getAttribute("data-prompt");
      if (prompt) {
        chatTextarea.value = prompt;
        adjustTextareaHeight();
        chatTextarea.focus();
        sendMessage();
      }
    });
  }

  /* ==========================================================================
     12. Sheathe / Clear Conversation History
     ========================================================================== */

  if (clearChatBtn) {
    clearChatBtn.addEventListener("click", () => {
      playSwordSlashSound();
      triggerScreenShake(2);

      messageHistory = [];
      chatStream.innerHTML = "";

      const welcomeRow = document.createElement("div");
      welcomeRow.className = "message-row zoro-row";
      welcomeRow.innerHTML = `
        <div class="avatar-wrap">
          <div class="zoro-avatar">
            <svg viewBox="0 0 64 64" fill="none" class="avatar-svg">
              <circle cx="32" cy="32" r="30" fill="#0d1f14" stroke="#1e8f4e" stroke-width="2" />
              <path d="M12 28 C12 18, 22 10, 32 10 C42 10, 52 18, 52 28 C52 30, 48 33, 32 33 C16 33, 12 30, 12 28 Z" fill="#134e2b" stroke="#2ecc71" stroke-width="1.2" />
              <path d="M10 28 L54 28" stroke="#0b0f0c" stroke-width="2" />
              <path d="M16 28 C16 45, 24 54, 32 54 C40 54, 48 45, 48 28 Z" fill="#c49a75" />
              <line x1="38" y1="29" x2="43" y2="41" stroke="#5a221b" stroke-width="1.8" stroke-linecap="round" />
              <path d="M22 34 L28 33" stroke="#1a202c" stroke-width="2" stroke-linecap="round" />
              <path d="M19 30 L29 32" stroke="#0e3a1f" stroke-width="2.5" stroke-linecap="round" />
              <path d="M35 32 L45 30" stroke="#0e3a1f" stroke-width="2.5" stroke-linecap="round" />
              <line x1="26" y1="46" x2="36" y2="46" stroke="#2d1d19" stroke-width="2" stroke-linecap="round" />
              <g class="zoro-earrings">
                <path d="M49 39 L49 46" stroke="#d4af37" stroke-width="1.8" stroke-linecap="round" />
                <circle cx="49" cy="46" r="1.5" fill="#f1c40f" />
                <path d="M51 38 L51 45" stroke="#d4af37" stroke-width="1.8" stroke-linecap="round" />
                <circle cx="51" cy="45" r="1.5" fill="#f1c40f" />
                <path d="M53 37 L53 44" stroke="#d4af37" stroke-width="1.8" stroke-linecap="round" />
                <circle cx="53" cy="44" r="1.5" fill="#f1c40f" />
              </g>
            </svg>
            <div class="avatar-aura-ring"></div>
          </div>
          <span class="avatar-label">ZORO</span>
        </div>
        <div class="bubble zoro-bubble">
          <div class="bubble-header">
            <span class="speaker-name">RORONOA ZORO</span>
            <span class="timestamp">${getCurrentTime()}</span>
          </div>
          <div class="bubble-content markdown-body">
            <p>Blades sheathed. Slate wiped clean.</p>
            <p>Whenever you're ready to test your mettle or cut through another problem, draw your blade.</p>
          </div>
          <div class="bubble-slash-accent" aria-hidden="true"></div>
        </div>
      `;
      chatStream.appendChild(welcomeRow);

      if (socket && socket.readyState === WebSocket.OPEN) {
        socket.send(JSON.stringify({ type: "clear" }));
      }
    });
  }

  /* ==========================================================================
     13. RAG Scrolls Drawer & Document Management
     ========================================================================== */

  function toggleScrollsDrawer(open) {
    if (open) {
      scrollsDrawer.classList.add("open");
      drawerBackdrop.classList.add("active");
      fetchDocuments();
    } else {
      scrollsDrawer.classList.remove("open");
      drawerBackdrop.classList.remove("active");
    }
  }

  if (scrollsDrawerBtn) {
    scrollsDrawerBtn.addEventListener("click", () => toggleScrollsDrawer(true));
  }

  if (closeDrawerBtn) {
    closeDrawerBtn.addEventListener("click", () => toggleScrollsDrawer(false));
  }

  if (drawerBackdrop) {
    drawerBackdrop.addEventListener("click", () => toggleScrollsDrawer(false));
  }

  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && scrollsDrawer.classList.contains("open")) {
      toggleScrollsDrawer(false);
    }
  });

  // Quick attach button trigger file dialog
  if (quickAttachBtn && fileInputHidden) {
    quickAttachBtn.addEventListener("click", () => {
      fileInputHidden.click();
    });

    fileInputHidden.addEventListener("change", (e) => {
      if (e.target.files && e.target.files.length > 0) {
        toggleScrollsDrawer(true);
        handleFileUpload(e.target.files[0]);
        fileInputHidden.value = "";
      }
    });
  }

  // Drawer Drop Zone & File Browsing
  if (dropZone && drawerFileInput) {
    dropZone.addEventListener("click", (e) => {
      if (e.target.closest(".upload-progress-box")) return;
      drawerFileInput.click();
    });

    drawerFileInput.addEventListener("change", (e) => {
      if (e.target.files && e.target.files.length > 0) {
        handleFileUpload(e.target.files[0]);
        drawerFileInput.value = "";
      }
    });

    dropZone.addEventListener("dragover", (e) => {
      e.preventDefault();
      dropZone.classList.add("dragover");
    });

    dropZone.addEventListener("dragleave", () => {
      dropZone.classList.remove("dragover");
    });

    dropZone.addEventListener("drop", (e) => {
      e.preventDefault();
      dropZone.classList.remove("dragover");
      if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
        handleFileUpload(e.dataTransfer.files[0]);
      }
    });
  }

  async function handleFileUpload(file) {
    if (!file) return;

    // Validate type
    const validExtensions = [".pdf", ".xlsx", ".xls", ".csv"];
    const fileExt = "." + file.name.split(".").pop().toLowerCase();
    if (!validExtensions.includes(fileExt)) {
      alert(`Blade deflected: '${fileExt}' is not supported. Upload PDF, Excel, or CSV scrolls.`);
      return;
    }

    // Show Progress Bar
    uploadProgressBox.style.display = "block";
    progressBladeBar.style.width = "25%";
    uploadStatusMsg.textContent = `Reading ${file.name}...`;

    const formData = new FormData();
    formData.append("file", file);

    try {
      progressBladeBar.style.width = "55%";
      uploadStatusMsg.textContent = `Embedding ${file.name} with nomic-embed-text into ChromaDB...`;

      const response = await authFetch("/api/documents/upload", {
        method: "POST",
        body: formData,
      });

      const result = await response.json();

      if (!response.ok) {
        throw new Error(result.detail || "Upload clash failed.");
      }

      progressBladeBar.style.width = "100%";
      uploadStatusMsg.textContent = `Scroll stowed! ${result.chunks_added} chunks indexed.`;
      playSwordSlashSound();
      triggerScreenShake(3);

      setTimeout(() => {
        uploadProgressBox.style.display = "none";
        progressBladeBar.style.width = "0%";
        fetchDocuments();
      }, 1500);

    } catch (err) {
      console.error("Upload error:", err);
      uploadStatusMsg.textContent = `Error: ${err.message}`;
      progressBladeBar.style.background = "#e74c3c";
      setTimeout(() => {
        uploadProgressBox.style.display = "none";
        progressBladeBar.style.width = "0%";
        progressBladeBar.style.background = "";
      }, 3500);
    }
  }

  async function fetchDocuments() {
    try {
      const res = await authFetch("/api/documents");
      if (!res.ok) return;
      const data = await res.json();
      renderDocumentsList(data.documents || []);
      updateScrollsCountBadge(data.total_documents || 0);
    } catch (err) {
      console.warn("Could not fetch documents:", err);
    }
  }

  function updateScrollsCountBadge(count) {
    if (scrollsCountBadge) scrollsCountBadge.textContent = count;
    if (docCountNum) docCountNum.textContent = count;
  }

  function renderDocumentsList(docs) {
    documentsList.innerHTML = "";

    if (!docs || docs.length === 0) {
      if (emptyDocsState) documentsList.appendChild(emptyDocsState);
      return;
    }

    docs.forEach((doc) => {
      const card = document.createElement("div");
      card.className = "doc-card";

      let icon = "📄";
      const sType = (doc.source_type || "").toLowerCase();
      if (sType === "pdf") icon = "📕";
      else if (sType === "excel") icon = "📊";

      const sizeStr = formatBytes(doc.file_size_bytes || 0);

      card.innerHTML = `
        <div class="doc-left">
          <span class="doc-type-icon">${icon}</span>
          <div class="doc-info">
            <div class="doc-name" title="${escapeHtml(doc.file_name)}">${escapeHtml(doc.file_name)}</div>
            <div class="doc-meta">
              <span class="doc-chunks-pill">${doc.chunk_count} chunks</span>
              <span>&bull;</span>
              <span>${sizeStr}</span>
            </div>
          </div>
        </div>
        <button class="doc-delete-btn" title="Slash / Delete scroll" data-filename="${escapeHtml(doc.file_name)}">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="width: 16px; height: 16px;">
            <polyline points="3 6 5 6 21 6"></polyline>
            <path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"></path>
          </svg>
        </button>
      `;

      const deleteBtn = card.querySelector(".doc-delete-btn");
      deleteBtn.addEventListener("click", () => {
        deleteDocument(doc.file_name);
      });

      documentsList.appendChild(card);
    });
  }

  async function deleteDocument(fileName) {
    if (!confirm(`Slash and remove scroll '${fileName}' from memory?`)) return;
    try {
      playSwordSlashSound();
      triggerScreenShake(2);
      const res = await authFetch(`/api/documents/${encodeURIComponent(fileName)}`, {
        method: "DELETE",
      });
      if (res.ok) {
        fetchDocuments();
      }
    } catch (err) {
      console.error("Delete document error:", err);
    }
  }

  // Clear / Burn All Documents
  if (clearAllDocsBtn) {
    clearAllDocsBtn.addEventListener("click", async () => {
      if (!confirm("Are you sure you want to BURN ALL scrolls in the ship archives?")) return;
      try {
        playSwordSlashSound(0.7);
        triggerScreenShake(5);
        triggerScreenFlash();
        const res = await authFetch("/api/documents", { method: "DELETE" });
        if (res.ok) {
          fetchDocuments();
        }
      } catch (err) {
        console.error("Burn all documents error:", err);
      }
    });
  }

  /* ==========================================================================
     13. Zoro Lore Dossier & API Key Security Modals
     ========================================================================== */

  function openDossierModal() {
    if (!zoroDossierModal) return;
    zoroDossierModal.style.display = "flex";
    playSwordSlashSound(1.2);
    if (window.gsap) {
      gsap.fromTo(
        zoroDossierModal.querySelector(".dossier-card"),
        { scale: 0.9, opacity: 0, y: 20 },
        { scale: 1, opacity: 1, y: 0, duration: 0.3, ease: "power2.out" }
      );
    }
  }

  function closeDossierModal() {
    if (!zoroDossierModal) return;
    if (window.gsap) {
      gsap.to(zoroDossierModal.querySelector(".dossier-card"), {
        scale: 0.92,
        opacity: 0,
        y: 15,
        duration: 0.2,
        ease: "power2.in",
        onComplete: () => {
          zoroDossierModal.style.display = "none";
        },
      });
    } else {
      zoroDossierModal.style.display = "none";
    }
  }

  if (dossierBtn) {
    dossierBtn.addEventListener("click", openDossierModal);
  }

  if (brandHeaderTrigger) {
    brandHeaderTrigger.addEventListener("click", openDossierModal);
  }

  if (closeDossierModalBtn) {
    closeDossierModalBtn.addEventListener("click", closeDossierModal);
  }

  if (zoroDossierModal) {
    zoroDossierModal.addEventListener("click", (e) => {
      if (e.target === zoroDossierModal) {
        closeDossierModal();
      }
    });
  }

  // API Key Passkey Modal Handling
  function openKeyModal(noticeText = "") {
    if (!apiKeyModal) return;
    const saved = getSavedApiKey();
    if (userApiKeyInput) {
      userApiKeyInput.value = saved;
    }
    if (keyValidationFeedback) {
      if (noticeText) {
        keyValidationFeedback.style.display = "block";
        keyValidationFeedback.className = "key-feedback error";
        keyValidationFeedback.textContent = noticeText;
      } else {
        keyValidationFeedback.style.display = "none";
      }
    }
    apiKeyModal.style.display = "flex";
    playSwordSlashSound(1.0);
    if (window.gsap) {
      gsap.fromTo(
        apiKeyModal.querySelector(".modal-card"),
        { scale: 0.9, opacity: 0, y: 20 },
        { scale: 1, opacity: 1, y: 0, duration: 0.3, ease: "power2.out" }
      );
    }
    setTimeout(() => {
      if (userApiKeyInput) userApiKeyInput.focus();
    }, 120);
  }

  function closeKeyModal() {
    if (!apiKeyModal) return;
    if (window.gsap) {
      gsap.to(apiKeyModal.querySelector(".modal-card"), {
        scale: 0.92,
        opacity: 0,
        y: 15,
        duration: 0.2,
        ease: "power2.in",
        onComplete: () => {
          apiKeyModal.style.display = "none";
        },
      });
    } else {
      apiKeyModal.style.display = "none";
    }
  }

  if (authKeyBtn) {
    authKeyBtn.addEventListener("click", () => openKeyModal());
  }

  if (closeKeyModalBtn) {
    closeKeyModalBtn.addEventListener("click", closeKeyModal);
  }

  if (apiKeyModal) {
    apiKeyModal.addEventListener("click", (e) => {
      if (e.target === apiKeyModal) {
        closeKeyModal();
      }
    });
  }

  if (saveKeyBtn) {
    saveKeyBtn.addEventListener("click", async () => {
      const val = (userApiKeyInput ? userApiKeyInput.value : "").trim();
      try {
        const testRes = await fetch("/api/auth/verify", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ api_key: val }),
        });
        const resData = await testRes.json();
        if (resData.valid) {
          if (val) {
            localStorage.setItem("zoro_api_key", val);
          } else {
            localStorage.removeItem("zoro_api_key");
          }
          if (keyValidationFeedback) {
            keyValidationFeedback.style.display = "block";
            keyValidationFeedback.className = "key-feedback success";
            keyValidationFeedback.textContent = resData.message || "Passkey saved!";
          }
          playSwordSlashSound(1.4);
          triggerScreenFlash();
          setTimeout(() => {
            closeKeyModal();
            reconnectWebSocket();
            fetchDocuments();
          }, 700);
        } else {
          if (keyValidationFeedback) {
            keyValidationFeedback.style.display = "block";
            keyValidationFeedback.className = "key-feedback error";
            keyValidationFeedback.textContent = resData.message || "Invalid passkey!";
          }
          triggerScreenShake(4);
        }
      } catch (err) {
        if (keyValidationFeedback) {
          keyValidationFeedback.style.display = "block";
          keyValidationFeedback.className = "key-feedback error";
          keyValidationFeedback.textContent = "Could not verify passkey with server.";
        }
      }
    });
  }

  if (clearSavedKeyBtn) {
    clearSavedKeyBtn.addEventListener("click", () => {
      localStorage.removeItem("zoro_api_key");
      if (userApiKeyInput) userApiKeyInput.value = "";
      if (keyValidationFeedback) {
        keyValidationFeedback.style.display = "block";
        keyValidationFeedback.className = "key-feedback info";
        keyValidationFeedback.textContent = "Passkey cleared from this browser.";
      }
      playSwordSlashSound(0.8);
      setTimeout(() => {
        closeKeyModal();
        reconnectWebSocket();
        fetchDocuments();
      }, 500);
    });
  }

  // Keyboard shortcut: Escape to close modals
  window.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      if (zoroDossierModal && zoroDossierModal.style.display !== "none") {
        closeDossierModal();
      }
      if (apiKeyModal && apiKeyModal.style.display !== "none") {
        closeKeyModal();
      }
      if (scrollsDrawer && scrollsDrawer.classList.contains("open")) {
        closeScrollsDrawer();
      }
    }
  });

  function formatBytes(bytes) {
    if (!bytes || bytes === 0) return "0 B";
    const k = 1024;
    const sizes = ["B", "KB", "MB", "GB"];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(1)) + " " + sizes[i];
  }

  /* ==========================================================================
     14. Helper Functions
     ========================================================================== */

  function scrollToBottom() {
    chatStream.scrollTop = chatStream.scrollHeight;
  }

  function getCurrentTime() {
    const d = new Date();
    return d.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
  }

  function escapeHtml(text) {
    const div = document.createElement("div");
    div.textContent = text;
    return div.innerHTML;
  }

  // Initialize
  initWebSocket();
});
