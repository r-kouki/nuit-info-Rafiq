// Configuration
const API_BASE_URL = 'http://localhost:8000';

// State
let sessionId = null;
let currentMode = 'qdrant';

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    initializeSession();
    attachEventListeners();
});

async function initializeSession() {
    try {
        const response = await fetch(`${API_BASE_URL}/session/new`);
        const data = await response.json();
        sessionId = data.session_id;
        console.log('Session initialized:', sessionId);
    } catch (error) {
        console.error('Error initializing session:', error);
        showStatus('Erreur de connexion au serveur', 'error');
    }
}

function attachEventListeners() {
    document.getElementById('addKnowledgeBtn').addEventListener('click', addKnowledge);
    document.getElementById('clearKnowledgeBtn').addEventListener('click', clearKnowledge);
    document.getElementById('sendBtn').addEventListener('click', sendMessage);
    document.getElementById('userInput').addEventListener('keypress', (e) => {
        if (e.key === 'Enter') sendMessage();
    });
    document.getElementById('citationsToggle').addEventListener('click', toggleCitations);
}

async function addKnowledge() {
    const text = document.getElementById('knowledgeInput').value.trim();
    if (!text) {
        showStatus('Veuillez entrer du texte', 'error');
        return;
    }

    const btn = document.getElementById('addKnowledgeBtn');
    const btnText = btn.querySelector('.btn-text');
    const loader = btn.querySelector('.loader');

    btn.disabled = true;
    btnText.style.display = 'none';
    loader.style.display = 'block';

    try {
        const response = await fetch(`${API_BASE_URL}/add-knowledge`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ session_id: sessionId, text: text })
        });

        if (!response.ok) throw new Error('Erreur ajout connaissances');

        const data = await response.json();
        showStatus(data.message, 'success');
        updateMode('custom');
    } catch (error) {
        console.error('Error adding knowledge:', error);
        showStatus("Erreur lors de l'ajout", 'error');
    } finally {
        btn.disabled = false;
        btnText.style.display = 'inline';
        loader.style.display = 'none';
    }
}

async function clearKnowledge() {
    if (!sessionId) return;

    try {
        await fetch(`${API_BASE_URL}/session/${sessionId}`, { method: 'DELETE' });
        document.getElementById('knowledgeInput').value = '';
        showStatus('Base réinitialisée', 'success');
        updateMode('qdrant');
        initializeSession();
    } catch (error) {
        console.error('Error clearing knowledge:', error);
        showStatus('Erreur réinitialisation', 'error');
    }
}

async function sendMessage() {
    const input = document.getElementById('userInput');
    const message = input.value.trim();
    if (!message) return;

    addMessageToChat(message, 'user');
    input.value = '';

    const typingId = showTypingIndicator();
    const sendBtn = document.getElementById('sendBtn');
    sendBtn.disabled = true;

    try {
        const response = await fetch(`${API_BASE_URL}/chat`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ session_id: sessionId, message: message })
        });

        if (!response.ok) throw new Error('Erreur envoi message');

        const data = await response.json();
        removeTypingIndicator(typingId);
        addMessageToChat(data.answer, 'bot');
        updateMode(data.mode);

        if (data.sources && data.sources.length > 0) {
            showCitations(data.sources);
        }
    } catch (error) {
        console.error('Error sending message:', error);
        removeTypingIndicator(typingId);
        addMessageToChat('Désolé, erreur. Réessayez.', 'bot');
    } finally {
        sendBtn.disabled = false;
    }
}

function addMessageToChat(content, sender) {
    const messagesContainer = document.getElementById('chatMessages');
    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${sender}-message`;

    const contentDiv = document.createElement('div');
    contentDiv.className = 'message-content';

    messageDiv.appendChild(contentDiv);
    messagesContainer.appendChild(messageDiv);
    messagesContainer.scrollTop = messagesContainer.scrollHeight;

    if (sender === 'bot') {
        formatAndDisplayText(contentDiv, content, messagesContainer);
    } else {
        contentDiv.textContent = content;
        messagesContainer.scrollTop = messagesContainer.scrollHeight;
    }
}

function formatAndDisplayText(element, text, container) {
    // Use marked.js to parse markdown
    if (typeof marked !== 'undefined') {
        marked.setOptions({
            breaks: true,
            gfm: true,
        });

        const html = marked.parse(text);
        element.innerHTML = html;
    } else {
        // Fallback
        element.textContent = text;
    }

    container.scrollTop = container.scrollHeight;
}

function showTypingIndicator() {
    const messagesContainer = document.getElementById('chatMessages');
    const typingDiv = document.createElement('div');
    typingDiv.className = 'message bot-message';
    typingDiv.id = 'typing-indicator';

    const typingContent = document.createElement('div');
    typingContent.className = 'typing-indicator';
    typingContent.innerHTML = '<span></span><span></span><span></span>';

    typingDiv.appendChild(typingContent);
    messagesContainer.appendChild(typingDiv);
    messagesContainer.scrollTop = messagesContainer.scrollHeight;

    return 'typing-indicator';
}

function removeTypingIndicator(id) {
    const indicator = document.getElementById(id);
    if (indicator) indicator.remove();
}

function showStatus(message, type) {
    const statusDiv = document.getElementById('knowledgeStatus');
    statusDiv.textContent = message;
    statusDiv.className = `status-message ${type}`;
    setTimeout(() => {
        statusDiv.className = 'status-message';
    }, 5000);
}

function updateMode(mode) {
    currentMode = mode;
    const modeBadge = document.getElementById('currentMode');
    if (mode === 'custom') {
        modeBadge.textContent = 'Base Personnalisée';
        modeBadge.className = 'mode-badge mode-custom';
    } else {
        modeBadge.textContent = 'Défi National';
        modeBadge.className = 'mode-badge mode-qdrant';
    }
}

function showCitations(sources) {
    const container = document.getElementById('citationsContainer');
    const content = document.getElementById('citationsContent');
    content.innerHTML = '';

    sources.forEach((source, index) => {
        const citationDiv = document.createElement('div');
        citationDiv.className = 'citation';

        const sourceLabel = document.createElement('div');
        sourceLabel.className = 'citation-source';

        let sourceName = `Source ${index + 1}`;
        if (source.metadata && source.metadata.title) {
            sourceName = source.metadata.title;
        } else if (source.source === 'custom') {
            sourceName = 'Base Personnalisée';
        } else {
            sourceName = 'Défi National';
        }

        sourceLabel.textContent = sourceName;

        const sourceContent = document.createElement('div');
        sourceContent.className = 'citation-content';
        sourceContent.textContent = source.content;

        citationDiv.appendChild(sourceLabel);
        citationDiv.appendChild(sourceContent);
        content.appendChild(citationDiv);
    });

    container.style.display = 'block';
}

function toggleCitations() {
    const header = document.getElementById('citationsToggle');
    const content = document.getElementById('citationsContent');
    header.classList.toggle('expanded');
    content.classList.toggle('show');
}
