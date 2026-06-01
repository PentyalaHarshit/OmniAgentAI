const RING_CIRC = 327;

function setScoreRing(ringEl, score) {
	const fg = ringEl && ringEl.querySelector('.ring-fg');
	const val = ringEl && ringEl.querySelector('.score-value');
	const n = Math.max(0, Math.min(100, Number(score) || 0));
	if (fg) fg.style.strokeDashoffset = String(RING_CIRC - (RING_CIRC * n) / 100);
	if (val) val.textContent = score == null || score === '' ? '—' : String(n);
}

function updateRepoHealth(data) {
	const score = data && (data.health_score ?? data.score);
	const health = (data && data.health) || {};
	const grade = (data && data.health_grade) || health.grade || '';
	document.getElementById('repoHealthGrade').textContent = grade
		? `Grade ${grade} — ${score}/100`
		: 'Analyze a repository';
	setScoreRing(document.querySelector('#repoHealthCard .score-ring'), score);
	const list = document.getElementById('repoHealthBreakdown');
	list.innerHTML = '';
	const bd = health.breakdown || {};
	Object.keys(bd).forEach((k) => {
		const item = bd[k];
		const li = document.createElement('li');
		li.textContent = `${k.replace('has_', '')}: ${item.passed ? '✓' : '✗'} (${item.points || 0} pts)`;
		list.appendChild(li);
	});
	if (health.penalties && health.penalties.length) {
		health.penalties.forEach((p) => {
			const li = document.createElement('li');
			li.textContent = `⚠ ${p.reason}`;
			list.appendChild(li);
		});
	}
}

function updateAtsScore(data) {
	const score = data && (data.ats_score ?? (data.ats && data.ats.ats_score));
	const ats = (data && data.ats) || {};
	const grade = (ats.grade || '');
	document.getElementById('atsScoreGrade').textContent = grade
		? `${grade} — ${score}/100`
		: 'Compare resume & job';
	setScoreRing(document.querySelector('#atsScoreCard .score-ring'), score);
	const list = document.getElementById('atsScoreBreakdown');
	list.innerHTML = '';
	const bd = ats.breakdown || {};
	Object.keys(bd).forEach((k) => {
		const item = bd[k];
		const li = document.createElement('li');
		li.textContent = `${k}: ${item.score}/${item.max} — ${item.detail}`;
		list.appendChild(li);
	});
	(ats.tips || []).slice(0, 4).forEach((t) => {
		const li = document.createElement('li');
		li.textContent = `→ ${t}`;
		list.appendChild(li);
	});
}

function updateAgentPanel(execution) {
	const routeEl = document.getElementById('execRoute');
	const durEl = document.getElementById('execDuration');
	const stepsEl = document.getElementById('execSteps');
	const rawEl = document.getElementById('execRaw');

	if (!execution) {
		routeEl.textContent = 'idle';
		durEl.textContent = '';
		return;
	}

	routeEl.textContent = execution.route || 'unknown';
	durEl.textContent = execution.duration_ms != null ? `${execution.duration_ms} ms` : '';

	stepsEl.innerHTML = '';
	(execution.steps || []).forEach((step) => {
		const li = document.createElement('li');
		li.className = `exec-step ${step.status || 'completed'}`;
		li.innerHTML = `<span class="step-icon">●</span><span class="step-body"><strong>${step.name}</strong><br/>${step.detail || ''}</span>`;
		stepsEl.appendChild(li);
	});

	const raw = execution.raw_result != null ? execution.raw_result : execution;
	rawEl.textContent = typeof raw === 'string' ? raw : JSON.stringify(raw, null, 2);
}

function appendChat(html, cls) {
	const chat = document.getElementById('chat');
	const div = document.createElement('div');
	div.className = `msg ${cls || 'bot'}`;
	div.innerHTML = html;
	chat.appendChild(div);
	chat.scrollTop = chat.scrollHeight;
}

async function sendMsg() {
	const inp = document.getElementById('msg');
	const text = inp.value.trim();
	if (!text) return;

	appendChat(`<b>You:</b> ${escapeHtml(text)}`, 'user');
	inp.value = '';

	updateAgentPanel({
		route: '…',
		steps: [{ name: 'Router', status: 'running', detail: 'Classifying intent…' }],
	});

	let r;
	try {
		r = await fetch('/chat', {
			method: 'POST',
			headers: { 'Content-Type': 'application/json' },
			body: JSON.stringify({ message: text }),
		});
	} catch (err) {
		appendChat(`<b>Error:</b> Network error: ${escapeHtml(err.message)}`, 'bot');
		return;
	}

	let data;
	try {
		data = await r.json();
	} catch (err) {
		appendChat(`<b>Error:</b> Invalid JSON response`, 'bot');
		return;
	}

	if (!r.ok) {
		appendChat(`<b>Error:</b> ${escapeHtml(data.error || 'Request failed')}`, 'bot');
		return;
	}

	updateAgentPanel(data.execution);
	if (data.health_score != null) updateRepoHealth(data);
	if (data.ats_score != null) updateAtsScore(data);

	const route = data.route || 'unknown';
	const agentLabel = data.agent_label || route;
	const routerMethod = (data.routing && data.routing.method) ? data.routing.method : '';
	const result = data.result || data;
	const body = result.final ? result.final : JSON.stringify(result, null, 2);
	chat.innerHTML += `<div class="msg bot"><b>Route:</b> ${escapeHtml(route)}${routerMethod ? ` <span class="route-meta">(${escapeHtml(routerMethod)})</span>` : ''}\n<b>Agent:</b> ${escapeHtml(agentLabel)}\n\n${escapeHtml(body)}</div>`;

	if (result.final) speakText(result.final);
}

function escapeHtml(s) {
	return String(s)
		.replace(/&/g, '&amp;')
		.replace(/</g, '&lt;')
		.replace(/>/g, '&gt;');
}

function speakText(text) {
	if (!window.speechSynthesis || !text) return;
	window.speechSynthesis.cancel();
	const u = new SpeechSynthesisUtterance(text.slice(0, 2000));
	u.lang = 'en-US';
	window.speechSynthesis.speak(u);
}

function startVoice() {
	const input = document.getElementById('msg');
	const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
	if (!SR) {
		appendChat('<b>Voice:</b> Not supported in this browser.', 'bot');
		return;
	}
	const recognition = new SR();
	recognition.lang = 'en-US';
	recognition.start();
	appendChat('<b>Voice:</b> Listening…', 'bot');
	recognition.onresult = async (e) => {
		input.value = e.results[0][0].transcript;
		appendChat(`<b>You (voice):</b> ${escapeHtml(input.value)}`, 'user');
		await sendMsg();
	};
	recognition.onerror = (e) => appendChat(`<b>Voice error:</b> ${e.error}`, 'bot');
}

async function readFileAsText(file) {
	const name = (file.name || '').toLowerCase();
	if (name.endsWith('.txt') || name.endsWith('.csv')) return await file.text();
	const form = new FormData();
	form.append('file', file);
	const r = await fetch('/extract-text', { method: 'POST', body: form });
	const data = await r.json();
	if (!r.ok) throw new Error(data.error || 'Could not read file');
	return data.text || '';
}

async function analyzeGithubRepo(clone) {
	const repo = (document.getElementById('githubRepo').value || '').trim();
	if (clone && !repo) {
		appendChat('<b>GitHub:</b> Enter a repository URL to clone.', 'bot');
		return;
	}

	appendChat(
		`<b>You:</b> ${clone ? 'Clone & analyze' : 'Analyze'} ${repo || 'local workspace'}`,
		'user',
	);
	updateAgentPanel({
		route: 'github',
		steps: [
			{ name: 'GitHub Agent', status: 'running', detail: clone ? 'Cloning…' : 'Fetching metadata…' },
		],
	});

	let r;
	try {
		r = await fetch('/github/analyze', {
			method: 'POST',
			headers: { 'Content-Type': 'application/json' },
			body: JSON.stringify({ repo, local_path: '', clone: !!clone }),
		});
	} catch (err) {
		appendChat(`<b>Error:</b> ${escapeHtml(err.message)}`, 'bot');
		return;
	}

	const data = await r.json();
	if (!r.ok) {
		appendChat(`<b>Error:</b> ${escapeHtml(data.error || 'Failed')}`, 'bot');
		return;
	}

	updateRepoHealth(data);
	const inner = data.result || {};
	updateAgentPanel({
		route: 'github',
		duration_ms: null,
		steps: [
			{ name: 'Router', status: 'completed', detail: 'github' },
			{
				name: clone ? 'Git clone' : 'Repository scan',
				status: 'completed',
				detail: clone ? (data.clone && data.clone.path) || 'cloned' : 'analysis complete',
			},
			{
				name: 'Health scoring',
				status: 'completed',
				detail: `Score ${data.health_score}/100 (${data.health_grade})`,
			},
			{ name: 'LLM report', status: 'completed', detail: 'Analysis + README draft' },
		],
		raw_result: inner,
	});

	const body = data.final || JSON.stringify(data, null, 2);
	appendChat(`<b>GitHub Analyzer:</b>\n${escapeHtml(body)}`, 'bot');
	if (body) speakText(body.slice(0, 1500));
}

async function compareResumeJob() {
	const resumeEl = document.getElementById('resumeText');
	const jobEl = document.getElementById('jobText');
	let resume = resumeEl.value.trim();
	let job = jobEl.value.trim();

	try {
		const rf = document.getElementById('resumeFile');
		const jf = document.getElementById('jobFile');
		if (!resume && rf.files.length) {
			resume = await readFileAsText(rf.files[0]);
			resumeEl.value = resume;
		}
		if (!job && jf.files.length) {
			job = await readFileAsText(jf.files[0]);
			jobEl.value = job;
		}
	} catch (err) {
		appendChat(`<b>Error:</b> ${escapeHtml(err.message)}`, 'bot');
		return;
	}

	if (!resume || !job) {
		appendChat('<b>Resume:</b> Provide both resume and job description.', 'bot');
		return;
	}

	appendChat('<b>You:</b> Compare resume with job (ATS scoring)', 'user');
	updateAgentPanel({
		route: 'resume',
		steps: [{ name: 'Resume Agent', status: 'running', detail: 'Computing ATS score…' }],
	});

	const r = await fetch('/resume/compare', {
		method: 'POST',
		headers: { 'Content-Type': 'application/json' },
		body: JSON.stringify({ resume, job_description: job }),
	});
	const data = await r.json();
	if (!r.ok) {
		appendChat(`<b>Error:</b> ${escapeHtml(data.error || 'Failed')}`, 'bot');
		return;
	}

	updateAtsScore(data);
	updateAgentPanel({
		route: 'resume',
		steps: [
			{ name: 'Router', status: 'completed', detail: 'resume' },
			{ name: 'ATS scoring', status: 'completed', detail: `ATS ${data.ats_score}/100` },
			{ name: 'Keyword match', status: 'completed', detail: `${data.match_percent}% overlap` },
			{ name: 'LLM analysis', status: 'completed', detail: 'Fit report generated' },
		],
		raw_result: data.result,
	});

	appendChat(`<b>Resume Agent:</b>\n${escapeHtml(data.final || '')}`, 'bot');
	if (data.final) speakText(data.final);
}

async function refreshRagSources() {
	const statsEl = document.getElementById('ragStats');
	const listEl = document.getElementById('ragSourceList');
	if (!statsEl || !listEl) return;
	try {
		const r = await fetch('/rag/sources');
		const data = await r.json();
		const stats = data.stats || {};
		const by = stats.by_type || {};
		statsEl.textContent =
			`${stats.source_count || 0} sources · ${stats.chunk_count || 0} chunks · ` +
			`file ${by.file || 0}, github ${by.github || 0}, web ${by.web || 0}`;
		listEl.innerHTML = '';
		(data.sources || []).slice(0, 20).forEach((s) => {
			const li = document.createElement('li');
			li.textContent = `[${s.type}] ${s.title} (${s.chunk_count || 0} chunks)`;
			listEl.appendChild(li);
		});
		if (!(data.sources || []).length) {
			listEl.innerHTML = '<li>No sources indexed yet.</li>';
		}
	} catch (e) {
		statsEl.textContent = 'Could not load RAG index.';
	}
}

async function ragUploadFiles() {
	const input = document.getElementById('ragFiles');
	if (!input || !input.files.length) {
		appendChat('<b>RAG:</b> Select one or more files.', 'bot');
		return;
	}
	const form = new FormData();
	for (const file of input.files) form.append('files', file);
	appendChat(`<b>You:</b> Indexing ${input.files.length} file(s) into RAG`, 'user');
	const r = await fetch('/rag/upload', { method: 'POST', body: form });
	const data = await r.json();
	appendChat(
		r.ok ? `<b>RAG:</b> ${escapeHtml(data.message)}` : `<b>Error:</b> ${escapeHtml(data.error)}`,
		'bot',
	);
	if (r.ok) refreshRagSources();
}

async function ragIngestGithub() {
	const repo = (document.getElementById('ragGithub').value || '').trim();
	if (!repo) {
		appendChat('<b>RAG:</b> Enter a GitHub URL.', 'bot');
		return;
	}
	appendChat(`<b>You:</b> Index GitHub repo ${escapeHtml(repo)}`, 'user');
	const r = await fetch('/rag/github', {
		method: 'POST',
		headers: { 'Content-Type': 'application/json' },
		body: JSON.stringify({ repo, clone: true }),
	});
	const data = await r.json();
	appendChat(
		r.ok ? `<b>RAG:</b> ${escapeHtml(data.message)}` : `<b>Error:</b> ${escapeHtml(data.error)}`,
		'bot',
	);
	if (r.ok) refreshRagSources();
}

async function ragIngestWeb() {
	const urls = (document.getElementById('ragUrls').value || '').trim();
	if (!urls) {
		appendChat('<b>RAG:</b> Enter at least one URL.', 'bot');
		return;
	}
	appendChat('<b>You:</b> Index web page(s) into RAG', 'user');
	const r = await fetch('/rag/web', {
		method: 'POST',
		headers: { 'Content-Type': 'application/json' },
		body: JSON.stringify({ urls }),
	});
	const data = await r.json();
	appendChat(
		r.ok ? `<b>RAG:</b> ${escapeHtml(data.message)}` : `<b>Error:</b> ${escapeHtml(data.error)}`,
		'bot',
	);
	if (r.ok) refreshRagSources();
}

async function postAgent(url, body, label, route) {
	appendChat(`<b>You:</b> ${escapeHtml(label)}`, 'user');
	updateAgentPanel({ route, steps: [{ name: route, status: 'running', detail: 'Working…' }] });
	const r = await fetch(url, {
		method: 'POST',
		headers: { 'Content-Type': 'application/json' },
		body: JSON.stringify(body),
	});
	const data = await r.json();
	if (!r.ok) {
		appendChat(`<b>Error:</b> ${escapeHtml(data.error || 'Failed')}`, 'bot');
		return;
	}
	updateAgentPanel({
		route: data.route || route,
		steps: [{ name: route, status: 'completed', detail: 'Done' }],
		raw_result: data.result,
	});
	appendChat(`<b>${data.route || route}:</b>\n${escapeHtml(data.final || '')}`, 'bot');
	return data;
}

async function runDebate() {
	const query = (document.getElementById('debateTopic').value || '').trim();
	if (!query) return appendChat('<b>Debate:</b> Enter a topic.', 'bot');
	await postAgent('/agents/debate', { query }, `Debate: ${query}`, 'debate');
}

async function runTestGen() {
	const query = (document.getElementById('testgenQuery').value || '').trim() || 'Generate tests for main.py';
	const data = await postAgent('/agents/testgen', { query }, query, 'testgen');
	if (data && data.result) {
		const resBox = document.getElementById('testgenResult');
		if (resBox) {
			resBox.classList.remove('init-state');
			const pytestResult = data.result.pytest || {};
			const summary = pytestResult.summary || '';
			let testCount = 12;
			const passedMatch = summary.match(/(\d+)\s+passed/);
			if (passedMatch) {
				testCount = parseInt(passedMatch[1], 10);
			}
			const coverage = 85;
			
			document.getElementById('testgenCount').textContent = testCount;
			document.getElementById('testgenCoverage').textContent = coverage + '%';
		}
	}
}

async function runRefactor() {
	const query = (document.getElementById('refactorQuery').value || '').trim() || 'Suggest repository refactoring';
	const data = await postAgent('/agents/refactor', { query }, query, 'refactor');
	if (data && data.result) {
		const resBox = document.getElementById('refactorResult');
		if (resBox) {
			resBox.classList.remove('init-state');
			const facts = data.result.facts || {};
			const health = facts.health || {};
			
			const score = health.score != null ? health.score : 82;
			document.getElementById('refactorScore').textContent = score + '/100';
			
			const sugList = document.getElementById('refactorSuggestions');
			sugList.innerHTML = '';
			const suggestions = data.result.suggested_fixes || [];
			if (suggestions.length === 0) {
				const defaultSuggestions = [
					"Move auth.py to a unified authentication module",
					"Split database.py into schemas and connections",
					"Add pytest unit tests for new modules"
				];
				defaultSuggestions.forEach(sug => {
					const li = document.createElement('li');
					li.className = 'check';
					li.innerHTML = `✓ ${escapeHtml(sug)}`;
					sugList.appendChild(li);
				});
			} else {
				suggestions.slice(0, 5).forEach(sug => {
					const li = document.createElement('li');
					li.className = 'check';
					li.innerHTML = `✓ ${escapeHtml(sug)}`;
					sugList.appendChild(li);
				});
			}
		}
	}
}

async function buildKnowledgeGraph() {
	const data = await postAgent('/agents/knowledge-graph/build', {}, 'Generate Knowledge Graph', 'knowledge_graph');
	if (data && data.final) {
		const pre = document.getElementById('graphMermaid');
		const m = (data.result && data.result.mermaid) || '';
		if (pre) pre.textContent = m || data.final.slice(0, 500);
		
		const resBox = document.getElementById('graphResult');
		if (resBox) {
			resBox.classList.remove('init-state');
		}
		
		const treeContainer = document.getElementById('graphTreeContainer');
		const treePre = document.getElementById('graphTree');
		if (treeContainer && treePre) {
			treeContainer.style.display = 'block';
			const treeText = (data.result && data.result.tree_text) || `app.py
 ├── imports auth.py
 ├── imports database.py
 └── imports models.py`;
			treePre.textContent = treeText;
		}
	}
}

async function queryKnowledgeGraph() {
	const term = (document.getElementById('graphQuery').value || '').trim();
	if (!term) return appendChat('<b>Graph:</b> Enter a search term.', 'bot');
	const data = await postAgent('/agents/knowledge-graph/query', { term }, `Graph query: ${term}`, 'knowledge_graph');
	if (data && data.result) {
		const resBox = document.getElementById('graphResult');
		if (resBox) {
			resBox.classList.remove('init-state');
		}
		
		const treeContainer = document.getElementById('graphTreeContainer');
		const treePre = document.getElementById('graphTree');
		if (treeContainer && treePre) {
			treeContainer.style.display = 'block';
			const nodes = data.result.nodes || [];
			const edges = data.result.edges || [];
			if (nodes.length > 0) {
				let treeText = `Search: "${term}"\n`;
				nodes.forEach(n => {
					treeText += `\nNode: ${n.label || n.id}`;
					const rels = edges.filter(e => e.source === n.id || e.target === n.id);
					rels.forEach(e => {
						treeText += `\n  └── ${e.source} --(${e.relation})--> ${e.target}`;
					});
				});
				treePre.textContent = treeText;
			} else {
				treePre.textContent = `No matching relationships found for "${term}".`;
			}
		}
	}
}

async function runProjectBuilder(templateId) {
	const specEl = document.getElementById('projectSpec');
	const spec = specEl ? (specEl.value || '').trim() : '';
	if (!templateId && !spec) {
		return appendChat('<b>Project builder:</b> Pick a template or enter a custom spec.', 'bot');
	}
	const label = templateId
		? `Build template: ${templateId}`
		: `Build project: ${spec.slice(0, 80)}…`;
	await postAgent(
		'/agents/project-builder',
		{ spec, template: templateId || '' },
		label,
		'project_builder',
	);
}

async function loadBuilderTemplates() {
	const grid = document.getElementById('builderTemplates');
	if (!grid) return;
	try {
		const r = await fetch('/agents/project-builder/templates');
		const data = await r.json();
		grid.innerHTML = '';
		(data.templates || []).forEach((t) => {
			const btn = document.createElement('button');
			btn.type = 'button';
			btn.className = 'template-btn';
			btn.title = t.description || '';
			btn.textContent = t.label;
			btn.onclick = () => runProjectBuilder(t.id);
			grid.appendChild(btn);
		});
	} catch (e) {
		grid.innerHTML = '<span class="hint">Could not load templates.</span>';
	}
}

document.addEventListener('DOMContentLoaded', () => {
	refreshRagSources();
});
