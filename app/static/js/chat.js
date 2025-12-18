/**
 * مدیریت چت بات پزشکی
 */

class ChatManager {
    constructor() {
        this.messages = [];
        this.sessionId = this.generateSessionId();
        this.isTyping = false;
        this.typingIndicator = null;
        this.init();
    }
    
    generateSessionId() {
        return 'chat_' + Date.now() + '_' + Math.random().toString(36).substr(2, 9);
    }
    
    init() {
        this.setupEventListeners();
        this.loadWelcomeMessage();
        this.loadChatHistory();
    }
    
    setupEventListeners() {
        // Send button
        const sendBtn = document.getElementById('sendBtn');
        if (sendBtn) {
            sendBtn.addEventListener('click', () => this.sendMessage());
        }
        
        // Enter key in textarea
        const chatInput = document.getElementById('chatInput');
        if (chatInput) {
            chatInput.addEventListener('keypress', (e) => {
                if (e.key === 'Enter' && !e.shiftKey) {
                    e.preventDefault();
                    this.sendMessage();
                }
            });
            
            // Auto-resize
            chatInput.addEventListener('input', function() {
                this.style.height = 'auto';
                this.style.height = (this.scrollHeight) + 'px';
            });
        }
        
        // Clear chat button
        const clearBtn = document.getElementById('clearChatBtn');
        if (clearBtn) {
            clearBtn.addEventListener('click', () => this.clearChat());
        }
        
        // Suggestion buttons
        document.addEventListener('click', (e) => {
            if (e.target.classList.contains('suggestion-btn')) {
                this.useSuggestion(e.target.textContent);
            }
        });
    }
    
    loadWelcomeMessage() {
        const welcomeMessage = {
            role: 'assistant',
            content: 'سلام! من دکتر سایمکس هستم، دستیار پزشکی هوش مصنوعی شما. چگونه می‌توانم کمکتان کنم؟',
            timestamp: new Date().toISOString()
        };
        
        this.addMessage(welcomeMessage, false);
    }
    
    async loadChatHistory() {
        try {
            // Load from localStorage
            const savedChat = localStorage.getItem(`chat_${this.sessionId}`);
            if (savedChat) {
                const history = JSON.parse(savedChat);
                history.forEach(msg => {
                    this.addMessage(msg, false, true);
                });
            }
            
            // Load from server if user is logged in
            if (window.AppState && window.AppState.user) {
                // TODO: Implement server-side chat history loading
            }
        } catch (error) {
            console.error('Error loading chat history:', error);
        }
    }
    
    saveChatHistory() {
        try {
            localStorage.setItem(`chat_${this.sessionId}`, JSON.stringify(this.messages));
        } catch (error) {
            console.error('Error saving chat history:', error);
        }
    }
    
    async sendMessage() {
        const chatInput = document.getElementById('chatInput');
        if (!chatInput || !chatInput.value.trim()) return;
        
        const message = chatInput.value.trim();
        chatInput.value = '';
        chatInput.style.height = 'auto';
        
        // Add user message
        this.addMessage({
            role: 'user',
            content: message,
            timestamp: new Date().toISOString()
        }, true);
        
        // Show typing indicator
        this.showTypingIndicator();
        
        try {
            // Send to server
            const response = await this.sendToServer(message);
            
            // Remove typing indicator
            this.hideTypingIndicator();
            
            if (response.success) {
                // Add AI response
                this.addMessage({
                    role: 'assistant',
                    content: response.response,
                    timestamp: response.timestamp || new Date().toISOString()
                }, false);
            } else {
                this.showError('خطا در دریافت پاسخ از سرور.');
            }
        } catch (error) {
            this.hideTypingIndicator();
            this.showError('خطا در ارتباط با سرور.');
            console.error('Chat error:', error);
        }
    }
    
    async sendToServer(message) {
        const response = await fetch('/api/chat', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                message: message,
                session_id: this.sessionId,
                user_id: window.AppState?.user?.id || null
            })
        });
        
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        
        return await response.json();
    }
    
    addMessage(message, scroll = true, skipSave = false) {
        this.messages.push(message);
        
        // Display message
        this.displayMessage(message);
        
        // Save to history
        if (!skipSave) {
            this.saveChatHistory();
        }
        
        // Scroll to bottom
        if (scroll) {
            this.scrollToBottom();
        }
    }
    
    displayMessage(message) {
        const chatMessages = document.getElementById('chatMessages');
        if (!chatMessages) return;
        
        const messageDiv = document.createElement('div');
        messageDiv.className = `message message-${message.role}`;
        
        const timeString = this.formatTime(message.timestamp);
        
        messageDiv.innerHTML = `
            <div class="message-content">${this.formatMessageContent(message.content)}</div>
            <div class="message-time">${timeString}</div>
        `;
        
        chatMessages.appendChild(messageDiv);
    }
    
    formatMessageContent(content) {
        // Convert line breaks
        content = content.replace(/\n/g, '<br>');
        
        // Format links
        content = content.replace(
            /(https?:\/\/[^\s]+)/g,
            '<a href="$1" target="_blank" rel="noopener noreferrer">$1</a>'
        );
        
        // Format bullet points
        content = content.replace(/•\s*(.+)/g, '• $1<br>');
        
        return content;
    }
    
    formatTime(timestamp) {
        const date = new Date(timestamp);
        return date.toLocaleTimeString('fa-IR', {
            hour: '2-digit',
            minute: '2-digit'
        });
    }
    
    showTypingIndicator() {
        this.isTyping = true;
        
        const chatMessages = document.getElementById('chatMessages');
        if (!chatMessages) return;
        
        this.typingIndicator = document.createElement('div');
        this.typingIndicator.className = 'message message-ai typing-indicator';
        this.typingIndicator.innerHTML = `
            <div class="typing-dots">
                <span></span>
                <span></span>
                <span></span>
            </div>
            <div class="message-time">هم اکنون</div>
        `;
        
        chatMessages.appendChild(this.typingIndicator);
        this.scrollToBottom();
    }
    
    hideTypingIndicator() {
        this.isTyping = false;
        
        if (this.typingIndicator && this.typingIndicator.parentElement) {
            this.typingIndicator.remove();
            this.typingIndicator = null;
        }
    }
    
    scrollToBottom() {
        const chatMessages = document.getElementById('chatMessages');
        if (chatMessages) {
            chatMessages.scrollTop = chatMessages.scrollHeight;
        }
    }
    
    useSuggestion(suggestion) {
        const chatInput = document.getElementById('chatInput');
        if (chatInput) {
            chatInput.value = suggestion;
            chatInput.focus();
            chatInput.style.height = 'auto';
            chatInput.style.height = (chatInput.scrollHeight) + 'px';
        }
    }
    
    clearChat() {
        if (!confirm('آیا مطمئن هستید که می‌خواهید کل مکالمه پاک شود؟')) {
            return;
        }
        
        this.messages = [];
        
        // Clear display
        const chatMessages = document.getElementById('chatMessages');
        if (chatMessages) {
            chatMessages.innerHTML = '';
        }
        
        // Clear localStorage
        localStorage.removeItem(`chat_${this.sessionId}`);
        
        // Start new session
        this.sessionId = this.generateSessionId();
        
        // Show welcome message again
        this.loadWelcomeMessage();
        
        // Show confirmation
        if (window.showToast) {
            window.showToast('مکالمه پاک شد.', 'success');
        }
    }
    
    showError(message) {
        this.addMessage({
            role: 'assistant',
            content: `⚠️ ${message}`,
            timestamp: new Date().toISOString()
        }, true);
        
        if (window.showToast) {
            window.showToast(message, 'error');
        }
    }
    
    getConversationSummary() {
        if (this.messages.length === 0) {
            return 'مکالمه خالی';
        }
        
        // Find first user message
        const firstUserMessage = this.messages.find(msg => msg.role === 'user');
        if (firstUserMessage) {
            return firstUserMessage.content.substring(0, 50) + '...';
        }
        
        return 'مکالمه بدون پیام کاربر';
    }
    
    exportConversation() {
        const conversation = {
            sessionId: this.sessionId,
            timestamp: new Date().toISOString(),
            messages: this.messages,
            summary: this.getConversationSummary()
        };
        
        // Create JSON file
        const dataStr = JSON.stringify(conversation, null, 2);
        const dataUri = 'data:application/json;charset=utf-8,'+ encodeURIComponent(dataStr);
        
        // Create download link
        const exportFileDefaultName = `chat_${this.sessionId}.json`;
        const linkElement = document.createElement('a');
        linkElement.setAttribute('href', dataUri);
        linkElement.setAttribute('download', exportFileDefaultName);
        linkElement.click();
        
        if (window.showToast) {
            window.showToast('مکالمه با موفقیت ذخیره شد.', 'success');
        }
    }
    
    loadSuggestionButtons(suggestions) {
        const suggestionsContainer = document.getElementById('chatSuggestions');
        if (!suggestionsContainer) return;
        
        suggestionsContainer.innerHTML = suggestions
            .map(suggestion => `
                <button class="suggestion-btn">
                    ${suggestion}
                </button>
            `)
            .join('');
    }
}

// Initialize chat manager when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    window.chatManager = new ChatManager();
});

// Export for global access
window.ChatManager = ChatManager;