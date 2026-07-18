const $ = selector => document.querySelector(selector);
const $$ = selector => [...document.querySelectorAll(selector)];

let labs = [];
let currentLab = null;
let attempt = null;
let lastEval = null;
let busy = false;
let executionMode = null;
let environmentPromise = null;
let lastLauncher = null;
let toastTimer = null;

const labVisuals = {
  'evaluation': {number: '01', glyph: 'Σ', competency: 'Measurement'},
  'function-calling': {number: '02', glyph: '{ }', competency: 'Interfaces'},
  'rag': {number: '03', glyph: '⌕', competency: 'Grounding'},
  'reliability': {number: '04', glyph: '↻', competency: 'Operations'},
  'secure-agent': {number: '05', glyph: '◇', competency: 'Safety'},
  'tool-agent': {number: '06', glyph: '⌘', competency: 'Orchestration'},
};

async function api(path, options = {}) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 15000);
  try {
    const response = await fetch(path, {
      headers: {'Content-Type': 'application/json', ...(options.headers || {})},
      ...options,
      signal: controller.signal,
    });
    if (!response.ok) {
      let body;
      try { body = await response.json(); } catch { body = {}; }
      throw Error(body.detail || `Request failed (${response.status})`);
    }
    return response.json();
  } catch (error) {
    if (error.name === 'AbortError') throw Error('The request timed out. Please try again.');
    throw error;
  } finally {
    clearTimeout(timer);
  }
}

function safeMessage(error, fallback = 'The service is temporarily unavailable.') {
  const message = error instanceof Error ? error.message : '';
  return message && message.length <= 160 && !/[{}<>]/.test(message) ? message : fallback;
}

function toast(message) {
  const element = $('#toast');
  clearTimeout(toastTimer);
  element.textContent = message;
  element.classList.add('show');
  toastTimer = setTimeout(() => element.classList.remove('show'), 3600);
}

function escapeHtml(value) {
  return String(value).replace(/[&<>"']/g, character => ({
    '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;',
  }[character]));
}

function showPageError(message, retry) {
  const element = $('#pageError');
  element.classList.remove('hidden');
  element.innerHTML = `<span><b>Something interrupted the lesson.</b><small>${escapeHtml(message)}</small></span><button class="ghost" type="button">Try again</button>`;
  element.querySelector('button').onclick = () => {
    clearPageError();
    retry();
  };
}

function clearPageError() {
  const element = $('#pageError');
  element.classList.add('hidden');
  element.textContent = '';
}

function setConnectionState() {
  const offline = !navigator.onLine;
  $('#offlineNotice').classList.toggle('hidden', !offline);
  document.body.classList.toggle('isOffline', offline);
  if (!offline) return;
  $('#stateText').textContent = currentLab ? 'Offline · evaluation paused' : 'Offline';
}

function setModeBadge() {
  const hosted = executionMode === 'seeded_only';
  $('#modeBadge').textContent = hosted ? 'Hosted demo' : 'Local workspace';
  $('#modeBadge').classList.toggle('hosted', hosted);
}

function resolveEnvironment() {
  if (!environmentPromise) {
    environmentPromise = api('/healthz').then(health => {
      executionMode = health.execution;
      setModeBadge();
      return health;
    }).catch(error => {
      environmentPromise = null;
      throw error;
    });
  }
  return environmentPromise;
}

function catalogLoading() {
  $('#catalog').innerHTML = `
    <div class="catalogSkeleton" aria-hidden="true"><i></i><i></i><i></i><i></i><i></i><i></i></div>
    <p class="srOnly">Loading labs…</p>`;
}

function renderCatalog() {
  const catalog = $('#catalog');
  if (!labs.length) {
    catalog.innerHTML = '<div class="catalogState"><span class="emptyGlyph" aria-hidden="true">⌁</span><b>No labs are available yet.</b><p>Refresh the curriculum when packages have been added.</p><button class="ghost" type="button" id="retryCatalog">Refresh curriculum</button></div>';
    $('#retryCatalog').onclick = loadLabs;
    catalog.setAttribute('aria-busy', 'false');
    return;
  }

  catalog.innerHTML = labs.map((lab, index) => {
    const visual = labVisuals[lab.id] || {number: String(index + 1).padStart(2, '0'), glyph: '✦', competency: 'Engineering'};
    const objectiveCount = Array.isArray(lab.objectives) ? lab.objectives.length : 0;
    return `
      <button class="labCard lab-${escapeHtml(lab.id)}" type="button" data-id="${escapeHtml(lab.id)}" aria-label="Open ${escapeHtml(lab.title)}, ${escapeHtml(lab.level)}, ${lab.estimated_minutes} minutes">
        <span class="cardTop"><span class="labNumber">LAB ${visual.number}</span><span class="labGlyph" aria-hidden="true">${visual.glyph}</span></span>
        <span class="competency">${visual.competency}</span>
        <h3>${escapeHtml(lab.title)}</h3>
        <p>${escapeHtml(lab.summary)}</p>
        <span class="cardFoot">
          <span><b>${escapeHtml(lab.level)}</b><small>${objectiveCount} outcomes</small></span>
          <span><b>${lab.estimated_minutes} min</b><i aria-hidden="true">↗</i></span>
        </span>
      </button>`;
  }).join('');
  catalog.setAttribute('aria-busy', 'false');
  $$('.labCard').forEach(card => {
    card.onclick = () => openLab(card.dataset.id, card);
  });
}

async function loadLabs() {
  const catalog = $('#catalog');
  catalog.setAttribute('aria-busy', 'true');
  catalogLoading();
  clearPageError();
  try {
    await resolveEnvironment();
    labs = await api('/api/v1/labs');
    renderCatalog();
  } catch (error) {
    catalog.setAttribute('aria-busy', 'false');
    catalog.innerHTML = '<div class="catalogState errorState"><span class="emptyGlyph" aria-hidden="true">!</span><b>The curriculum could not load.</b><p>Check your connection, then try again.</p><button class="ghost" type="button" id="retryCatalog">Retry catalog</button></div>';
    $('#retryCatalog').onclick = loadLabs;
    showPageError('The lab catalog is unavailable right now.', loadLabs);
    toast(safeMessage(error));
  }
}

function setStep(step, complete = false) {
  $$('.stepper li').forEach((element, index) => {
    const isCurrent = !complete && index === step - 1;
    const isComplete = complete || index < step - 1;
    element.classList.toggle('current', isCurrent);
    element.classList.toggle('complete', isComplete);
    if (isCurrent) element.setAttribute('aria-current', 'step');
    else element.removeAttribute('aria-current');
  });
}

function setBusy(value, active = '') {
  busy = value;
  $$('.labCard, .nav').forEach(element => { element.disabled = value; });
  ['#flagship', '#saveRun', '#hint', '#submitLearning', '#reset', '#loadPassing', '#refreshAnalytics', '#back'].forEach(selector => {
    const element = $(selector);
    if (element) element.disabled = value || (selector === '#hint' && !lastEval);
  });
  $('.results')?.setAttribute('aria-busy', String(value && ['run', 'hint'].includes(active)));
  $('#analytics')?.setAttribute('aria-busy', String(value && active === 'analytics'));
  $('#workspace')?.classList.toggle('isBusy', value);
  $$('[data-idle-label]').forEach(element => { element.innerHTML = element.dataset.idleLabel; });

  const config = {
    run: ['#saveRun', 'Running checks… <span class="buttonSpinner" aria-hidden="true"></span>'],
    hint: ['#hint', 'Preparing hint…'],
    learning: ['#submitLearning', 'Checking evidence… <span class="buttonSpinner" aria-hidden="true"></span>'],
    reset: ['#reset', 'Resetting…'],
    repair: ['#loadPassing', 'Loading repair…'],
    analytics: ['#refreshAnalytics', 'Refreshing…'],
  };
  if (active && config[active]) {
    const [selector, label] = config[active];
    const element = $(selector);
    element.dataset.idleLabel ||= element.innerHTML;
    element.innerHTML = label;
  }
}

function renderInstructions(markdown) {
  const lines = markdown.split('\n').map(line => line.trim()).filter(Boolean).filter(line => !line.startsWith('#'));
  return lines.map(line => `<p>${escapeHtml(line).replace(/`([^`]+)`/g, '<code>$1</code>')}</p>`).join('');
}

function emptyEvidence() {
  $('#evidence').className = 'emptyState';
  $('#evidence').innerHTML = '<span class="emptyGlyph" aria-hidden="true">⌁</span><b>Your evidence will appear here</b><p>Run the implementation to test every observable outcome.</p>';
}

function renderWorkspace() {
  const lab = currentLab;
  const hosted = executionMode === 'seeded_only';
  $('#hero').classList.add('hidden');
  $('#catalogWrap').classList.add('hidden');
  $('#workspace').classList.remove('hidden');
  $('#workspaceTitle').textContent = lab.title;
  $('#labMeta').innerHTML = `<span></span>${escapeHtml(lab.level)} · version ${escapeHtml(lab.version)}`;
  $('#instructions').innerHTML = renderInstructions(lab.instructions);
  $('#objectives').innerHTML = lab.objectives.map((objective, index) => `<li><span aria-hidden="true">${String(index + 1).padStart(2, '0')}</span><p>${escapeHtml(objective.description)}</p></li>`).join('');
  $('#source').value = lab.starter;
  $('#source').readOnly = hosted;
  $('#editorMode').textContent = hosted ? 'READ-ONLY DEMO' : 'EDITABLE';
  $('#editorMode').classList.toggle('readonly', hosted);
  $('#editorDisclosure').innerHTML = hosted
    ? '<span aria-hidden="true">ⓘ</span><span><b>Hosted safety mode.</b> This editor displays server-owned variants only. Use “Load prepared repair” to complete the judge flow; free-form editing is available locally.</span>'
    : '<span aria-hidden="true">⌨</span><span>Local fixed-lab workspace · Press <kbd>Ctrl</kbd>/<kbd>⌘</kbd> + <kbd>Enter</kbd> to evaluate.</span>';
  $('#transferLabel').textContent = `Transfer · ${lab.transfer.question}`;
  $('#prediction').value = '';
  $('#explanation').value = '';
  $('#transfer').value = '';
  $('#explanationError').textContent = '';
  $('#transferError').textContent = '';
  $('#explanation').removeAttribute('aria-invalid');
  $('#transfer').removeAttribute('aria-invalid');
  emptyEvidence();
  $('#score').textContent = 'Not run';
  $('#score').className = 'score neutral';
  $('#feedback').textContent = '';
  $('#mastery').textContent = '';
  $('#exportPortfolio').classList.add('hidden');
  $('#portfolioDisclosure').classList.add('hidden');
  $('#stateText').textContent = hosted ? 'Hosted demo · prepared variants' : 'Ready for your prediction';
  attempt = null;
  lastEval = null;
  setStep(1);
  setBusy(false);
  requestAnimationFrame(() => $('#workspaceTitle').focus());
  window.scrollTo({top: 0, behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth'});
}

async function openLab(id, launcher = document.activeElement) {
  if (busy) return;
  lastLauncher = launcher;
  setBusy(true);
  clearPageError();
  try {
    await resolveEnvironment();
    currentLab = await api(`/api/v1/labs/${id}`);
    renderWorkspace();
  } catch (error) {
    showPageError('The selected lab could not open.', () => openLab(id, launcher));
    toast(safeMessage(error));
  } finally {
    setBusy(false);
  }
}

async function ensureAttempt() {
  if (!attempt) {
    attempt = await api('/api/v1/attempts', {
      method: 'POST',
      body: JSON.stringify({lab_id: currentLab.id, prediction: $('#prediction').value}),
    });
  }
  return attempt;
}

function renderEvidence(evaluation) {
  const evidence = Array.isArray(evaluation.evidence) ? evaluation.evidence : [];
  const passed = evidence.filter(item => item.outcome === 'passed').length;
  const allPassed = evidence.length > 0 && passed === evidence.length;
  $('#score').textContent = `${passed} of ${evidence.length} passed`;
  $('#score').className = `score ${allPassed ? 'passed' : 'failed'}`;
  $('#evidence').className = 'evidenceList';
  $('#evidence').innerHTML = evidence.map((item, index) => `
    <article class="evidenceItem ${escapeHtml(item.outcome)}">
      <span class="evidenceMark" aria-hidden="true">${item.outcome === 'passed' ? '✓' : item.outcome === 'failed' ? '×' : '!'}</span>
      <div>
        <small>${escapeHtml(item.outcome)} · check ${String(index + 1).padStart(2, '0')}</small>
        <b>${escapeHtml(item.message)}</b>
        <p>${escapeHtml(item.details)}</p>
        <code>${escapeHtml(item.check_id)}</code>
      </div>
    </article>`).join('');
}

async function run() {
  if (busy || !navigator.onLine) {
    if (!navigator.onLine) toast('Reconnect to run the evaluation. Your work is still here.');
    return;
  }
  setBusy(true, 'run');
  try {
    $('#stateText').textContent = 'Running bounded checks…';
    await ensureAttempt();
    await api(`/api/v1/attempts/${attempt.id}/files/solution.py`, {
      method: 'PUT', body: JSON.stringify({source: $('#source').value}),
    });
    lastEval = await api(`/api/v1/attempts/${attempt.id}/evaluations`, {method: 'POST'});
    renderEvidence(lastEval);
    setStep(lastEval.status === 'passed' ? 3 : 2);
    $('#stateText').textContent = lastEval.status === 'passed' ? 'Code outcomes demonstrated' : 'Evidence ready · inspect next step';
    toast(lastEval.status === 'passed' ? 'All code checks passed' : 'The evidence found a next step');
  } catch (error) {
    const message = safeMessage(error);
    toast(message);
    $('#stateText').textContent = 'Evaluation interrupted · ready to retry';
    $('#evidence').className = 'emptyState errorState';
    $('#evidence').innerHTML = `<span class="emptyGlyph" aria-hidden="true">!</span><b>Evaluation unavailable</b><p>${escapeHtml(message)}</p>`;
  } finally {
    setBusy(false);
  }
}

async function hint() {
  if (busy || !attempt) return;
  setBusy(true, 'hint');
  try {
    const response = await api(`/api/v1/attempts/${attempt.id}/hints`, {method: 'POST'});
    const citations = (response.evidence_citations || []).map(citation => `<code>${escapeHtml(citation)}</code>`).join('');
    $('#feedback').innerHTML = `
      <div class="feedbackHead"><span aria-hidden="true">✦</span><b>Hint ${response.hint_level}</b></div>
      <p class="feedbackSummary">${escapeHtml(response.summary)}</p>
      <p>${escapeHtml(response.hint)}</p>
      <div class="nextExperiment"><b>Next experiment</b><span>${escapeHtml(response.next_experiment)}</span></div>
      ${citations ? `<div class="feedbackCitations"><b>Evidence cited</b><span>${citations}</span></div>` : ''}
      <small>${escapeHtml(response.disclosure)}</small>`;
  } catch (error) {
    const message = safeMessage(error);
    toast(message);
    $('#feedback').innerHTML = `<div class="feedbackHead"><span aria-hidden="true">!</span><b>Hint unavailable</b></div><p>${escapeHtml(message)}</p>`;
  } finally {
    setBusy(false);
  }
}

async function loadPassing() {
  if (busy) return;
  setBusy(true, 'repair');
  try {
    const response = await api(`/api/v1/labs/${currentLab.id}/demo-repair`);
    $('#source').value = response.source;
    $('#stateText').textContent = 'Prepared repair loaded · ready to test';
    toast('Prepared learner repair loaded');
  } catch (error) {
    toast(safeMessage(error));
    $('#stateText').textContent = 'Repair unavailable · current code preserved';
  } finally {
    setBusy(false);
  }
}

function validateLearning(explanation, transfer) {
  const explanationInvalid = explanation.length < 20;
  const transferInvalid = !transfer;
  $('#explanationError').textContent = explanationInvalid ? 'Add a little more detail (at least 20 characters).' : '';
  $('#transferError').textContent = transferInvalid ? 'Answer the changed scenario before checking.' : '';
  $('#explanation').toggleAttribute('aria-invalid', explanationInvalid);
  $('#transfer').toggleAttribute('aria-invalid', transferInvalid);
  if (explanationInvalid || transferInvalid) {
    (explanationInvalid ? $('#explanation') : $('#transfer')).focus();
    $('#stateText').textContent = 'Learning evidence needs attention';
    return false;
  }
  return true;
}

async function submitLearning() {
  if (busy) return;
  const explanation = $('#explanation').value.trim();
  const transfer = $('#transfer').value.trim();
  if (!validateLearning(explanation, transfer)) return;
  setBusy(true, 'learning');
  try {
    await ensureAttempt();
    const response = await api(`/api/v1/attempts/${attempt.id}/learning`, {
      method: 'POST', body: JSON.stringify({explanation, transfer_answer: transfer}),
    });
    const demonstrated = response.code_objectives.filter(objective => objective.demonstrated).length;
    const objectiveEvidence = response.code_objectives.map(objective => {
      const citations = (lastEval?.evidence || [])
        .filter(item => (item.objective_ids || []).includes(objective.id))
        .map(item => item.check_id);
      return `<li class="masteryObjective ${objective.demonstrated ? 'demonstrated' : ''}">
        <span aria-hidden="true">${objective.demonstrated ? '✓' : '·'}</span>
        <div><b>${escapeHtml(objective.description)}</b><small>${objective.demonstrated ? `Demonstrated by ${citations.map(escapeHtml).join(', ') || 'executed evidence'}` : 'Not yet demonstrated by the latest evaluation'}</small></div>
      </li>`;
    }).join('');
    $('#mastery').className = `mastery ${response.complete ? 'complete' : 'incomplete'}`;
    $('#mastery').innerHTML = `
      <div class="masteryHead"><span aria-hidden="true">${response.complete ? '✓' : '↗'}</span><div><b>${response.complete ? 'Lab complete' : 'Keep building the evidence'}</b><small>${response.complete ? 'Your mastery dimensions are recorded.' : 'Each dimension remains independently visible.'}</small></div></div>
      <ul aria-label="Mastery dimensions">
        <li><span class="${demonstrated === response.code_objectives.length ? 'done' : ''}"></span>Code ${demonstrated}/${response.code_objectives.length}</li>
        <li><span class="${response.explanation_recorded ? 'done' : ''}"></span>Explanation</li>
        <li><span class="${response.transfer_passed === true ? 'done' : ''}"></span>Transfer</li>
      </ul>
      <ol class="masteryObjectives" aria-label="Objective evidence">${objectiveEvidence}</ol>`;
    $('#exportPortfolio').classList.toggle('hidden', !response.complete);
    $('#portfolioDisclosure').classList.toggle('hidden', !response.complete);
    if (response.transfer_passed === false) {
      $('#transferError').textContent = 'Not demonstrated yet. Revisit the changed scenario and try a more specific answer.';
      $('#transfer').setAttribute('aria-invalid', 'true');
    } else {
      $('#transferError').textContent = '';
      $('#transfer').removeAttribute('aria-invalid');
    }
    setStep(response.complete ? 4 : 3, response.complete);
    $('#stateText').textContent = response.complete ? 'Lab complete · mastery recorded' : 'Learning evidence checked · continue';
    toast(response.complete ? 'Mastery evidence is ready' : 'Keep going—each dimension is separate');
  } catch (error) {
    const message = safeMessage(error);
    toast(message);
    $('#mastery').className = 'mastery incomplete';
    $('#mastery').innerHTML = `<div class="masteryHead"><span aria-hidden="true">!</span><div><b>Learning check unavailable</b><small>${escapeHtml(message)}</small></div></div>`;
  } finally {
    setBusy(false);
  }
}

async function exportPortfolio() {
  if (busy || !attempt) return;
  setBusy(true);
  try {
    const artifact = await api(`/api/v1/attempts/${attempt.id}/portfolio`, {method: 'POST'});
    const blob = new Blob([`${JSON.stringify(artifact, null, 2)}\n`], {type: 'application/json'});
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = `book-lab-${artifact.lab_id}-practice-evidence.json`;
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
    $('#stateText').textContent = 'Signed practice evidence downloaded';
    toast('Practice evidence downloaded');
  } catch (error) {
    toast(safeMessage(error));
    $('#stateText').textContent = 'Evidence export unavailable · learning record preserved';
  } finally {
    setBusy(false);
  }
}

async function analytics() {
  if (busy) return;
  setBusy(true, 'analytics');
  $('#analytics').innerHTML = '<div class="metric loading"><span></span><b>Loading</b><small>Refreshing aggregate evidence…</small></div>';
  try {
    const response = await api('/api/v1/instructor/analytics');
    const records = Object.values(response.labs || {});
    const completed = records.reduce((count, lab) => count + lab.completed_code, 0);
    const hints = records.reduce((count, lab) => count + lab.hints_used, 0);
    const transfers = records.reduce((count, lab) => count + lab.transfer_passed, 0);
    const metrics = [
      [response.attempt_count, 'Learner attempts', 'Sessions started', '↗'],
      [response.evaluation_count, 'Evaluations', 'Checks executed', '▶'],
      [completed, 'Code completions', 'Outcomes demonstrated', '✓'],
      [transfers, 'Transfer passes', 'Changed cases solved', '◇'],
      [hints, 'Hints requested', 'Scaffold use', '✦'],
    ];
    $('#analytics').innerHTML = metrics.map((metric, index) => `
      <article class="metric metric-${index + 1}">
        <span class="metricGlyph" aria-hidden="true">${metric[3]}</span>
        <b>${metric[0]}</b>
        <h3>${metric[1]}</h3>
        <small>${metric[2]}</small>
      </article>`).join('') + '<p class="analyticsDisclosure"><span aria-hidden="true">ⓘ</span> Aggregate demo data only. Raw learner code is not shown in this view.</p>';
  } catch (error) {
    $('#analytics').innerHTML = `<div class="metric errorState"><span class="metricGlyph" aria-hidden="true">!</span><b>Unavailable</b><h3>Metrics could not refresh</h3><small>${escapeHtml(safeMessage(error))}</small></div>`;
  } finally {
    setBusy(false);
  }
}

async function resetActive() {
  if (busy) return;
  const hadAttempt = Boolean(attempt);
  if (hadAttempt && !window.confirm('Reset this attempt? This removes its evaluations, hints, and learning evidence from the demo. This action cannot be undone.')) return;
  setBusy(true, 'reset');
  try {
    await api('/api/v1/demo/reset', {
      method: 'POST', body: JSON.stringify({attempt_id: attempt?.id || null}),
    });
    if (currentLab) renderWorkspace();
    toast(hadAttempt ? 'Active attempt reset' : 'Lab returned to its starter state');
  } catch (error) {
    const message = safeMessage(error);
    toast(message);
    if (currentLab) $('#stateText').textContent = 'Reset unavailable · current work preserved';
  } finally {
    setBusy(false);
  }
}

function showCatalog() {
  if (busy) return;
  $('#workspace').classList.add('hidden');
  $('#hero').classList.remove('hidden');
  $('#catalogWrap').classList.remove('hidden');
  requestAnimationFrame(() => {
    if (lastLauncher && document.contains(lastLauncher)) lastLauncher.focus();
    else $('#catalogTitle').focus();
  });
}

function switchView(button) {
  if (busy) return;
  $$('.nav').forEach(candidate => {
    const selected = candidate === button;
    candidate.classList.toggle('active', selected);
    candidate.setAttribute('aria-pressed', String(selected));
  });
  const instructor = button.dataset.view === 'instructor';
  $('#learnView').classList.toggle('hidden', instructor);
  $('#instructorView').classList.toggle('hidden', !instructor);
  if (instructor) {
    analytics();
    requestAnimationFrame(() => $('#instructorTitle').focus());
  } else {
    requestAnimationFrame(() => $('#main-content').focus());
  }
}

document.addEventListener('DOMContentLoaded', () => {
  setConnectionState();
  loadLabs();
  $('#flagship').onclick = event => openLab('secure-agent', event.currentTarget);
  $('#back').onclick = showCatalog;
  $('#saveRun').onclick = run;
  $('#hint').onclick = hint;
  $('#loadPassing').onclick = loadPassing;
  $('#submitLearning').onclick = submitLearning;
  $('#exportPortfolio').onclick = exportPortfolio;
  $('#refreshAnalytics').onclick = analytics;
  $('#reset').onclick = resetActive;
  $$('.nav').forEach(button => { button.onclick = () => switchView(button); });
  $('#source').addEventListener('keydown', event => {
    if ((event.ctrlKey || event.metaKey) && event.key === 'Enter') {
      event.preventDefault();
      run();
    }
  });
  $('#explanation').addEventListener('input', () => {
    if ($('#explanation').value.trim().length >= 20) {
      $('#explanationError').textContent = '';
      $('#explanation').removeAttribute('aria-invalid');
    }
  });
  $('#transfer').addEventListener('input', () => {
    if ($('#transfer').value.trim()) {
      $('#transferError').textContent = '';
      $('#transfer').removeAttribute('aria-invalid');
    }
  });
  window.addEventListener('online', () => {
    setConnectionState();
    if (currentLab) $('#stateText').textContent = 'Back online · ready to evaluate';
    toast('You’re back online');
  });
  window.addEventListener('offline', setConnectionState);
});
