/**
 * app.js — Main application logic and state management
 *
 * Manages three UI states: input → loading → result
 * Handles clarification flow: result can route back to input with a banner
 */

import { generateRoadmap, askDoubt } from './api.js';
import { renderRoadmap, formatAssistantMessage } from './render.js';

// ── DOM References ──────────────────────────────────────────────────
const inputSection    = document.getElementById('section-input');
const loadingSection  = document.getElementById('section-loading');
const resultSection   = document.getElementById('section-result');
const errorSection    = document.getElementById('section-error');

const form            = document.getElementById('roadmap-form');
const titleInput      = document.getElementById('input-title');
const descInput       = document.getElementById('input-description');
const charCount       = document.getElementById('char-count');
const submitBtn       = document.getElementById('btn-submit');

const clarifySection  = document.getElementById('section-clarify');
const clarifyProgress = document.getElementById('clarify-progress');
const clarifyQuestionTitle = document.getElementById('clarify-question');
const clarifyOptions  = document.getElementById('clarify-options');

const progressSteps   = document.querySelectorAll('.progress__step');
const resultContainer = document.getElementById('result-content');
const errorMessage    = document.getElementById('error-message');
const errorCountdown  = document.getElementById('error-countdown');
const btnTryAgain     = document.getElementById('btn-try-again');

const doubtMessages   = document.getElementById('doubt-messages');
const doubtForm       = document.getElementById('doubt-form');
const doubtInput      = document.getElementById('doubt-input');
const doubtSubmit     = document.getElementById('doubt-submit');
const doubtError      = document.getElementById('doubt-error');
const doubtSuggestions = document.getElementById('doubt-suggestions');

// ── State ───────────────────────────────────────────────────────────
let currentRoadmap = null;
let currentProjectTitle = '';
let currentProjectDescription = '';
let doubtHistory = [];
let isAskingDoubt = false;
let clarificationQuestions = [];
let currentQuestionIndex = 0;
let clarificationAnswers = [];
let countdownInterval = null;

// Step name → progress step index mapping
const STEP_INDEX = {
    'start':    0,
    'parse':    0,
    'clarify':  1,
    'classify': 2,
    'research': 3,
    'decompose': 4,
    'self_check': 5,
    'format':   6,
};

// ── Initialisation ──────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
    // Character counter
    descInput?.addEventListener('input', updateCharCount);
    updateCharCount();

    // Form submission
    form?.addEventListener('submit', handleSubmit);

    // Doubt assistant form & shortcuts
    doubtForm?.addEventListener('submit', handleDoubtSubmit);
    doubtInput?.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            doubtForm?.requestSubmit();
        }
    });
    doubtSuggestions?.addEventListener('click', (e) => {
        const chip = e.target.closest('.doubt-chip');
        if (!chip || isAskingDoubt) return;
        const prompt = chip.getAttribute('data-prompt') || '';
        if (prompt && doubtInput) {
            doubtInput.value = prompt;
            doubtForm?.requestSubmit();
        }
    });
});

function updateCharCount() {
    if (!charCount || !descInput) return;
    const len = descInput.value.length;
    const max = 2000;
    charCount.textContent = `${len} / ${max}`;

    charCount.classList.remove('char-count--warning', 'char-count--error');
    if (len > max) {
        charCount.classList.add('char-count--error');
    } else if (len > max * 0.9) {
        charCount.classList.add('char-count--warning');
    }
}

// ── UI State Transitions ────────────────────────────────────────────
function showState(state) {
    inputSection?.classList.toggle('visible', state === 'input');
    loadingSection?.classList.toggle('visible', state === 'loading');
    clarifySection?.classList.toggle('visible', state === 'clarify');
    resultSection?.classList.toggle('visible', state === 'result');
    errorSection?.classList.toggle('visible', state === 'error');

    // Hide non-active sections
    inputSection?.classList.toggle('hidden', state !== 'input');
    loadingSection?.classList.toggle('hidden', state !== 'loading');
    clarifySection?.classList.toggle('hidden', state !== 'clarify');
    resultSection?.classList.toggle('hidden', state !== 'result');
    errorSection?.classList.toggle('hidden', state !== 'error');
}

function resetProgress() {
    progressSteps.forEach(step => {
        step.classList.remove('active', 'completed');
    });
}

function setProgressStep(stepName) {
    const idx = STEP_INDEX[stepName];
    if (idx === undefined) return;

    progressSteps.forEach((step, i) => {
        step.classList.remove('active', 'completed');
        if (i < idx) {
            step.classList.add('completed');
        } else if (i === idx) {
            step.classList.add('active');
        }
    });
}

// ── Form Handler ────────────────────────────────────────────────────
async function handleSubmit(e) {
    e.preventDefault();

    const title = titleInput?.value.trim() || '';
    const description = descInput?.value.trim() || '';

    // Client-side validation
    if (title.length < 3) {
        showInlineError('Project title must be at least 3 characters.');
        titleInput?.focus();
        return;
    }
    if (description.length < 10) {
        showInlineError('Description must be at least 10 characters.');
        descInput?.focus();
        return;
    }
    if (description.length > 2000) {
        showInlineError('Description must be at most 2,000 characters.');
        descInput?.focus();
        return;
    }

    // Switch to loading state
    showState('loading');
    resetProgress();
    submitBtn.disabled = true;

    await runGenerate(false);
}

async function runGenerate(skipClarify) {
    const title = titleInput?.value.trim() || '';
    const description = descInput?.value.trim() || '';

    await generateRoadmap(title, description, skipClarify, {
        onProgress: (step, message) => {
            setProgressStep(step);
        },

        onClarificationQuestions: (questions) => {
            if (!questions || questions.length === 0) {
                // If no questions but it hit here, just generate anyway
                runGenerate(true);
                return;
            }
            clarificationQuestions = questions;
            currentQuestionIndex = 0;
            clarificationAnswers = [];
            showState('clarify');
            renderQuestion(0);
        },

        onComplete: (roadmap, markdown) => {
            currentRoadmap = roadmap;
            currentProjectTitle = title;
            currentProjectDescription = description;
            renderRoadmap(resultContainer, roadmap);
            initDoubtAssistant(roadmap);
            showState('result');
            submitBtn.disabled = false;

            // Bind "Start Over" button inside rendered content
            document.getElementById('btn-start-over')?.addEventListener('click', startOver);
        },

        onError: (message, retrySeconds) => {
            if (errorMessage) {
                errorMessage.textContent = message;
            }
            showState('error');
            submitBtn.disabled = false;
            
            // Clear any existing countdown
            if (countdownInterval) {
                clearInterval(countdownInterval);
                countdownInterval = null;
            }

            if (errorCountdown && retrySeconds > 0) {
                errorCountdown.style.display = 'block';
                if (btnTryAgain) btnTryAgain.disabled = true;
                
                let remaining = retrySeconds;
                
                const updateDisplay = () => {
                    const mins = Math.floor(remaining / 60).toString().padStart(2, '0');
                    const secs = (remaining % 60).toString().padStart(2, '0');
                    errorCountdown.textContent = `${mins}:${secs}`;
                };
                updateDisplay();

                countdownInterval = setInterval(() => {
                    remaining--;
                    if (remaining <= 0) {
                        clearInterval(countdownInterval);
                        countdownInterval = null;
                        errorCountdown.style.display = 'none';
                        if (errorMessage) {
                            errorMessage.textContent = 'You can now try again.';
                        }
                        if (btnTryAgain) btnTryAgain.disabled = false;
                    } else {
                        updateDisplay();
                    }
                }, 1000);
            } else if (errorCountdown) {
                errorCountdown.style.display = 'none';
                if (btnTryAgain) btnTryAgain.disabled = false;
            }
        },
    });
}

function startOver() {
    currentRoadmap = null;
    currentProjectTitle = '';
    currentProjectDescription = '';
    resetDoubtAssistant();
    titleInput.value = '';
    descInput.value = '';
    updateCharCount();
    showState('input');
    titleInput?.focus();
}

function renderQuestion(index) {
    const q = clarificationQuestions[index];
    if (!q) return;

    if (clarifyProgress) {
        clarifyProgress.textContent = `Question ${index + 1} of ${clarificationQuestions.length}`;
    }
    if (clarifyQuestionTitle) {
        clarifyQuestionTitle.textContent = q.question;
    }
    if (clarifyOptions) {
        clarifyOptions.innerHTML = '';
        (q.options || []).forEach(opt => {
            const btn = document.createElement('button');
            btn.className = 'btn-secondary';
            btn.style.textAlign = 'left';
            btn.style.padding = '1rem 1.25rem';
            btn.style.fontSize = '0.9375rem';
            btn.textContent = opt;
            btn.onclick = () => handleOptionClick(q.question, opt);
            clarifyOptions.appendChild(btn);
        });
    }
}

function handleOptionClick(question, answer) {
    clarificationAnswers.push({ question, answer });
    currentQuestionIndex++;

    if (currentQuestionIndex < clarificationQuestions.length) {
        renderQuestion(currentQuestionIndex);
    } else {
        // All questions answered, append to description and proceed
        let extraText = '\\n\\n### Clarifications:\\n';
        clarificationAnswers.forEach(ans => {
            extraText += `- **${ans.question}**\\n  ${ans.answer}\\n`;
        });
        if (descInput) {
            descInput.value = descInput.value + extraText;
        }
        showState('loading');
        resetProgress();
        runGenerate(true);
    }
}

function showInlineError(msg) {
    // Brief visual feedback — shake the form card
    const card = form?.closest('.card');
    if (card) {
        card.style.animation = 'none';
        card.offsetHeight; // trigger reflow
        card.style.animation = 'shake 0.4s ease';
        setTimeout(() => { card.style.animation = ''; }, 500);
    }
}

function escapeHtmlInline(str) {
    const div = document.createElement('div');
    div.textContent = str;
    return div.innerHTML;
}

// ── Error section "Try Again" ───────────────────────────────────────
document.getElementById('btn-try-again')?.addEventListener('click', () => {
    showState('input');
});

// ── Doubt Assistant ─────────────────────────────────────────────────
function resetDoubtAssistant() {
    doubtHistory = [];
    isAskingDoubt = false;
    if (doubtMessages) doubtMessages.innerHTML = '';
    if (doubtInput) {
        doubtInput.value = '';
        doubtInput.disabled = false;
    }
    if (doubtSubmit) doubtSubmit.disabled = false;
    hideDoubtError();
}

function initDoubtAssistant(roadmap) {
    resetDoubtAssistant();
    const projectName = roadmap?.project_title || currentProjectTitle || 'your project';
    appendDoubtMessage(
        'assistant',
        `Your roadmap for **${projectName}** is complete! Ask me any doubt about a phase, task, tech stack choice, or how to start building.`
    );
}

function showDoubtError(msg) {
    if (!doubtError) return;
    doubtError.textContent = msg;
    doubtError.classList.remove('hidden');
}

function hideDoubtError() {
    if (!doubtError) return;
    doubtError.textContent = '';
    doubtError.classList.add('hidden');
}

function appendDoubtMessage(role, content) {
    if (!doubtMessages) return null;

    const msgEl = document.createElement('div');
    msgEl.className = `doubt-msg doubt-msg--${role}`;

    const roleLabel = document.createElement('div');
    roleLabel.className = 'doubt-msg__label';
    roleLabel.textContent = role === 'user' ? 'You' : 'Doubt Assistant';

    const bubble = document.createElement('div');
    bubble.className = 'doubt-msg__bubble';
    if (role === 'assistant') {
        bubble.innerHTML = formatAssistantMessage(content);
    } else {
        bubble.textContent = content;
    }

    msgEl.appendChild(roleLabel);
    msgEl.appendChild(bubble);
    doubtMessages.appendChild(msgEl);
    doubtMessages.scrollTop = doubtMessages.scrollHeight;
    return msgEl;
}

function appendTypingIndicator() {
    if (!doubtMessages) return null;

    const msgEl = document.createElement('div');
    msgEl.className = 'doubt-msg doubt-msg--assistant doubt-msg--loading';

    const roleLabel = document.createElement('div');
    roleLabel.className = 'doubt-msg__label';
    roleLabel.textContent = 'Doubt Assistant';

    const bubble = document.createElement('div');
    bubble.className = 'doubt-msg__bubble doubt-msg__bubble--loading';
    bubble.innerHTML = '<span class="spinner"></span><span>Thinking...</span>';

    msgEl.appendChild(roleLabel);
    msgEl.appendChild(bubble);
    doubtMessages.appendChild(msgEl);
    doubtMessages.scrollTop = doubtMessages.scrollHeight;
    return msgEl;
}

async function handleDoubtSubmit(e) {
    e.preventDefault();
    if (isAskingDoubt || !currentRoadmap) return;

    const question = doubtInput?.value.trim() || '';
    if (question.length < 2) {
        showDoubtError('Please type a question (at least 2 characters).');
        doubtInput?.focus();
        return;
    }

    hideDoubtError();
    isAskingDoubt = true;
    if (doubtInput) {
        doubtInput.value = '';
        doubtInput.disabled = true;
    }
    if (doubtSubmit) doubtSubmit.disabled = true;

    const userMsgEl = appendDoubtMessage('user', question);
    const typingEl = appendTypingIndicator();

    try {
        const answer = await askDoubt({
            question,
            projectTitle: currentProjectTitle,
            projectDescription: currentProjectDescription,
            roadmap: currentRoadmap,
            history: doubtHistory.slice(-10),
        });

        typingEl?.remove();
        const replyText = answer || 'I could not generate a response. Please try rephrasing your question.';
        appendDoubtMessage('assistant', replyText);

        doubtHistory.push({ role: 'user', content: question });
        doubtHistory.push({ role: 'assistant', content: replyText });
        if (doubtHistory.length > 10) {
            doubtHistory = doubtHistory.slice(-10);
        }
    } catch (err) {
        typingEl?.remove();
        userMsgEl?.remove();
        showDoubtError(err?.message || 'Could not get an answer right now. Please try again.');
        if (doubtInput) doubtInput.value = question;
    } finally {
        isAskingDoubt = false;
        if (doubtInput) {
            doubtInput.disabled = false;
            doubtInput.focus();
        }
        if (doubtSubmit) doubtSubmit.disabled = false;
    }
}
