async function sendMsg(){
	const inp = document.getElementById('msg');
	const chat = document.getElementById('chat');
	const text = inp.value.trim();
	if(!text) return;

	chat.innerHTML += `<div class="msg user"><b>You:</b> ${text}</div>`;
	inp.value = '';

	let r;
	try{
		r = await fetch('/chat', {
			method: 'POST',
			headers: {'Content-Type': 'application/json'},
			body: JSON.stringify({message: text})
		});
	} catch(err){
		chat.innerHTML += `<div class="msg bot"><b>Error:</b> Network error: ${err.message}</div>`;
		chat.scrollTop = chat.scrollHeight;
		return;
	}

	if(!r.ok){
		let txt = await r.text();
		try{ txt = JSON.parse(txt).error || txt }catch(e){}
		chat.innerHTML += `<div class="msg bot"><b>Error:</b> ${txt}</div>`;
		chat.scrollTop = chat.scrollHeight;
		return;
	}

	let data;
	try{
		data = await r.json();
	}catch(err){
		const txt = await r.text().catch(()=>'');
		chat.innerHTML += `<div class="msg bot"><b>Error:</b> Invalid JSON response: ${txt}</div>`;
		chat.scrollTop = chat.scrollHeight;
		return;
	}

	const route = data.route || 'unknown';
	const result = data.result || data;
	const body = (result && result.final) ? result.final : JSON.stringify(result, null, 2);
	chat.innerHTML += `<div class="msg bot"><b>Agent (${route}):</b>\n${body}</div>`;
	chat.scrollTop = chat.scrollHeight;

	const textToSpeak = (result && typeof result.final === 'string') ? result.final : (result && typeof result.answer === 'string' ? result.answer : null);
	if(textToSpeak){
		speakText(textToSpeak);
	}
}

function speakText(text){
	if(!window.speechSynthesis || !text) return;
	window.speechSynthesis.cancel();
	const utterance = new SpeechSynthesisUtterance(text);
	utterance.lang = 'en-US';
	window.speechSynthesis.speak(utterance);
}

function startVoice(){
	const chat = document.getElementById('chat');
	const input = document.getElementById('msg');
	const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
	if(!SpeechRecognition){
		chat.innerHTML += `<div class="msg bot"><b>Voice:</b> Speech recognition is not supported by this browser.</div>`;
		chat.scrollTop = chat.scrollHeight;
		return;
	}

	const recognition = new SpeechRecognition();
	recognition.lang = 'en-US';
	recognition.interimResults = false;
	recognition.maxAlternatives = 1;
	recognition.start();

	chat.innerHTML += `<div class="msg bot"><b>Voice:</b> Listening... please speak.</div>`;
	chat.scrollTop = chat.scrollHeight;

	recognition.onresult = async (event) => {
		const transcript = event.results[0][0].transcript;
		input.value = transcript;
		chat.innerHTML += `<div class="msg user"><b>You (voice):</b> ${transcript}</div>`;
		chat.scrollTop = chat.scrollHeight;
		await sendMsg();
	};

	recognition.onerror = (event) => {
		chat.innerHTML += `<div class="msg bot"><b>Voice error:</b> ${event.error || 'Recognition failed.'}</div>`;
		chat.scrollTop = chat.scrollHeight;
	};

	recognition.onend = () => {
		chat.scrollTop = chat.scrollHeight;
	};
}

async function readFileAsText(file){
	const name = (file.name || '').toLowerCase();
	if(name.endsWith('.txt') || name.endsWith('.csv')){
		return await file.text();
	}
	const form = new FormData();
	form.append('file', file);
	const r = await fetch('/extract-text', { method: 'POST', body: form });
	const data = await r.json();
	if(!r.ok){
		throw new Error(data.error || 'Could not read file');
	}
	return data.text || '';
}

async function analyzeGithubRepo(){
	const chat = document.getElementById('chat');
	const repoInput = document.getElementById('githubRepo');
	const repo = (repoInput && repoInput.value) ? repoInput.value.trim() : '';

	chat.innerHTML += `<div class="msg user"><b>You:</b> Analyze GitHub repo${repo ? ': ' + repo : ' (local)'}</div>`;

	let r;
	try{
		r = await fetch('/github/analyze', {
			method: 'POST',
			headers: { 'Content-Type': 'application/json' },
			body: JSON.stringify({ repo, local_path: '' })
		});
	} catch(err){
		chat.innerHTML += `<div class="msg bot"><b>Error:</b> Network error: ${err.message}</div>`;
		chat.scrollTop = chat.scrollHeight;
		return;
	}

	let data;
	try{
		data = await r.json();
	} catch(err){
		const txt = await r.text().catch(() => '');
		chat.innerHTML += `<div class="msg bot"><b>Error:</b> Invalid response: ${txt}</div>`;
		chat.scrollTop = chat.scrollHeight;
		return;
	}

	if(!r.ok){
		chat.innerHTML += `<div class="msg bot"><b>Error:</b> ${data.error || JSON.stringify(data)}</div>`;
		chat.scrollTop = chat.scrollHeight;
		return;
	}

	const body = data.final || JSON.stringify(data, null, 2);
	chat.innerHTML += `<div class="msg bot"><b>GitHub Analyzer (${data.route || 'github'}):</b>\n${body}</div>`;
	chat.scrollTop = chat.scrollHeight;
	if(body) speakText(body.slice(0, 2000));
}

async function compareResumeJob(){
	const chat = document.getElementById('chat');
	const resumeEl = document.getElementById('resumeText');
	const jobEl = document.getElementById('jobText');
	const resumeFile = document.getElementById('resumeFile');
	const jobFile = document.getElementById('jobFile');

	let resume = resumeEl.value.trim();
	let job = jobEl.value.trim();

	try{
		if(!resume && resumeFile.files.length){
			resume = await readFileAsText(resumeFile.files[0]);
			resumeEl.value = resume;
		}
		if(!job && jobFile.files.length){
			job = await readFileAsText(jobFile.files[0]);
			jobEl.value = job;
		}
	} catch(err){
		chat.innerHTML += `<div class="msg bot"><b>Error:</b> ${err.message}</div>`;
		chat.scrollTop = chat.scrollHeight;
		return;
	}

	if(!resume || !job){
		chat.innerHTML += `<div class="msg bot"><b>Resume vs Job:</b> Please provide both a resume and a job description.</div>`;
		chat.scrollTop = chat.scrollHeight;
		return;
	}

	chat.innerHTML += `<div class="msg user"><b>You:</b> Compare resume with job description</div>`;

	let r;
	try{
		r = await fetch('/resume/compare', {
			method: 'POST',
			headers: { 'Content-Type': 'application/json' },
			body: JSON.stringify({ resume, job_description: job })
		});
	} catch(err){
		chat.innerHTML += `<div class="msg bot"><b>Error:</b> Network error: ${err.message}</div>`;
		chat.scrollTop = chat.scrollHeight;
		return;
	}

	let data;
	try{
		data = await r.json();
	} catch(err){
		const txt = await r.text().catch(() => '');
		chat.innerHTML += `<div class="msg bot"><b>Error:</b> Invalid response: ${txt}</div>`;
		chat.scrollTop = chat.scrollHeight;
		return;
	}

	if(!r.ok){
		chat.innerHTML += `<div class="msg bot"><b>Error:</b> ${data.error || JSON.stringify(data)}</div>`;
		chat.scrollTop = chat.scrollHeight;
		return;
	}

	const body = data.final || JSON.stringify(data, null, 2);
	chat.innerHTML += `<div class="msg bot"><b>Resume Agent (${data.route || 'resume'}):</b>\n${body}</div>`;
	chat.scrollTop = chat.scrollHeight;
	if(body) speakText(body);
}

async function uploadFile(){
	const fileInput = document.getElementById('file');
	const chat = document.getElementById('chat');
	if(!fileInput.files.length){
		chat.innerHTML += `<div class="msg bot"><b>Error:</b> No file selected for upload.</div>`;
		chat.scrollTop = chat.scrollHeight;
		return;
	}

	const file = fileInput.files[0];
	const form = new FormData();
	form.append('file', file);

	chat.innerHTML += `<div class="msg user"><b>You:</b> Uploading ${file.name}</div>`;

	let r;
	try{
		r = await fetch('/upload', {
			method: 'POST',
			body: form
		});
	} catch(err){
		chat.innerHTML += `<div class="msg bot"><b>Error:</b> Network error: ${err.message}</div>`;
		chat.scrollTop = chat.scrollHeight;
		return;
	}

	let data;
	try{
		data = await r.json();
	}catch(err){
		const txt = await r.text().catch(()=>'');
		chat.innerHTML += `<div class="msg bot"><b>Error:</b> Invalid upload response: ${txt}</div>`;
		chat.scrollTop = chat.scrollHeight;
		return;
	}

	if(!r.ok){
		chat.innerHTML += `<div class="msg bot"><b>Error:</b> ${data.error || JSON.stringify(data)}</div>`;
	} else {
		chat.innerHTML += `<div class="msg bot"><b>Upload:</b> ${data.message} (${data.file})</div>`;
	}
	chat.scrollTop = chat.scrollHeight;
}