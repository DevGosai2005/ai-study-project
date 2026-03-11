// DOM Elements
const uploadArea = document.getElementById('uploadArea');
const fileInput = document.getElementById('fileInput');
const browseBtn = document.getElementById('browseBtn');
const fileInfo = document.getElementById('fileInfo');
const processBtn = document.getElementById('processBtn');
const loadingSpinner = document.getElementById('loadingSpinner');
const resultsSection = document.getElementById('resultsSection');
const summaryContent = document.getElementById('summaryContent');
const quizContainer = document.getElementById('quizContainer');
const quizScoreElement = document.getElementById('quizScore');

// State
let selectedFile = null;
let currentScore = 0;

// Initialize
function initEventListeners() {
    browseBtn.addEventListener('click', () => fileInput.click());
    fileInput.addEventListener('change', handleFileSelect);
    
    uploadArea.addEventListener('dragover', (e) => {
        e.preventDefault();
        uploadArea.classList.add('dragover');
    });
    
    uploadArea.addEventListener('dragleave', () => {
        uploadArea.classList.remove('dragover');
    });
    
    uploadArea.addEventListener('drop', (e) => {
        e.preventDefault();
        uploadArea.classList.remove('dragover');
        if (e.dataTransfer.files.length) handleFile(e.dataTransfer.files[0]);
    });
    
    uploadArea.addEventListener('click', () => fileInput.click());
    processBtn.addEventListener('click', processFile);
}

function handleFileSelect(e) {
    if (e.target.files.length) handleFile(e.target.files[0]);
}

function handleFile(file) {
    if (!file) return;
    
    if (!file.name.toLowerCase().endsWith('.pdf')) {
        showToast('Please upload a PDF file', 'error');
        return;
    }
    
    if (file.size > 10 * 1024 * 1024) {
        showToast('File size should be less than 10MB', 'error');
        return;
    }
    
    selectedFile = file;
    fileInfo.innerHTML = `
        <div class="file-info">
            <i class="fas fa-check-circle text-success me-2"></i>
            ${file.name} (${(file.size / 1024).toFixed(1)} KB)
            <button class="btn btn-sm btn-outline-danger ms-3" onclick="removeFile()">
                <i class="fas fa-times"></i>
            </button>
        </div>
    `;
    processBtn.disabled = false;
}

window.removeFile = function() {
    selectedFile = null;
    fileInput.value = '';
    fileInfo.innerHTML = '';
    processBtn.disabled = true;
};

async function processFile() {
    if (!selectedFile) {
        showToast('Please select a PDF file', 'error');
        return;
    }
    
    // Show loading
    processBtn.disabled = true;
    loadingSpinner.style.display = 'block';
    resultsSection.style.display = 'none';
    
    // Reset score
    currentScore = 0;
    quizScoreElement.textContent = 'Score: 0/10';
    
    const formData = new FormData();
    formData.append('file', selectedFile);
    
    try {
        const response = await fetch('/upload', {
            method: 'POST',
            body: formData
        });
        
        if (!response.ok) throw new Error(`Server error: ${response.status}`);
        
        const data = await response.json();
        displayResults(data);
        showToast('✅ Study materials generated from your PDF!', 'success');
        
    } catch (error) {
        console.error('Error:', error);
        showToast('❌ Error processing PDF. Check server.', 'error');
    } finally {
        processBtn.disabled = false;
        loadingSpinner.style.display = 'none';
    }
}

function displayResults(data) {
    // Display Summary
    summaryContent.innerHTML = data.summary.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>').replace(/\n/g, '<br>');
    
    // Display Quiz (10 questions)
    let quizHtml = '';
    data.quiz_questions.forEach((q, i) => {
        quizHtml += `
            <div class="quiz-item" data-qid="${i}">
                <div class="quiz-question">
                    <span class="badge bg-primary me-2">Q${i+1}</span>
                    ${q.question}
                </div>
                <div class="quiz-options">
        `;
        
        q.options.forEach(opt => {
            const isCorrect = opt === q.answer;
            quizHtml += `<div class="quiz-option" data-correct="${isCorrect}">${opt}</div>`;
        });
        
        quizHtml += `</div></div>`;
    });
    
    quizContainer.innerHTML = quizHtml;
    
    // Add click handlers for quiz options
    document.querySelectorAll('.quiz-option').forEach(opt => {
        opt.addEventListener('click', function(e) {
            const questionItem = this.closest('.quiz-item');
            
            // Check if already answered
            if (questionItem.dataset.answered === 'true') {
                showToast('You already answered this question!', 'info');
                return;
            }
            
            // Mark as answered
            questionItem.dataset.answered = 'true';
            const isCorrect = this.dataset.correct === 'true';
            
            // Disable all options in this question
            const optionsContainer = this.closest('.quiz-options');
            optionsContainer.querySelectorAll('.quiz-option').forEach(opt => {
                opt.style.pointerEvents = 'none';
                opt.classList.add('disabled-option');
            });
            
            // Show result
            if (isCorrect) {
                this.classList.add('correct');
                currentScore++;
                showToast('✅ Correct!', 'success');
            } else {
                this.classList.add('incorrect');
                showToast('❌ Incorrect', 'error');
                
                // Highlight correct answer
                optionsContainer.querySelectorAll('.quiz-option').forEach(opt => {
                    if (opt.dataset.correct === 'true') {
                        opt.classList.add('correct');
                    }
                });
            }
            
            // Update score
            quizScoreElement.textContent = `Score: ${currentScore}/${data.quiz_questions.length}`;
            
            // Check if all questions answered
            const answeredCount = document.querySelectorAll('.quiz-item[data-answered="true"]').length;
            if (answeredCount === data.quiz_questions.length) {
                setTimeout(() => {
                    showToast(`🎉 Quiz Complete! Final Score: ${currentScore}/${data.quiz_questions.length}`, 'success');
                }, 500);
            }
        });
    });
    
    // Show results
    resultsSection.style.display = 'block';
    resultsSection.scrollIntoView({ behavior: 'smooth' });
}

function showToast(message, type) {
    // Remove existing toast
    const existingToast = document.querySelector('.toast-notification');
    if (existingToast) existingToast.remove();
    
    // Create new toast
    const toast = document.createElement('div');
    toast.className = `toast-notification ${type}`;
    toast.innerHTML = message;
    document.body.appendChild(toast);
    
    // Auto remove after 3 seconds
    setTimeout(() => {
        toast.style.animation = 'slideOut 0.3s ease';
        setTimeout(() => {
            if (toast.parentNode) toast.remove();
        }, 300);
    }, 3000);
}

// Add slideOut animation
const style = document.createElement('style');
style.textContent = `
    @keyframes slideOut {
        from { transform: translateX(0); opacity: 1; }
        to { transform: translateX(100%); opacity: 0; }
    }
`;
document.head.appendChild(style);

// Initialize
document.addEventListener('DOMContentLoaded', initEventListeners);