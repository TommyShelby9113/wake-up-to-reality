/**
 * فایل اصلی JavaScript برای SI-Medical-AI
 */

// Configuration
const CONFIG = {
    apiBaseUrl: '',
    uploadMaxSize: 20 * 1024 * 1024, // 20MB
    allowedExtensions: ['.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.webp'],
    sessionTimeout: 30 * 60 * 1000, // 30 minutes
    debounceDelay: 300,
    throttleDelay: 1000
};

// State Management
const AppState = {
    user: null,
    sessionId: generateSessionId(),
    currentImage: null,
    chatHistory: [],
    predictions: [],
    isLoading: false,
    isOnline: navigator.onLine
};

// Utility Functions
function generateSessionId() {
    return 'session_' + Date.now() + '_' + Math.random().toString(36).substr(2, 9);
}

function debounce(func, wait) {
    let timeout;
    return function executedFunction(...args) {
        const later = () => {
            clearTimeout(timeout);
            func(...args);
        };
        clearTimeout(timeout);
        timeout = setTimeout(later, wait);
    };
}

function throttle(func, limit) {
    let inThrottle;
    return function(...args) {
        if (!inThrottle) {
            func.apply(this, args);
            inThrottle = true;
            setTimeout(() => inThrottle = false, limit);
        }
    };
}

function formatBytes(bytes, decimals = 2) {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const dm = decimals < 0 ? 0 : decimals;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(dm)) + ' ' + sizes[i];
}

function formatDate(date, format = 'fa-IR') {
    const d = new Date(date);
    return new Intl.DateTimeFormat(format, {
        year: 'numeric',
        month: 'long',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit'
    }).format(d);
}

function showToast(message, type = 'info', duration = 5000) {
    const toast = document.createElement('div');
    toast.className = `toast toast-${type}`;
    toast.innerHTML = `
        <div class="toast-content">
            <i class="toast-icon ${getToastIcon(type)}"></i>
            <span class="toast-message">${message}</span>
        </div>
        <button class="toast-close" onclick="this.parentElement.remove()">
            <i class="fas fa-times"></i>
        </button>
    `;
    
    document.getElementById('toast-container').appendChild(toast);
    
    setTimeout(() => {
        if (toast.parentElement) {
            toast.remove();
        }
    }, duration);
    
    return toast;
}

function getToastIcon(type) {
    const icons = {
        success: 'fas fa-check-circle',
        error: 'fas fa-exclamation-circle',
        warning: 'fas fa-exclamation-triangle',
        info: 'fas fa-info-circle'
    };
    return icons[type] || icons.info;
}

function validateFile(file) {
    // Check file size
    if (file.size > CONFIG.uploadMaxSize) {
        return {
            valid: false,
            message: `حجم فایل باید کمتر از ${formatBytes(CONFIG.uploadMaxSize)} باشد.`
        };
    }
    
    // Check file extension
    const extension = '.' + file.name.split('.').pop().toLowerCase();
    if (!CONFIG.allowedExtensions.includes(extension)) {
        return {
            valid: false,
            message: `فرمت فایل مجاز نیست. فرمت‌های مجاز: ${CONFIG.allowedExtensions.join(', ')}`
        };
    }
    
    // Check if it's an image
    if (!file.type.startsWith('image/')) {
        return {
            valid: false,
            message: 'فایل باید تصویر باشد.'
        };
    }
    
    return { valid: true, message: 'فایل معتبر است.' };
}

// API Functions
async function apiRequest(endpoint, options = {}) {
    const url = CONFIG.apiBaseUrl + endpoint;
    const defaultOptions = {
        headers: {
            'Content-Type': 'application/json',
            'Accept': 'application/json'
        },
        credentials: 'include'
    };
    
    const requestOptions = {
        ...defaultOptions,
        ...options,
        headers: {
            ...defaultOptions.headers,
            ...options.headers
        }
    };
    
    try {
        AppState.isLoading = true;
        updateLoadingState();
        
        const response = await fetch(url, requestOptions);
        
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        
        const data = await response.json();
        
        if (!data.success && data.error) {
            throw new Error(data.error);
        }
        
        return data;
        
    } catch (error) {
        console.error('API Error:', error);
        showToast(`خطا در ارتباط با سرور: ${error.message}`, 'error');
        throw error;
    } finally {
        AppState.isLoading = false;
        updateLoadingState();
    }
}

async function predictImage(imageFile) {
    const formData = new FormData();
    formData.append('image', imageFile);
    
    try {
        const response = await apiRequest('/api/analyze/predict', {
            method: 'POST',
            body: formData
        });
        
        return response;
    } catch (error) {
        console.error('Prediction error:', error);
        throw error;
    }
}

async function sendChatMessage(message, sessionId = null) {
    try {
        const response = await apiRequest('/api/chat/send', {
            method: 'POST',
            body: JSON.stringify({
                message: message,
                session_id: sessionId || AppState.sessionId
            })
        });
        
        return response;
    } catch (error) {
        console.error('Chat error:', error);
        throw error;
    }
}

async function getUserProfile() {
    try {
        const response = await apiRequest('/api/auth/me');
        if (response.success) {
            AppState.user = response.user;
            updateUserUI();
        }
        return response;
    } catch (error) {
        console.error('Profile error:', error);
        return null;
    }
}

async function login(username, password) {
    try {
        const response = await apiRequest('/api/auth/login', {
            method: 'POST',
            body: JSON.stringify({ username, password })
        });
        
        if (response.success) {
            AppState.user = response.user;
            showToast('ورود موفقیت‌آمیز بود!', 'success');
            updateUserUI();
            window.location.href = '/dashboard';
        }
        
        return response;
    } catch (error) {
        console.error('Login error:', error);
        throw error;
    }
}

async function register(userData) {
    try {
        const response = await apiRequest('/api/auth/register', {
            method: 'POST',
            body: JSON.stringify(userData)
        });
        
        if (response.success) {
            showToast('ثبت‌نام موفقیت‌آمیز بود!', 'success');
            return response;
        }
        
        return response;
    } catch (error) {
        console.error('Register error:', error);
        throw error;
    }
}

async function logout() {
    try {
        await apiRequest('/api/auth/logout', {
            method: 'POST'
        });
        
        AppState.user = null;
        showToast('با موفقیت خارج شدید.', 'success');
        updateUserUI();
        window.location.href = '/';
        
    } catch (error) {
        console.error('Logout error:', error);
        throw error;
    }
}

// UI Update Functions
function updateLoadingState() {
    const loaders = document.querySelectorAll('.loader');
    const buttons = document.querySelectorAll('button[type="submit"]');
    
    if (AppState.isLoading) {
        loaders.forEach(loader => loader.style.display = 'block');
        buttons.forEach(button => {
            button.disabled = true;
            button.innerHTML = '<i class="fas fa-spinner fa-spin"></i> در حال پردازش...';
        });
    } else {
        loaders.forEach(loader => loader.style.display = 'none');
        buttons.forEach(button => {
            button.disabled = false;
            button.innerHTML = button.getAttribute('data-original-text') || button.textContent;
        });
    }
}

function updateUserUI() {
    const authElements = document.querySelectorAll('[data-auth]');
    const userElements = document.querySelectorAll('[data-user]');
    const guestElements = document.querySelectorAll('[data-guest]');
    
    if (AppState.user) {
        // User is logged in
        authElements.forEach(el => {
            const action = el.getAttribute('data-auth');
            if (action === 'show') el.style.display = 'block';
            if (action === 'hide') el.style.display = 'none';
        });
        
        userElements.forEach(el => {
            const field = el.getAttribute('data-user');
            if (field && AppState.user[field]) {
                el.textContent = AppState.user[field];
            }
        });
        
        guestElements.forEach(el => {
            el.style.display = 'none';
        });
    } else {
        // User is not logged in
        authElements.forEach(el => {
            const action = el.getAttribute('data-auth');
            if (action === 'show') el.style.display = 'none';
            if (action === 'hide') el.style.display = 'block';
        });
        
        userElements.forEach(el => {
            el.style.display = 'none';
        });
        
        guestElements.forEach(el => {
            el.style.display = 'block';
        });
    }
}

function displayPredictionResults(results) {
    const resultsSection = document.getElementById('resultsSection');
    if (!resultsSection) return;
    
    const { prediction, recommendations, image_url, timestamp } = results;
    
    // Update diagnosis
    const diagnosisEl = document.getElementById('resultDiagnosis');
    if (diagnosisEl) {
        diagnosisEl.textContent = prediction.diagnosis;
        diagnosisEl.className = `result-value ${prediction.diagnosis === 'مشکوک به سرطان پوست' ? 'text-danger' : 'text-success'}`;
    }
    
    // Update confidence
    const confidenceEl = document.getElementById('resultConfidence');
    if (confidenceEl) {
        confidenceEl.textContent = `${prediction.confidence}%`;
    }
    
    // Update confidence bar
    const confidenceBar = document.getElementById('confidenceBar');
    if (confidenceBar) {
        confidenceBar.style.width = `${prediction.confidence}%`;
    }
    
    // Update risk level
    const riskEl = document.getElementById('resultRisk');
    if (riskEl) {
        riskEl.textContent = prediction.risk_level;
        riskEl.className = `result-value ${
            prediction.risk_level === 'بالا' ? 'text-danger' :
            prediction.risk_level === 'متوسط' ? 'text-warning' : 'text-success'
        }`;
    }
    
    // Update recommendations
    const recommendationsList = document.getElementById('recommendationsList');
    if (recommendationsList && recommendations) {
        recommendationsList.innerHTML = recommendations
            .map(rec => `<li>${rec}</li>`)
            .join('');
    }
    
    // Update timestamp
    const timeEl = document.getElementById('resultTime');
    if (timeEl && timestamp) {
        timeEl.textContent = formatDate(timestamp);
    }
    
    // Show results section
    resultsSection.style.display = 'block';
    
    // Scroll to results
    resultsSection.scrollIntoView({ behavior: 'smooth', block: 'start' });
    
    // Add to history
    addToPredictionHistory({
        ...prediction,
        image_url,
        timestamp,
        recommendations
    });
}

function addToPredictionHistory(prediction) {
    AppState.predictions.unshift(prediction);
    
    // Keep only last 10 predictions
    if (AppState.predictions.length > 10) {
        AppState.predictions = AppState.predictions.slice(0, 10);
    }
    
    updatePredictionHistoryUI();
}

function updatePredictionHistoryUI() {
    const historyContainer = document.getElementById('predictionHistory');
    if (!historyContainer) return;
    
    if (AppState.predictions.length === 0) {
        historyContainer.innerHTML = '<p class="text-muted">هیچ پیش‌بینی‌ای ثبت نشده است.</p>';
        return;
    }
    
    const historyHTML = AppState.predictions
        .map((pred, index) => `
            <div class="history-item card mb-3">
                <div class="card-body">
                    <div class="d-flex justify-content-between align-items-start">
                        <div>
                            <h6 class="mb-1">${pred.diagnosis}</h6>
                            <small class="text-muted">${formatDate(pred.timestamp)}</small>
                        </div>
                        <span class="badge ${
                            pred.diagnosis === 'مشکوک به سرطان پوست' ? 'bg-danger' : 'bg-success'
                        }">
                            ${pred.confidence}%
                        </span>
                    </div>
                    <div class="mt-2">
                        <small class="text-muted">سطح خطر: ${pred.risk_level}</small>
                    </div>
                </div>
            </div>
        `)
        .join('');
    
    historyContainer.innerHTML = historyHTML;
}

function displayChatMessage(message, isUser = false) {
    const chatMessages = document.getElementById('chatMessages');
    if (!chatMessages) return;
    
    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${isUser ? 'message-user' : 'message-ai'}`;
    messageDiv.innerHTML = `
        <div class="message-content">${message}</div>
        <div class="message-time">${formatDate(new Date(), 'fa-IR')}</div>
    `;
    
    chatMessages.appendChild(messageDiv);
    chatMessages.scrollTop = chatMessages.scrollHeight;
    
    // Add to history
    AppState.chatHistory.push({
        role: isUser ? 'user' : 'assistant',
        content: message,
        timestamp: new Date().toISOString()
    });
}

// Event Handlers
function handleImageUpload(event) {
    const file = event.target.files[0];
    if (!file) return;
    
    const validation = validateFile(file);
    if (!validation.valid) {
        showToast(validation.message, 'error');
        return;
    }
    
    // Preview image
    const reader = new FileReader();
    reader.onload = function(e) {
        const preview = document.getElementById('previewImage');
        const previewContainer = document.getElementById('imagePreview');
        
        if (preview) {
            preview.src = e.target.result;
            previewContainer.style.display = 'block';
        }
        
        // Enable analyze button
        const analyzeBtn = document.getElementById('analyzeBtn');
        if (analyzeBtn) {
            analyzeBtn.disabled = false;
            analyzeBtn.innerHTML = '<i class="fas fa-play-circle"></i> شروع آنالیز';
        }
        
        // Store current image
        AppState.currentImage = file;
    };
    
    reader.readAsDataURL(file);
}

async function handleAnalyzeClick() {
    if (!AppState.currentImage) {
        showToast('لطفاً ابتدا تصویری انتخاب کنید.', 'warning');
        return;
    }
    
    try {
        const analyzeBtn = document.getElementById('analyzeBtn');
        if (analyzeBtn) {
            analyzeBtn.disabled = true;
            analyzeBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> در حال آنالیز...';
        }
        
        const results = await predictImage(AppState.currentImage);
        
        displayPredictionResults(results);
        showToast('آنالیز تصویر با موفقیت انجام شد.', 'success');
        
    } catch (error) {
        showToast('خطا در آنالیز تصویر.', 'error');
    } finally {
        const analyzeBtn = document.getElementById('analyzeBtn');
        if (analyzeBtn) {
            analyzeBtn.disabled = false;
            analyzeBtn.innerHTML = '<i class="fas fa-play-circle"></i> شروع آنالیز';
        }
    }
}

async function handleChatSend() {
    const chatInput = document.getElementById('chatInput');
    if (!chatInput || !chatInput.value.trim()) {
        showToast('لطفاً پیامی وارد کنید.', 'warning');
        return;
    }
    
    const message = chatInput.value.trim();
    chatInput.value = '';
    
    // Display user message
    displayChatMessage(message, true);
    
    try {
        const response = await sendChatMessage(message);
        
        if (response.success) {
            displayChatMessage(response.response, false);
        } else {
            showToast('خطا در ارسال پیام.', 'error');
        }
    } catch (error) {
        showToast('خطا در ارتباط با سرور.', 'error');
    }
}

function handleDragOver(event) {
    event.preventDefault();
    event.stopPropagation();
    event.dataTransfer.dropEffect = 'copy';
    
    const uploadArea = document.getElementById('uploadArea');
    if (uploadArea) {
        uploadArea.classList.add('dragover');
    }
}

function handleDragLeave(event) {
    event.preventDefault();
    event.stopPropagation();
    
    const uploadArea = document.getElementById('uploadArea');
    if (uploadArea) {
        uploadArea.classList.remove('dragover');
    }
}

function handleDrop(event) {
    event.preventDefault();
    event.stopPropagation();
    
    const uploadArea = document.getElementById('uploadArea');
    if (uploadArea) {
        uploadArea.classList.remove('dragover');
    }
    
    const files = event.dataTransfer.files;
    if (files.length > 0) {
        const file = files[0];
        const validation = validateFile(file);
        
        if (validation.valid) {
            // Create a fake event to trigger handleImageUpload
            const fakeEvent = {
                target: {
                    files: [file]
                }
            };
            handleImageUpload(fakeEvent);
        } else {
            showToast(validation.message, 'error');
        }
    }
}

// Initialization
function initApp() {
    console.log('Initializing SI-Medical-AI Application...');
    
    // Check authentication status
    if (document.cookie.includes('session')) {
        getUserProfile();
    }
    
    // Setup event listeners
    setupEventListeners();
    
    // Check online status
    window.addEventListener('online', () => {
        AppState.isOnline = true;
        showToast('اتصال اینترنت برقرار شد.', 'success');
    });
    
    window.addEventListener('offline', () => {
        AppState.isOnline = false;
        showToast('اتصال اینترنت قطع شد.', 'warning');
    });
    
    // Session timeout
    let timeout;
    function resetSessionTimeout() {
        clearTimeout(timeout);
        timeout = setTimeout(() => {
            if (AppState.user) {
                showToast('نشست شما به پایان رسیده است. لطفاً مجدداً وارد شوید.', 'warning');
                logout();
            }
        }, CONFIG.sessionTimeout);
    }
    
    // Reset timeout on user activity
    ['click', 'mousemove', 'keypress'].forEach(event => {
        document.addEventListener(event, resetSessionTimeout);
    });
    
    resetSessionTimeout();
    
    // Initialize components
    initImageUpload();
    initChat();
    initTheme();
    
    console.log('Application initialized successfully.');
}

function setupEventListeners() {
    // Image upload
    const imageInput = document.getElementById('skinImage');
    if (imageInput) {
        imageInput.addEventListener('change', handleImageUpload);
    }
    
    // Analyze button
    const analyzeBtn = document.getElementById('analyzeBtn');
    if (analyzeBtn) {
        analyzeBtn.addEventListener('click', handleAnalyzeClick);
    }
    
    // Chat input
    const chatInput = document.getElementById('chatInput');
    if (chatInput) {
        chatInput.addEventListener('keypress', (e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                handleChatSend();
            }
        });
    }
    
    // Send button
    const sendBtn = document.getElementById('sendBtn');
    if (sendBtn) {
        sendBtn.addEventListener('click', handleChatSend);
    }
    
    // Drag and drop
    const uploadArea = document.getElementById('uploadArea');
    if (uploadArea) {
        uploadArea.addEventListener('dragover', handleDragOver);
        uploadArea.addEventListener('dragleave', handleDragLeave);
        uploadArea.addEventListener('drop', handleDrop);
    }
    
    // Login form
    const loginForm = document.getElementById('loginForm');
    if (loginForm) {
        loginForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            const username = document.getElementById('username').value;
            const password = document.getElementById('password').value;
            
            try {
                await login(username, password);
            } catch (error) {
                console.error('Login failed:', error);
            }
        });
    }
    
    // Register form
    const registerForm = document.getElementById('registerForm');
    if (registerForm) {
        registerForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            const formData = new FormData(registerForm);
            const userData = Object.fromEntries(formData);
            
            if (userData.password !== userData.confirm_password) {
                showToast('رمز عبور و تکرار آن مطابقت ندارند.', 'error');
                return;
            }
            
            try {
                await register(userData);
                window.location.href = '/login';
            } catch (error) {
                console.error('Registration failed:', error);
            }
        });
    }
    
    // Logout button
    const logoutBtn = document.getElementById('logoutBtn');
    if (logoutBtn) {
        logoutBtn.addEventListener('click', async (e) => {
            e.preventDefault();
            try {
                await logout();
            } catch (error) {
                console.error('Logout failed:', error);
            }
        });
    }
}

function initImageUpload() {
    // Initialize file input
    const fileInput = document.getElementById('skinImage');
    const uploadArea = document.getElementById('uploadArea');
    
    if (fileInput && uploadArea) {
        uploadArea.addEventListener('click', () => {
            fileInput.click();
        });
    }
}

function initChat() {
    // Load chat suggestions
    loadChatSuggestions();
    
    // Auto-resize textarea
    const chatInput = document.getElementById('chatInput');
    if (chatInput) {
        chatInput.addEventListener('input', function() {
            this.style.height = 'auto';
            this.style.height = (this.scrollHeight) + 'px';
        });
    }
}

async function loadChatSuggestions() {
    try {
        const response = await apiRequest('/api/chat/suggestions');
        if (response.success && response.suggestions) {
            displayChatSuggestions(response.suggestions);
        }
    } catch (error) {
        console.error('Failed to load chat suggestions:', error);
    }
}

function displayChatSuggestions(suggestions) {
    const suggestionsContainer = document.getElementById('chatSuggestions');
    if (!suggestionsContainer) return;
    
    suggestionsContainer.innerHTML = suggestions
        .map(suggestion => `
            <button class="suggestion-btn" onclick="useSuggestion('${suggestion}')">
                ${suggestion}
            </button>
        `)
        .join('');
}

function useSuggestion(suggestion) {
    const chatInput = document.getElementById('chatInput');
    if (chatInput) {
        chatInput.value = suggestion;
        chatInput.focus();
        chatInput.style.height = 'auto';
        chatInput.style.height = (chatInput.scrollHeight) + 'px';
    }
}

function initTheme() {
    // Load theme from localStorage
    const savedTheme = localStorage.getItem('theme') || 'light';
    setTheme(savedTheme);
    
    // Theme toggle
    const themeToggle = document.getElementById('themeToggle');
    if (themeToggle) {
        themeToggle.addEventListener('click', () => {
            const currentTheme = document.documentElement.getAttribute('data-theme') || 'light';
            const newTheme = currentTheme === 'light' ? 'dark' : 'light';
            setTheme(newTheme);
            localStorage.setItem('theme', newTheme);
        });
    }
}

function setTheme(theme) {
    document.documentElement.setAttribute('data-theme', theme);
    
    // Update toggle button
    const themeToggle = document.getElementById('themeToggle');
    if (themeToggle) {
        const icon = theme === 'dark' ? 'fa-sun' : 'fa-moon';
        themeToggle.innerHTML = `<i class="fas ${icon}"></i>`;
    }
}

// Export for global access
window.AppState = AppState;
window.showToast = showToast;
window.formatDate = formatDate;
window.formatBytes = formatBytes;
window.handleImageUpload = handleImageUpload;
window.handleAnalyzeClick = handleAnalyzeClick;
window.handleChatSend = handleChatSend;
window.useSuggestion = useSuggestion;
window.logout = logout;

// Initialize on DOM load
document.addEventListener('DOMContentLoaded', initApp);