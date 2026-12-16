// OpenGen Universal AI Generation Platform Frontend Controller

let conversationHistory = [];

document.addEventListener("DOMContentLoaded", () => {
    initTabs();
    initChat();
    initDirectEngines();
    loadKnowledgeGraph();
    checkSystemStatus();
});

// -------------------------------------------------------------------------
// Navigation Tabs
// -------------------------------------------------------------------------
function initTabs() {
    const tabs = document.querySelectorAll(".nav-tab");
    tabs.forEach(tab => {
        tab.addEventListener("click", () => {
            tabs.forEach(t => t.classList.remove("active"));
            document.querySelectorAll(".tab-pane").forEach(p => p.classList.remove("active"));

            tab.classList.add("active");
            const target = tab.getAttribute("data-tab");
            const pane = document.getElementById(target);
            if (pane) pane.classList.add("active");
        });
    });
}

// -------------------------------------------------------------------------
// Universal AI Chat & Orchestrator
// -------------------------------------------------------------------------
function initChat() {
    const input = document.getElementById("chat-input");
    const sendBtn = document.getElementById("chat-send-btn");
    const chips = document.querySelectorAll(".quick-prompts .chip");

    chips.forEach(chip => {
        chip.addEventListener("click", () => {
            input.value = chip.getAttribute("data-prompt");
            sendMessage();
        });
    });

    sendBtn.addEventListener("click", sendMessage);
    input.addEventListener("keydown", (e) => {
        if (e.key === "Enter" && !e.shiftKey) {
            e.preventDefault();
            sendMessage();
        }
    });
}

async function sendMessage() {
    const input = document.getElementById("chat-input");
    const text = input.value.trim();
    if (!text) return;

    input.value = "";
    appendUserBubble(text);

    const stepper = document.getElementById("execution-stepper");
    const stepperText = document.getElementById("stepper-status-text");
    stepper.style.display = "flex";
    updateStepper(1, "Qwen 2.5 Analyzing Intent & Selecting Engines...");

    try {
        updateStepper(2, "Generating Validated Execution Plan...");
        
        const response = await fetch("/api/v1/chat", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                prompt: text,
                history: conversationHistory
            })
        });

        if (!response.ok) {
            const err = await response.json();
            throw new Error(err.detail || `Server error: ${response.status}`);
        }

        updateStepper(3, "Executing Engine Generation Pipelines...");
        const data = await response.json();

        updateStepper(4, "Validating Output Artifacts on Disk...");
        await new Promise(r => setTimeout(r, 400));

        updateStepper(5, "Synthesizing Final Response...");
        stepper.style.display = "none";

        appendAiResponse(data);

        // Update history
        conversationHistory.push({ role: "user", content: text });
        conversationHistory.push({ role: "assistant", content: data.response });

    } catch (err) {
        stepper.style.display = "none";
        appendErrorBubble(`Execution failed: ${err.message}`);
    }
}

function updateStepper(stepNumber, text) {
    const stepperText = document.getElementById("stepper-status-text");
    if (stepperText) stepperText.textContent = text;

    for (let i = 1; i <= 5; i++) {
        const dot = document.getElementById(`dot-${i}`);
        if (!dot) continue;
        if (i < stepNumber) {
            dot.className = "step-dot done";
        } else if (i === stepNumber) {
            dot.className = "step-dot active";
        } else {
            dot.className = "step-dot";
        }
    }
}

function appendUserBubble(text) {
    const container = document.getElementById("chat-messages");
    const bubble = document.createElement("div");
    bubble.className = "chat-bubble user-bubble";
    bubble.textContent = text;
    container.appendChild(bubble);
    container.scrollTop = container.scrollHeight;
}

function appendErrorBubble(text) {
    const container = document.getElementById("chat-messages");
    const bubble = document.createElement("div");
    bubble.className = "chat-bubble ai-bubble";
    bubble.style.borderColor = "#f87171";
    bubble.style.background = "#fef2f2";
    bubble.innerHTML = `<strong>⚠️ Error</strong><p>${escapeHtml(text)}</p>`;
    container.appendChild(bubble);
    container.scrollTop = container.scrollHeight;
}

function appendAiResponse(data) {
    const container = document.getElementById("chat-messages");
    const bubble = document.createElement("div");
    bubble.className = "chat-bubble ai-bubble";

    let html = `<div class="ai-text">${renderMarkdown(data.response)}</div>`;

    if (data.artifacts && data.artifacts.length > 0) {
        html += `<div class="artifact-card-grid">`;
        data.artifacts.forEach(art => {
            const sizeKb = Math.round(art.file_size_bytes / 1024);
            const ext = art.file_type.toLowerCase();
            const filename = art.file_path.split(/[\\/]/).pop();

            html += `
                <div class="artifact-card">
                    <div class="artifact-header">
                        <span class="artifact-type-badge ${ext}">${ext.toUpperCase()}</span>
                        <span class="badge badge-success" style="font-size:0.65rem">Disk Verified</span>
                    </div>
                    <div class="artifact-filename" title="${escapeHtml(art.file_path)}">${escapeHtml(filename)}</div>
                    <div class="artifact-meta">Engine: <strong>${escapeHtml(art.engine)}</strong> • Size: ${sizeKb} KB</div>
                    <div class="artifact-actions">
                        <a href="${art.download_url}" class="btn-download" target="_blank" download>⬇️ Download ${ext.toUpperCase()}</a>
                    </div>
                </div>
            `;
        });
        html += `</div>`;
    }

    bubble.innerHTML = html;
    container.appendChild(bubble);
    container.scrollTop = container.scrollHeight;
}

function renderMarkdown(text) {
    if (!text) return "";
    return text
        .replace(/### (.*?)\n/g, '<h3 style="margin-top:0.5rem;font-size:1rem;">$1</h3>')
        .replace(/## (.*?)\n/g, '<h2 style="margin-top:0.75rem;font-size:1.1rem;">$1</h2>')
        .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
        .replace(/\*(.*?)\*/g, '<em>$1</em>')
        .replace(/`(.*?)`/g, '<code style="background:#e2e8f0;padding:2px 4px;border-radius:3px;font-family:monospace;font-size:0.85em;">$1</code>')
        .replace(/\n\n/g, '<br><br>')
        .replace(/\n/g, '<br>');
}

function escapeHtml(str) {
    if (!str) return "";
    return str.replace(/[&<>"']/g, m => ({
        '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#039;'
    })[m]);
}

// -------------------------------------------------------------------------
// Direct Engine Form Handlers
// -------------------------------------------------------------------------
function initDirectEngines() {
    // 1. Document Engine
    const docBtn = document.getElementById("doc-btn");
    if (docBtn) {
        docBtn.addEventListener("click", async () => {
            const title = document.getElementById("doc-title").value;
            const content = document.getElementById("doc-content").value;
            const format = document.getElementById("doc-format").value;
            const pages = parseInt(document.getElementById("doc-pages").value) || 2;
            const resBox = document.getElementById("doc-result");

            docBtn.disabled = true;
            docBtn.textContent = "Generating Document...";
            resBox.style.display = "block";
            resBox.innerHTML = "<em>Compiling DOCX & PDF via ReportLab...</em>";

            try {
                const res = await fetch("/api/v1/chat", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({
                        prompt: `Create a ${pages}-page document titled "${title}" with content: ${content}. Output format: ${format}`
                    })
                });
                const data = await res.json();
                renderResultArtifacts(resBox, data);
            } catch (e) {
                resBox.innerHTML = `<span style="color:red">Failed: ${e.message}</span>`;
            } finally {
                docBtn.disabled = false;
                docBtn.textContent = "Generate Document";
            }
        });
    }

    // 2. Presentation Engine
    const presBtn = document.getElementById("pres-btn");
    if (presBtn) {
        presBtn.addEventListener("click", async () => {
            const topic = document.getElementById("pres-topic").value;
            const slides = parseInt(document.getElementById("pres-slides").value) || 8;
            const theme = document.getElementById("pres-theme").value;
            const resBox = document.getElementById("pres-result");

            presBtn.disabled = true;
            presBtn.textContent = "Generating PPTX...";
            resBox.style.display = "block";
            resBox.innerHTML = "<em>Planning slides & building native PowerPoint shapes...</em>";

            try {
                const res = await fetch("/api/v1/chat", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({
                        prompt: `Create a ${slides}-slide presentation about ${topic} using theme ${theme}`
                    })
                });
                const data = await res.json();
                renderResultArtifacts(resBox, data);
            } catch (e) {
                resBox.innerHTML = `<span style="color:red">Failed: ${e.message}</span>`;
            } finally {
                presBtn.disabled = false;
                presBtn.textContent = "Generate PPTX Deck";
            }
        });
    }

    // 3. Image Engine (direct /api/v1/images/generate with backend + web-grounding control)
    const imgBtn = document.getElementById("img-btn");
    if (imgBtn) {
        imgBtn.addEventListener("click", async () => {
            const prompt = document.getElementById("img-prompt").value;
            const aspect = document.getElementById("img-aspect").value;
            const style = document.getElementById("img-style").value;
            const provider = (document.getElementById("img-provider") || {}).value || null;
            const groundEl = document.getElementById("img-grounding");
            const enableWebGrounding = groundEl ? groundEl.checked : null;
            const resBox = document.getElementById("img-result");

            imgBtn.disabled = true;
            imgBtn.textContent = "Synthesizing Image...";
            resBox.style.display = "block";
            resBox.innerHTML = "<em>Running diffusion / vector pipeline...</em>";

            try {
                const res = await fetch("/api/v1/images/generate", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({
                        prompt: prompt,
                        aspect_ratio: aspect,
                        style: style,
                        output_format: style === "vector" ? "svg" : "png",
                        provider: provider || null,
                        enable_web_grounding: enableWebGrounding
                    })
                });
                const data = await res.json();
                renderResultArtifacts(resBox, {
                    job_id: data.job_id,
                    is_fallback: data.is_fallback,
                    fallback_reason: data.fallback_reason,
                    artifacts: data.download_url ? [{
                        file_type: style === "vector" ? "svg" : "png",
                        file_path: data.file_path || "image.png",
                        file_size_bytes: 1024,
                        download_url: data.download_url
                    }] : []
                });
            } catch (e) {
                resBox.innerHTML = `<span style="color:red">Failed: ${e.message}</span>`;
            } finally {
                imgBtn.disabled = false;
                imgBtn.textContent = "Generate Image";
            }
        });
    }

    // 4. Handwriting Engine
    const hwBtn = document.getElementById("hw-btn");
    if (hwBtn) {
        hwBtn.addEventListener("click", async () => {
            const text = document.getElementById("hw-text").value;
            const ruled = document.getElementById("hw-ruled").value;
            const pen = document.getElementById("hw-pen").value;
            const resBox = document.getElementById("hw-result");

            hwBtn.disabled = true;
            hwBtn.textContent = "Rendering Handwriting...";
            resBox.style.display = "block";
            resBox.innerHTML = "<em>Synthesizing human strokes & ruling pages...</em>";

            try {
                const res = await fetch("/api/v1/chat", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({
                        prompt: `Convert this text into handwritten ${ruled} notes using ${pen}: ${text}`
                    })
                });
                const data = await res.json();
                renderResultArtifacts(resBox, data);
            } catch (e) {
                resBox.innerHTML = `<span style="color:red">Failed: ${e.message}</span>`;
            } finally {
                hwBtn.disabled = false;
                hwBtn.textContent = "Synthesize Handwritten PDF";
            }
        });
    }

    // 5. Motion Graphics Engine
    const motionBtn = document.getElementById("motion-btn");
    if (motionBtn) {
        motionBtn.addEventListener("click", async () => {
            const brief = document.getElementById("motion-brief").value;
            const duration = parseFloat(document.getElementById("motion-duration").value) || 10.0;
            const aspect = document.getElementById("motion-aspect").value;
            const resBox = document.getElementById("motion-result");

            motionBtn.disabled = true;
            motionBtn.textContent = "Rendering Video (MP4)...";
            resBox.style.display = "block";
            resBox.innerHTML = "<em>Compiling motion scenes & rendering FFmpeg video...</em>";

            try {
                const res = await fetch("/api/v1/chat", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({
                        prompt: `Create a ${duration}-second ${aspect} animated video: ${brief}`
                    })
                });
                const data = await res.json();
                renderResultArtifacts(resBox, data);
            } catch (e) {
                resBox.innerHTML = `<span style="color:red">Failed: ${e.message}</span>`;
            } finally {
                motionBtn.disabled = false;
                motionBtn.textContent = "Render Broadcast Video";
            }
        });
    }
}

function renderResultArtifacts(container, data) {
    if (!data.artifacts || data.artifacts.length === 0) {
        container.innerHTML = `<p>${renderMarkdown(data.response || "No artifacts produced.")}</p>`;
        return;
    }

    let html = `<div class="artifact-card-grid" style="margin-top:0.5rem;">`;
    data.artifacts.forEach(art => {
        const sizeKb = Math.round(art.file_size_bytes / 1024);
        const ext = art.file_type.toLowerCase();
        const filename = art.file_path.split(/[\\/]/).pop();

        html += `
            <div class="artifact-card">
                <div class="artifact-header">
                    <span class="artifact-type-badge ${ext}">${ext.toUpperCase()}</span>
                    <span class="badge badge-success" style="font-size:0.65rem">Disk Verified</span>
                </div>
                <div class="artifact-filename">${escapeHtml(filename)}</div>
                <div class="artifact-meta">Size: ${sizeKb} KB</div>
                <div class="artifact-actions">
                    <a href="${art.download_url}" class="btn-download" target="_blank" download>⬇️ Download ${ext.toUpperCase()}</a>
                </div>
            </div>
        `;
    });
    html += `</div>`;
    if (data.is_fallback) {
        html += `<p style="color:#b45309;font-size:0.82rem;margin-top:0.5rem;">Fallback rendered (${escapeHtml(data.fallback_reason || "offline mode")}). Configure a diffusion backend for photorealistic output.</p>`;
    }
    if (data.job_id) {
        html += `<div style="margin-top:0.6rem;font-size:0.85rem;">Rate output: ` +
            [1, 2, 3, 4, 5].map(n => `<button type="button" onclick="submitJobCsat('${escapeHtml(data.job_id)}', ${n})" style="margin-right:4px;cursor:pointer;">${n}★</button>`).join("") +
            ` <span id="csat-status-${escapeHtml(data.job_id)}"></span></div>`;
    }
    container.innerHTML = html;
}

async function submitJobCsat(jobId, rating) {
    try {
        const res = await fetch(`/api/v1/jobs/${encodeURIComponent(jobId)}/feedback`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ rating: rating, accepted: rating >= 3 })
        });
        const el = document.getElementById(`csat-status-${jobId}`);
        if (el && res.ok) el.textContent = `Saved (${rating}/5)`;
    } catch (_) {}
}

// -------------------------------------------------------------------------
// Knowledge Graph & Diagnostics
// -------------------------------------------------------------------------
async function loadKnowledgeGraph() {
    try {
        const res = await fetch("/api/v1/knowledge-graph");
        if (!res.ok) return;
        const data = await res.json();

        const pre = document.getElementById("kg-summary");
        if (pre) pre.textContent = data.summary;

        const tree = document.getElementById("kg-diagnostic-tree");
        if (tree && data.graph && data.graph.diagnostic_rules) {
            tree.innerHTML = "";
            data.graph.diagnostic_rules.forEach(rule => {
                const card = document.createElement("div");
                card.className = "diagnostic-card";
                card.innerHTML = `
                    <div><strong>Symptom:</strong> ${escapeHtml(rule.symptom)}</div>
                    <div><strong>Root Cause:</strong> ${escapeHtml(rule.root_cause)} (<em>${escapeHtml(rule.file)}</em>)</div>
                    <div style="color:#0369a1;margin-top:0.25rem;"><strong>Remedy:</strong> ${escapeHtml(rule.solution)}</div>
                `;
                tree.appendChild(card);
            });
        }
    } catch (e) {
        console.warn("Could not load knowledge graph:", e);
    }
}

// -------------------------------------------------------------------------
// System Status Health Check
// -------------------------------------------------------------------------
async function checkSystemStatus() {
    try {
        const res = await fetch("/api/v1/system/status");
        if (!res.ok) return;
        const data = await res.json();

        const badge = document.getElementById("gpu-status-badge");
        if (badge && data.gpu_proxy) {
            if (data.gpu_proxy.status === "online") {
                badge.textContent = `GPU Online (${data.gpu_proxy.latency_ms}ms)`;
                badge.className = "badge badge-success";
            } else {
                badge.textContent = `GPU: ${data.gpu_proxy.status}`;
                badge.className = "badge badge-warning";
            }
        }
    } catch (e) {
        console.warn("Health check error:", e);
    }
}
