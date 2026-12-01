/**
 * render.js — Renders the structured roadmap JSON into DOM elements
 */

/**
 * Render the complete roadmap result into the given container.
 *
 * @param {HTMLElement} container - DOM element to render into
 * @param {object} roadmap - Structured roadmap JSON from the backend
 */
export function renderRoadmap(container, roadmap) {
    container.innerHTML = '';

    // ── Header ──────────────────────────────────────────────────────
    const header = document.createElement('div');
    header.className = 'result__header';
    header.innerHTML = `
        <h2 class="result__title">🗺️ ${escapeHtml(roadmap.project_title || 'Your Roadmap')}</h2>
        <div class="result__meta">
            ${roadmap.project_type ? `
                <span class="result__badge result__badge--type">
                    📂 ${escapeHtml(formatType(roadmap.project_type))}
                </span>
            ` : ''}
            ${roadmap.total_estimated_effort ? `
                <span class="result__badge result__badge--effort">
                    ⏱️ ${escapeHtml(roadmap.total_estimated_effort)}
                </span>
            ` : ''}
        </div>
    `;
    container.appendChild(header);

    // ── Tech Stack ──────────────────────────────────────────────────
    const tech = roadmap.tech_stack;
    if (tech && Object.keys(tech).length > 0) {
        const techSection = document.createElement('div');
        techSection.className = 'tech-stack card';
        let techGridHtml = '';
        for (const [key, value] of Object.entries(tech)) {
            const displayValue = Array.isArray(value)
                ? value.join(', ') || '—'
                : value || '—';
            techGridHtml += `
                <div class="tech-stack__item">
                    <div class="tech-stack__label">${escapeHtml(formatLabel(key))}</div>
                    <div class="tech-stack__value">${escapeHtml(displayValue)}</div>
                </div>
            `;
        }
        techSection.innerHTML = `
            <h3 style="font-size: 0.9375rem; font-weight: 600; color: var(--text-secondary); margin-bottom: 0.25rem;">
                🛠️ Recommended Tech Stack
            </h3>
            <div class="tech-stack__grid">${techGridHtml}</div>
        `;
        container.appendChild(techSection);
    }

    // ── Phases ───────────────────────────────────────────────────────
    const phases = roadmap.phases || [];
    phases.forEach((phase, index) => {
        container.appendChild(createPhaseAccordion(phase, index === 0));
    });

    // ── Action Buttons ──────────────────────────────────────────────
    const actions = document.createElement('div');
    actions.className = 'result__actions';
    actions.innerHTML = `
        <button class="btn-secondary btn-icon" id="btn-copy-json" title="Copy raw JSON">
            📋 Copy JSON
        </button>
        <button class="btn-secondary btn-icon" id="btn-start-over" title="Generate another roadmap">
            🔄 Start Over
        </button>
    `;
    container.appendChild(actions);

    // Bind copy handler
    document.getElementById('btn-copy-json')?.addEventListener('click', () => {
        navigator.clipboard.writeText(JSON.stringify(roadmap, null, 2)).then(() => {
            const btn = document.getElementById('btn-copy-json');
            btn.textContent = '✅ Copied!';
            setTimeout(() => { btn.innerHTML = '📋 Copy JSON'; }, 2000);
        });
    });
}

/**
 * Create a single phase accordion element.
 */
function createPhaseAccordion(phase, startOpen = false) {
    const el = document.createElement('div');
    el.className = `phase${startOpen ? ' open' : ''}`;

    // Header
    const header = document.createElement('button');
    header.className = 'phase__header';
    header.innerHTML = `
        <span class="phase__number">${phase.phase_number || '?'}</span>
        <div class="phase__info">
            <div class="phase__name">${escapeHtml(phase.phase_name || 'Unnamed Phase')}</div>
            <div class="phase__effort">⏱️ ${escapeHtml(phase.estimated_effort || 'TBD')}</div>
        </div>
        <span class="phase__chevron">▼</span>
    `;

    header.addEventListener('click', () => {
        el.classList.toggle('open');
    });

    // Body
    const content = document.createElement('div');
    content.className = 'phase__content';

    let bodyHtml = '';

    // Dependencies
    const deps = phase.dependencies || [];
    if (deps.length > 0) {
        bodyHtml += `
            <div class="phase__deps">
                🔗 Depends on:
                ${deps.map(d => `<span class="phase__dep-pill">Phase ${d}</span>`).join('')}
            </div>
        `;
    }

    // Task table
    const tasks = phase.tasks || [];
    if (tasks.length > 0) {
        bodyHtml += `
            <table class="task-table">
                <thead>
                    <tr>
                        <th style="width: 50px">#</th>
                        <th>Task</th>
                        <th>Description</th>
                        <th style="width: 80px">Hours</th>
                    </tr>
                </thead>
                <tbody>
                    ${tasks.map(task => `
                        <tr>
                            <td><span class="task-id">${escapeHtml(task.task_id || '—')}</span></td>
                            <td><span class="task-title">${escapeHtml(task.title || '—')}</span></td>
                            <td><span class="task-desc">${escapeHtml(task.description || '—')}</span></td>
                            <td><span class="task-hours">${task.estimated_hours || '—'}h</span></td>
                        </tr>
                    `).join('')}
                </tbody>
            </table>
        `;
    }

    // Key resources
    const resources = phase.key_resources || [];
    if (resources.length > 0) {
        bodyHtml += `
            <div class="phase__resources">
                <div class="phase__resources-title">Key Resources</div>
                <ul class="phase__resources-list">
                    ${resources.map(r => {
                        if (r.startsWith('http')) {
                            const display = new URL(r).hostname.replace('www.', '');
                            return `<li><a href="${escapeHtml(r)}" target="_blank" rel="noopener">🔗 ${escapeHtml(display)}</a></li>`;
                        }
                        return `<li><span style="font-size:0.8125rem;color:var(--text-secondary)">${escapeHtml(r)}</span></li>`;
                    }).join('')}
                </ul>
            </div>
        `;
    }

    content.innerHTML = `<div class="phase__body">${bodyHtml}</div>`;

    el.appendChild(header);
    el.appendChild(content);
    return el;
}

// ── Utilities ────────────────────────────────────────────────────────

function escapeHtml(str) {
    const div = document.createElement('div');
    div.textContent = String(str);
    return div.innerHTML;
}

function formatType(type) {
    return type.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase());
}

function formatLabel(key) {
    return key.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase());
}

/**
 * Safely convert plain/markdown-lite assistant text into sanitized HTML.
 */
export function formatAssistantMessage(text) {
    const escaped = escapeHtml(text || '');
    const blocks = [];

    // Extract fenced code blocks first so inner formatting isn't altered
    const withPlaceholders = escaped.replace(/```(?:\w+)?\n?([\s\S]*?)```/g, (_, code) => {
        const idx = blocks.length;
        blocks.push(`<pre class="doubt-code-block"><code>${code.trim()}</code></pre>`);
        return `__CODE_BLOCK_${idx}__`;
    });

    let html = withPlaceholders
        .replace(/`([^`\n]+)`/g, '<code class="doubt-inline-code">$1</code>')
        .replace(/\*\*([^*\n]+)\*\*/g, '<strong>$1</strong>')
        .replace(/\n/g, '<br>');

    blocks.forEach((block, idx) => {
        html = html.replace(`__CODE_BLOCK_${idx}__`, block);
    });

    return html;
}
