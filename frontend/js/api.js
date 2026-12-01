/**
 * api.js — SSE connection and API communication
 *
 * Uses fetch() + ReadableStream to handle POST-based SSE
 * (EventSource only supports GET, so we stream manually).
 */

// Backend URL — uses localhost during local development, otherwise Render URL
const _isLocalHost = ['localhost', '127.0.0.1', ''].includes(window.location.hostname);
const API_BASE = _isLocalHost
    ? 'http://localhost:8000'
    : (window.ROADMAP_API_URL || 'http://localhost:8000');

/**
 * Generate a roadmap by streaming SSE events from the backend.
 *
 * @param {string} title - Project title
 * @param {string} description - Project description
 * @param {object} callbacks - Event handlers:
 *   - onProgress(step, message)
 *   - onClarificationQuestions(questions)
 *   - onComplete(roadmap, markdown)
 *   - onError(message)
 */
export async function generateRoadmap(title, description, skipClarify = false, callbacks) {
    const url = `${API_BASE}/api/generate`;

    try {
        const response = await fetch(url, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ title, description, skip_clarify: skipClarify }),
        });

        if (response.status === 429) {
            const retryAfter = response.headers.get('Retry-After') || '60';
            const retrySeconds = parseInt(retryAfter, 10);
            callbacks.onError?.(
                `Rate limited — please wait ${Math.ceil(retrySeconds / 60)} minute(s) before trying again.`,
                retrySeconds
            );
            return;
        }

        if (!response.ok) {
            let detail = `Server error (${response.status})`;
            try {
                const errBody = await response.json();
                detail = errBody.detail || detail;
            } catch { /* ignore parse failure */ }
            callbacks.onError?.(detail);
            return;
        }

        // Read the SSE stream
        const reader = response.body.getReader();
        const decoder = new TextDecoder();
        let buffer = '';

        while (true) {
            const { done, value } = await reader.read();
            if (done) break;

            buffer += decoder.decode(value, { stream: true });

            // Process complete SSE events (separated by double newline)
            const events = buffer.split('\n\n');
            // Keep the last potentially incomplete chunk in the buffer
            buffer = events.pop() || '';

            for (const eventStr of events) {
                if (!eventStr.trim()) continue;
                processSSEEvent(eventStr, callbacks);
            }
        }

        // Process any remaining data in buffer
        if (buffer.trim()) {
            processSSEEvent(buffer, callbacks);
        }

    } catch (err) {
        if (err.name === 'AbortError') {
            callbacks.onError?.('Request was cancelled.');
        } else {
            callbacks.onError?.(
                'Could not connect to the server. Please check your connection and try again.'
            );
        }
    }
}

/**
 * Parse a single SSE event string and dispatch to callbacks.
 */
function processSSEEvent(eventStr, callbacks) {
    let eventType = 'message';
    let data = '';

    for (const line of eventStr.split('\n')) {
        if (line.startsWith('event: ')) {
            eventType = line.slice(7).trim();
        } else if (line.startsWith('data: ')) {
            data = line.slice(6);
        }
    }

    if (!data) return;

    let parsed;
    try {
        parsed = JSON.parse(data);
    } catch {
        return;
    }

    switch (eventType) {
        case 'progress':
            callbacks.onProgress?.(parsed.step, parsed.message);
            break;
        case 'clarification_questions':
            callbacks.onClarificationQuestions?.(parsed.questions);
            break;
        case 'complete':
            callbacks.onComplete?.(parsed.roadmap, parsed.markdown);
            break;
        case 'error':
            callbacks.onError?.(parsed.message);
            break;
    }
}

/**
 * Ask the Doubt Assistant a question about the completed roadmap.
 *
 * @param {object} payload
 * @param {string} payload.question
 * @param {string} payload.projectTitle
 * @param {string} payload.projectDescription
 * @param {object} payload.roadmap
 * @param {Array<{role: string, content: string}>} payload.history
 * @returns {Promise<string>} Assistant answer text
 */
export async function askDoubt({
    question,
    projectTitle = '',
    projectDescription = '',
    roadmap = {},
    history = [],
}) {
    const response = await fetch(`${API_BASE}/api/doubt`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
            question,
            project_title: projectTitle,
            project_description: projectDescription,
            roadmap,
            history,
        }),
    });

    if (response.status === 429) {
        const retryAfter = response.headers.get('Retry-After') || '60';
        const mins = Math.max(1, Math.ceil(parseInt(retryAfter, 10) / 60));
        throw new Error(`Rate limit reached — please wait about ${mins} minute(s) and try again.`);
    }

    if (!response.ok) {
        let detail = `Server error (${response.status})`;
        try {
            const errBody = await response.json();
            if (Array.isArray(errBody.detail)) {
                detail = errBody.detail
                    .map(item => item?.msg || (typeof item === 'string' ? item : JSON.stringify(item)))
                    .join('; ');
            } else if (typeof errBody.detail === 'string') {
                detail = errBody.detail;
            } else if (errBody.detail) {
                detail = JSON.stringify(errBody.detail);
            }
        } catch { /* ignore parse failure */ }
        throw new Error(detail);
    }

    const data = await response.json();
    return data.answer || '';
}
