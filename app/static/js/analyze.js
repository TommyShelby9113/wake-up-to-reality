/**
 * مدیریت آنالیز تصویر
 */

class ImageAnalyzer {
    constructor() {
        this.currentImage = null;
        this.previewElement = null;
        this.resultsElement = null;
        this.history = [];
        this.maxHistoryItems = 10;
        this.init();
    }
    
    init() {
        this.setupEventListeners();
        this.loadHistory();
        this.setupDragAndDrop();
    }
    
    setupEventListeners() {
        // File input
        const fileInput = document.getElementById('skinImage');
        if (fileInput) {
            fileInput.addEventListener('change', (e) => this.handleFileSelect(e));
        }
        
        // Upload area click
        const uploadArea = document.getElementById('uploadArea');
        if (uploadArea) {
            uploadArea.addEventListener('click', () => {
                fileInput.click();
            });
        }
        
        // Analyze button
        const analyzeBtn = document.getElementById('analyzeBtn');
        if (analyzeBtn) {
            analyzeBtn.addEventListener('click', () => this.analyzeImage());
        }
        
        // Download report button
        const downloadBtn = document.getElementById('downloadReportBtn');
        if (downloadBtn) {
            downloadBtn.addEventListener('click', () => this.downloadReport());
        }
        
        // Share buttons
        const shareBtns = document.querySelectorAll('.share-btn');
        shareBtns.forEach(btn => {
            btn.addEventListener('click', (e) => this.shareResults(e));
        });
    }
    
    setupDragAndDrop() {
        const uploadArea = document.getElementById('uploadArea');
        if (!uploadArea) return;
        
        uploadArea.addEventListener('dragover', (e) => {
            e.preventDefault();
            e.stopPropagation();
            uploadArea.classList.add('dragover');
        });
        
        uploadArea.addEventListener('dragleave', (e) => {
            e.preventDefault();
            e.stopPropagation();
            uploadArea.classList.remove('dragover');
        });
        
        uploadArea.addEventListener('drop', (e) => {
            e.preventDefault();
            e.stopPropagation();
            uploadArea.classList.remove('dragover');
            
            const files = e.dataTransfer.files;
            if (files.length > 0) {
                this.handleFile(files[0]);
            }
        });
    }
    
    handleFileSelect(event) {
        const file = event.target.files[0];
        if (file) {
            this.handleFile(file);
        }
    }
    
    handleFile(file) {
        // Validate file
        const validation = this.validateFile(file);
        if (!validation.valid) {
            this.showError(validation.message);
            return;
        }
        
        // Preview image
        this.previewImage(file);
        
        // Store current image
        this.currentImage = file;
        
        // Enable analyze button
        this.enableAnalyzeButton();
        
        // Show success message
        this.showSuccess('تصویر با موفقیت بارگذاری شد.');
    }
    
    validateFile(file) {
        const maxSize = 20 * 1024 * 1024; // 20MB
        const allowedTypes = ['image/jpeg', 'image/jpg', 'image/png', 'image/bmp', 'image/tiff', 'image/webp'];
        
        // Check file size
        if (file.size > maxSize) {
            return {
                valid: false,
                message: `حجم فایل باید کمتر از ${this.formatBytes(maxSize)} باشد.`
            };
        }
        
        // Check file type
        if (!allowedTypes.includes(file.type)) {
            return {
                valid: false,
                message: 'فرمت فایل باید JPG، PNG، BMP، TIFF یا WebP باشد.'
            };
        }
        
        return { valid: true, message: 'فایل معتبر است.' };
    }
    
    previewImage(file) {
        const reader = new FileReader();
        
        reader.onload = (e) => {
            const previewContainer = document.getElementById('imagePreview');
            const previewImg = document.getElementById('previewImage');
            const fileName = document.getElementById('fileName');
            
            if (previewImg) {
                previewImg.src = e.target.result;
            }
            
            if (fileName) {
                fileName.textContent = file.name;
            }
            
            if (previewContainer) {
                previewContainer.style.display = 'block';
            }
        };
        
        reader.readAsDataURL(file);
    }
    
    enableAnalyzeButton() {
        const analyzeBtn = document.getElementById('analyzeBtn');
        if (analyzeBtn) {
            analyzeBtn.disabled = false;
            analyzeBtn.innerHTML = '<i class="fas fa-play-circle"></i> شروع آنالیز';
        }
    }
    
    disableAnalyzeButton() {
        const analyzeBtn = document.getElementById('analyzeBtn');
        if (analyzeBtn) {
            analyzeBtn.disabled = true;
            analyzeBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> در حال پردازش...';
        }
    }
    
    async analyzeImage() {
        if (!this.currentImage) {
            this.showError('لطفاً ابتدا تصویری انتخاب کنید.');
            return;
        }
        
        try {
            // Disable button and show loading
            this.disableAnalyzeButton();
            this.showLoading();
            
            // Prepare form data
            const formData = new FormData();
            formData.append('image', this.currentImage);
            
            // Send request
            const response = await this.sendAnalysisRequest(formData);
            
            // Handle response
            if (response.success) {
                this.displayResults(response);
                this.addToHistory(response);
                this.showSuccess('آنالیز با موفقیت انجام شد.');
            } else {
                throw new Error(response.error || 'خطا در آنالیز تصویر');
            }
            
        } catch (error) {
            console.error('Analysis error:', error);
            this.showError(error.message || 'خطا در آنالیز تصویر');
        } finally {
            // Re-enable button
            const analyzeBtn = document.getElementById('analyzeBtn');
            if (analyzeBtn) {
                analyzeBtn.disabled = false;
                analyzeBtn.innerHTML = '<i class="fas fa-play-circle"></i> شروع آنالیز';
            }
            
            // Hide loading
            this.hideLoading();
        }
    }
    
    async sendAnalysisRequest(formData) {
        const response = await fetch('/api/analyze/predict', {
            method: 'POST',
            body: formData
        });
        
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        
        return await response.json();
    }
    
    displayResults(data) {
        const resultsSection = document.getElementById('resultsSection');
        if (!resultsSection) return;
        
        const { prediction, features, recommendations, image_url, timestamp } = data;
        
        // Update diagnosis
        this.updateElement('resultDiagnosis', prediction.diagnosis);
        this.updateElementClass('resultDiagnosis', 
            prediction.diagnosis === 'مشکوک به سرطان پوست' ? 'text-danger' : 'text-success');
        
        // Update confidence
        this.updateElement('resultConfidence', `${prediction.confidence}%`);
        
        // Update confidence bar
        const confidenceBar = document.getElementById('confidenceBar');
        if (confidenceBar) {
            confidenceBar.style.width = `${prediction.confidence}%`;
        }
        
        // Update risk level
        this.updateElement('resultRisk', prediction.risk_level);
        this.updateElementClass('resultRisk', 
            prediction.risk_level === 'بالا' ? 'text-danger' :
            prediction.risk_level === 'متوسط' ? 'text-warning' : 'text-success');
        
        // Update processing time
        this.updateElement('resultTime', `${prediction.inference_time || 0} ثانیه`);
        
        // Update recommendations
        this.updateRecommendations(recommendations);
        
        // Update features if available
        if (features) {
            this.updateFeatures(features);
        }
        
        // Show results section
        resultsSection.style.display = 'block';
        
        // Scroll to results
        resultsSection.scrollIntoView({ behavior: 'smooth', block: 'start' });
        
        // Update image URL for download
        this.currentImageUrl = image_url;
        this.currentResults = data;
    }
    
    updateElement(elementId, value) {
        const element = document.getElementById(elementId);
        if (element) {
            element.textContent = value;
        }
    }
    
    updateElementClass(elementId, className) {
        const element = document.getElementById(elementId);
        if (element) {
            element.className = `result-value ${className}`;
        }
    }
    
    updateRecommendations(recommendations) {
        const recommendationsList = document.getElementById('recommendationsList');
        if (recommendationsList && recommendations) {
            recommendationsList.innerHTML = recommendations
                .map(rec => `<li>${rec}</li>`)
                .join('');
        }
    }
    
    updateFeatures(features) {
        const featuresContainer = document.getElementById('featuresContainer');
        if (!featuresContainer) return;
        
        // Create feature cards
        const featureCards = Object.entries(features)
            .filter(([key, value]) => typeof value === 'number')
            .map(([key, value]) => `
                <div class="feature-card">
                    <div class="feature-name">${this.formatFeatureName(key)}</div>
                    <div class="feature-value">${value.toFixed(4)}</div>
                </div>
            `)
            .join('');
        
        featuresContainer.innerHTML = featureCards;
    }
    
    formatFeatureName(name) {
        const names = {
            'brightness': 'روشنایی',
            'contrast': 'کنتراست',
            'sharpness': 'وضوح',
            'entropy': 'آنتروپی',
            'symmetry_score': 'میزان تقارن',
            'skewness': 'چولگی',
            'kurtosis': 'کشیدگی'
        };
        
        return names[name] || name;
    }
    
    addToHistory(result) {
        this.history.unshift({
            id: Date.now(),
            diagnosis: result.prediction.diagnosis,
            confidence: result.prediction.confidence,
            timestamp: result.timestamp || new Date().toISOString(),
            imageUrl: result.image_url
        });
        
        // Keep only last N items
        if (this.history.length > this.maxHistoryItems) {
            this.history = this.history.slice(0, this.maxHistoryItems);
        }
        
        // Save to localStorage
        this.saveHistory();
        
        // Update UI
        this.updateHistoryUI();
    }
    
    saveHistory() {
        try {
            localStorage.setItem('analysisHistory', JSON.stringify(this.history));
        } catch (error) {
            console.error('Error saving history:', error);
        }
    }
    
    loadHistory() {
        try {
            const saved = localStorage.getItem('analysisHistory');
            if (saved) {
                this.history = JSON.parse(saved);
                this.updateHistoryUI();
            }
        } catch (error) {
            console.error('Error loading history:', error);
        }
    }
    
    updateHistoryUI() {
        const historyContainer = document.getElementById('analysisHistory');
        if (!historyContainer) return;
        
        if (this.history.length === 0) {
            historyContainer.innerHTML = '<p class="text-muted">هیچ آنالیزی ثبت نشده است.</p>';
            return;
        }
        
        const historyHTML = this.history
            .map(item => `
                <div class="history-item card mb-2" onclick="imageAnalyzer.loadFromHistory(${item.id})">
                    <div class="card-body p-3">
                        <div class="d-flex justify-content-between align-items-center">
                            <div>
                                <h6 class="mb-1 ${item.diagnosis === 'مشکوک به سرطان پوست' ? 'text-danger' : 'text-success'}">
                                    ${item.diagnosis}
                                </h6>
                                <small class="text-muted">${this.formatDate(item.timestamp)}</small>
                            </div>
                            <span class="badge ${item.diagnosis === 'مشکوک به سرطان پوست' ? 'bg-danger' : 'bg-success'}">
                                ${item.confidence}%
                            </span>
                        </div>
                    </div>
                </div>
            `)
            .join('');
        
        historyContainer.innerHTML = historyHTML;
    }
    
    loadFromHistory(id) {
        const item = this.history.find(h => h.id === id);
        if (!item) return;
        
        // Load image
        if (item.imageUrl) {
            this.loadImageFromUrl(item.imageUrl);
        }
        
        // TODO: Load full results if available
    }
    
    async loadImageFromUrl(url) {
        try {
            const response = await fetch(url);
            const blob = await response.blob();
            const file = new File([blob], 'history-image.jpg', { type: 'image/jpeg' });
            
            this.handleFile(file);
        } catch (error) {
            console.error('Error loading image:', error);
            this.showError('خطا در بارگذاری تصویر از تاریخچه.');
        }
    }
    
    async downloadReport() {
        if (!this.currentResults) {
            this.showError('ابتدا تصویری را آنالیز کنید.');
            return;
        }
        
        try {
            // Show loading
            this.showLoading('در حال تولید گزارش...');
            
            // Generate report
            const reportData = {
                patient_info: window.AppState?.user || {},
                prediction: this.currentResults.prediction,
                recommendations: this.currentResults.recommendations,
                image_path: this.currentImageUrl,
                report_date: new Date().toISOString(),
                report_id: `REP_${Date.now()}`
            };
            
            // Send request to generate PDF
            const response = await fetch('/api/analyze/report', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(reportData)
            });
            
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            
            // Download PDF
            const blob = await response.blob();
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = `گزارش_پزشکی_${Date.now()}.pdf`;
            document.body.appendChild(a);
            a.click();
            window.URL.revokeObjectURL(url);
            document.body.removeChild(a);
            
            this.showSuccess('گزارش با موفقیت دانلود شد.');
            
        } catch (error) {
            console.error('Error downloading report:', error);
            this.showError('خطا در تولید گزارش.');
        } finally {
            this.hideLoading();
        }
    }
    
    shareResults(event) {
        const platform = event.target.dataset.platform;
        
        if (!this.currentResults) {
            this.showError('ابتدا تصویری را آنالیز کنید.');
            return;
        }
        
        const text = `نتایج آنالیز پوست با SI-Medical-AI:
تشخیص: ${this.currentResults.prediction.diagnosis}
اطمینان: ${this.currentResults.prediction.confidence}%
سطح خطر: ${this.currentResults.prediction.risk_level}

#SI_Medical_AI #تشخیص_سرطان_پوست`;
        
        const url = window.location.href;
        
        switch (platform) {
            case 'whatsapp':
                window.open(`https://wa.me/?text=${encodeURIComponent(text + ' ' + url)}`, '_blank');
                break;
                
            case 'telegram':
                window.open(`https://t.me/share/url?url=${encodeURIComponent(url)}&text=${encodeURIComponent(text)}`, '_blank');
                break;
                
            case 'twitter':
                window.open(`https://twitter.com/intent/tweet?text=${encodeURIComponent(text)}&url=${encodeURIComponent(url)}`, '_blank');
                break;
                
            case 'clipboard':
                navigator.clipboard.writeText(text + '\n' + url)
                    .then(() => this.showSuccess('نتایج کپی شد.'))
                    .catch(() => this.showError('خطا در کپی کردن.'));
                break;
        }
    }
    
    showLoading(message = 'در حال پردازش...') {
        // Hide previous results
        const resultsSection = document.getElementById('resultsSection');
        if (resultsSection) {
            resultsSection.style.display = 'none';
        }
        
        // Show loading indicator
        const loadingElement = document.getElementById('loadingIndicator');
        if (loadingElement) {
            loadingElement.style.display = 'block';
            loadingElement.querySelector('.loading-text').textContent = message;
        }
    }
    
    hideLoading() {
        const loadingElement = document.getElementById('loadingIndicator');
        if (loadingElement) {
            loadingElement.style.display = 'none';
        }
    }
    
    showError(message) {
        if (window.showToast) {
            window.showToast(message, 'error');
        } else {
            alert(`خطا: ${message}`);
        }
    }
    
    showSuccess(message) {
        if (window.showToast) {
            window.showToast(message, 'success');
        }
    }
    
    formatBytes(bytes, decimals = 2) {
        if (bytes === 0) return '0 Bytes';
        const k = 1024;
        const dm = decimals < 0 ? 0 : decimals;
        const sizes = ['Bytes', 'KB', 'MB', 'GB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        return parseFloat((bytes / Math.pow(k, i)).toFixed(dm)) + ' ' + sizes[i];
    }
    
    formatDate(dateString) {
        const date = new Date(dateString);
        return date.toLocaleDateString('fa-IR', {
            year: 'numeric',
            month: 'long',
            day: 'numeric',
            hour: '2-digit',
            minute: '2-digit'
        });
    }
}

// Initialize when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    window.imageAnalyzer = new ImageAnalyzer();
});

// Export for global access
window.ImageAnalyzer = ImageAnalyzer;