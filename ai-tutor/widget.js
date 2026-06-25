/**
 * AI Tutor Floating Widget JS - Production Version
 * Handles UI and messaging via server-side proxy.
 * Configuration is handled server-side in php/api/ai_proxy.php
 */

(function() {
  const PROXY_URL = 'php/api/ai_proxy.php';
  let chatHistory = [];
  let isWindowOpen = false;

  // 1. Create Widget HTML (Simplified - No Settings UI)
  const widgetHTML = `
    <div class="ai-widget-container" id="ai-widget">
      <button class="ai-widget-trigger" id="ai-trigger" title="Chat with Kakalika AI">
        <span>🎓</span>
      </button>

      <div class="ai-widget-window" id="ai-window">
        <!-- Header -->
        <header class="ai-header">
          <div class="ai-header-info">
            <div class="ai-header-icon">⚡</div>
            <div>
              <h3 class="ai-header-title">Kakalika AI Tutor</h3>
              <div class="ai-header-status">Online</div>
            </div>
          </div>
          <button class="ai-close-btn" id="ai-close">&times;</button>
        </header>

        <!-- Chat Area -->
        <div class="ai-messages" id="ai-messages">
          <div class="ai-msg bot">
            Hello! I'm your AI study companion. Upload a document or ask me anything about your studies!
          </div>
        </div>

        <!-- Typing Indicator -->
        <div style="padding: 0 20px;"><div class="ai-typing" id="ai-typing">Kakalika is thinking...</div></div>

        <!-- Input Area -->
        <div class="ai-input-wrapper">
          <div class="ai-input-actions">
            <button class="ai-action-btn" id="ai-upload-btn">📎 Upload Document</button>
            <button class="ai-action-btn" onclick="aiWidget.send('Generate a summary of my materials.')">📄 Summarize</button>
            <button class="ai-action-btn" onclick="aiWidget.send('Create a quiz for me!')">🎮 Quiz</button>
          </div>
          <div class="ai-input-row">
            <textarea id="ai-user-input" class="ai-textarea" placeholder="Ask anything..." rows="1"></textarea>
            <button class="ai-send-btn" id="ai-send-msg">
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><line x1="22" y1="2" x2="11" y2="13"></line><polygon points="22 2 15 22 11 13 2 9 22 2"></polygon></svg>
            </button>
          </div>
        </div>
        
        <input type="file" id="ai-file-input" hidden accept=".pdf,.docx,.txt,.pptx,.jpg,.png">
      </div>
    </div>
  `;

  document.body.insertAdjacentHTML('beforeend', widgetHTML);

  // 2. Elements
  const els = {
    trigger: document.getElementById('ai-trigger'),
    window: document.getElementById('ai-window'),
    close: document.getElementById('ai-close'),
    messages: document.getElementById('ai-messages'),
    input: document.getElementById('ai-user-input'),
    send: document.getElementById('ai-send-msg'),
    typing: document.getElementById('ai-typing'),
    uploadBtn: document.getElementById('ai-upload-btn'),
    fileInput: document.getElementById('ai-file-input')
  };

  // 3. UI logic
  const toggleWindow = () => {
    isWindowOpen = !isWindowOpen;
    els.window.classList.toggle('open', isWindowOpen);
    els.trigger.classList.toggle('active', isWindowOpen);
    if (isWindowOpen) {
      els.input.focus();
      checkHealth();
    }
  };

  els.trigger.onclick = toggleWindow;
  els.close.onclick = toggleWindow;

  // Check backend health
  const checkHealth = async () => {
    try {
      const r = await fetch(`${PROXY_URL}?action=health`);
      const d = await r.json();
      const statusText = document.querySelector('.ai-header-status');
      if (d.status && d.status !== 'offline') {
        statusText.textContent = 'Online';
        statusText.style.color = '#00e5ff';
      } else {
        statusText.textContent = 'Offline';
        statusText.style.color = '#ff5252';
      }
    } catch {
      document.querySelector('.ai-header-status').textContent = 'Offline';
    }
  };

  // 4. API logic
  const addMsg = (text, type) => {
    const div = document.createElement('div');
    div.className = `ai-msg ${type}`;
    div.innerHTML = formatText(text);
    els.messages.appendChild(div);
    els.messages.scrollTop = els.messages.scrollHeight;
  };

  const formatText = (text) => {
    return text
      .replace(/\*\*(.*?)\*\*/g, '<b>$1</b>')
      .replace(/\*(.*?)\*/g, '<i>$1</i>')
      .replace(/\n/g, '<br>');
  };

  const showTyping = (show, text = 'Kakalika is thinking...') => {
    els.typing.textContent = text;
    els.typing.style.display = show ? 'block' : 'none';
    els.messages.scrollTop = els.messages.scrollHeight;
  };

  const sendMessage = async (text) => {
    const msg = text || els.input.value.trim();
    if (!msg) return;
    if (!text) els.input.value = '';
    
    addMsg(msg, 'user');
    showTyping(true);

    try {
      const r = await fetch(`${PROXY_URL}?action=chat`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ question: msg, history: chatHistory })
      });
      const d = await r.json();
      showTyping(false);
      if (d.answer) {
        addMsg(d.answer, 'bot');
        chatHistory = d.history || chatHistory;
      } else {
        addMsg('⚠️ The AI service is currently unavailable. Please try again later.', 'bot');
      }
    } catch (e) {
      showTyping(false);
      addMsg('⚠️ Connection failed. The AI Brain might be offline.', 'bot');
    }
  };

  const handleUpload = async (e) => {
    const file = e.target.files[0];
    if (!file) return;

    showTyping(true, 'Analyzing document...');
    const fd = new FormData();
    fd.append('file', file);

    try {
      const r = await fetch(`${PROXY_URL}?action=upload`, { method: 'POST', body: fd });
      const d = await r.json();
      showTyping(false);
      if (d.success) {
        addMsg(`✅ Analyzed **${d.filename}**! Ask me anything about it.`, 'bot');
      } else {
        addMsg('❌ Upload failed: ' + (d.error || 'Server error'), 'bot');
      }
    } catch (e) {
      showTyping(false);
      addMsg('❌ Could not connect to the upload service.', 'bot');
    }
    els.fileInput.value = '';
  };

  // 5. Listeners
  els.send.onclick = () => sendMessage();
  els.input.onkeydown = (e) => { if(e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); sendMessage(); } };
  els.uploadBtn.onclick = () => els.fileInput.click();
  els.fileInput.onchange = handleUpload;

  // Export global object
  window.aiWidget = {
    open: () => { if(!isWindowOpen) toggleWindow(); },
    close: () => { if(isWindowOpen) toggleWindow(); },
    send: (txt) => { if(!isWindowOpen) toggleWindow(); sendMessage(txt); }
  };

})();
