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
let draftTimer = null;

const JOURNAL_KEY = 'booklab.learning-journal.v1';

const labVisuals = {
  'evaluation': {number: '01', glyph: 'Σ', competency: 'Measurement'},
  'function-calling': {number: '02', glyph: '{ }', competency: 'Interfaces'},
  'rag': {number: '03', glyph: '⌕', competency: 'Grounding'},
  'reliability': {number: '04', glyph: '↻', competency: 'Operations'},
  'secure-agent': {number: '05', glyph: '◇', competency: 'Safety'},
  'tool-agent': {number: '06', glyph: '⌘', competency: 'Orchestration'},
};

function readJournal() {
  try {
    const value = JSON.parse(localStorage.getItem(JOURNAL_KEY) || '{}');
    return value && typeof value === 'object' && value.labs && typeof value.labs === 'object'
      ? value : {labs: {}};
  } catch { return {labs: {}}; }
}

function writeJournal(journal) {
  try { localStorage.setItem(JOURNAL_KEY, JSON.stringify(journal)); } catch { /* private browsing may deny storage */ }
}

function updateProgress(labId, patch, refresh = true) {
  if (!labId) return {};
  const journal = readJournal();
  const current = journal.labs[labId] || {};
  journal.labs[labId] = {...current, ...patch, updatedAt: new Date().toISOString()};
  writeJournal(journal);
  if (refresh && labs.length) {
    renderLearningPath();
    renderCatalog();
  }
  return journal.labs[labId];
}

function saveDraft() {
  if (!currentLab) return;
  clearTimeout(draftTimer);
  const labId = currentLab.id;
  const draft = {
    prediction: $('#prediction').value,
    explanation: $('#explanation').value,
    transfer: $('#transfer').value,
  };
  if (executionMode !== 'seeded_only') draft.source = $('#source').value;
  draftTimer = setTimeout(() => {
    updateProgress(labId, {draft}, false);
    if ($('#draftState')) $('#draftState').textContent = 'Saved in this browser';
  }, 250);
}

function renderLearningPath() {
  const host = $('#learningPath');
  if (!labs.length) { host.innerHTML = ''; return; }
  const records = readJournal().labs;
  const completed = labs.filter(lab => records[lab.id]?.status === 'complete').length;
  const active = labs
    .filter(lab => records[lab.id] && records[lab.id].status !== 'complete')
    .sort((a, b) => String(records[b.id].updatedAt).localeCompare(String(records[a.id].updatedAt)))[0];
  const recommended = active || labs.find(lab => records[lab.id]?.status !== 'complete') || labs[0];
  const record = records[recommended.id] || {};
  const percent = Math.round((completed / labs.length) * 100);
  host.innerHTML = `
    <div class="pathSummary">
      <div><p class="eyebrow"><span></span> Your learning path</p><h2 id="pathTitle">Continue where the evidence points.</h2></div>
      <div class="pathProgress" aria-label="${completed} of ${labs.length} labs complete">
        <span><i style="width:${percent}%"></i></span><b>${completed}/${labs.length}</b><small>labs complete</small>
      </div>
    </div>
    <div class="pathAction">
      <span class="pathGlyph" aria-hidden="true">${labVisuals[recommended.id]?.glyph || '✦'}</span>
      <div><small>${active ? 'RESUME YOUR ACTIVE LAB' : completed ? 'NEXT RECOMMENDED LAB' : 'START HERE'}</small><b>${escapeHtml(recommended.title)}</b><p>${escapeHtml(record.status === 'code_passed' ? 'Code evidence is complete. Finish the explanation and transfer check.' : recommended.summary)}</p></div>
      <button class="primary" type="button" data-path-open="${escapeHtml(recommended.id)}">${active ? 'Resume lab' : 'Open lab'} <span aria-hidden="true">→</span></button>
    </div>
    <p class="pathPrivacy"><span aria-hidden="true">●</span> Progress and drafts stay in this browser. <span id="draftState">No account required.</span></p>`;
  host.querySelector('[data-path-open]').onclick = event => openLab(event.currentTarget.dataset.pathOpen, event.currentTarget);
}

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
    const record = readJournal().labs[lab.id] || {};
    const visual = labVisuals[lab.id] || {number: String(index + 1).padStart(2, '0'), glyph: '✦', competency: 'Engineering'};
    const objectiveCount = Array.isArray(lab.objectives) ? lab.objectives.length : 0;
    return `
      <button class="labCard lab-${escapeHtml(lab.id)} ${record.status ? `hasProgress ${escapeHtml(record.status)}` : ''}" type="button" data-id="${escapeHtml(lab.id)}" aria-label="${record.status === 'complete' ? 'Review' : record.status ? 'Resume' : 'Open'} ${escapeHtml(lab.title)}, ${escapeHtml(lab.level)}, ${lab.estimated_minutes} minutes">
        <span class="cardTop"><span class="labNumber">LAB ${visual.number}</span><span class="labGlyph" aria-hidden="true">${visual.glyph}</span></span>
        ${record.status ? `<span class="progressBadge">${record.status === 'complete' ? '✓ Complete' : record.status === 'code_passed' ? 'Code passed · finish reflection' : 'In progress'}</span>` : ''}
        <span class="competency">${visual.competency}</span>
        <h3>${escapeHtml(lab.title)}</h3>
        <p>${escapeHtml(lab.summary)}</p>
        <span class="cardFoot">
          <span><b>${escapeHtml(lab.level)}</b><small>${objectiveCount} outcomes</small></span>
          <span><b>${record.status === 'complete' ? 'Review' : record.status ? 'Resume' : `${lab.estimated_minutes} min`}</b><i aria-hidden="true">↗</i></span>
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
    renderLearningPath();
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
  $('#learningPath').classList.add('hidden');
  $('#catalogWrap').classList.add('hidden');
  $('#workspace').classList.remove('hidden');
  $('#workspaceTitle').textContent = lab.title;
  $('#labMeta').innerHTML = `<span></span>${escapeHtml(lab.level)} · version ${escapeHtml(lab.version)}`;
  $('#instructions').innerHTML = renderInstructions(lab.instructions);
  $('#objectives').innerHTML = lab.objectives.map((objective, index) => `<li><span aria-hidden="true">${String(index + 1).padStart(2, '0')}</span><p>${escapeHtml(objective.description)}</p></li>`).join('');
  const record = readJournal().labs[lab.id] || {};
  const draft = record.draft || {};
  $('#source').value = draft.source || lab.starter;
  $('#source').readOnly = hosted;
  $('#editorMode').textContent = hosted ? 'READ-ONLY DEMO' : 'EDITABLE';
  $('#editorMode').classList.toggle('readonly', hosted);
  $('#editorDisclosure').innerHTML = hosted
    ? '<span aria-hidden="true">ⓘ</span><span><b>Hosted safety mode.</b> This editor displays server-owned variants only. Use “Load prepared repair” to complete the judge flow; free-form editing is available locally.</span>'
    : '<span aria-hidden="true">⌨</span><span>Local fixed-lab workspace · Press <kbd>Ctrl</kbd>/<kbd>⌘</kbd> + <kbd>Enter</kbd> to evaluate.</span>';
  $('#transferLabel').textContent = `Transfer · ${lab.transfer.question}`;
  $('#prediction').value = draft.prediction || '';
  $('#explanation').value = draft.explanation || '';
  $('#transfer').value = draft.transfer || '';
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
  $('#nextStep').classList.add('hidden');
  $('#nextStep').textContent = '';
  $('#stateText').textContent = record.status ? 'Saved progress restored from this browser' : hosted ? 'Hosted demo · prepared variants' : 'Ready for your prediction';
  attempt = null;
  lastEval = record.latestEvaluation || null;
  if (lastEval) renderEvidence(lastEval);
  setStep(record.status === 'complete' ? 4 : record.status === 'code_passed' ? 3 : lastEval ? 2 : 1, record.status === 'complete');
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
    const record = readJournal().labs[id] || {};
    if (record.attemptId) {
      try {
        const files = await api(`/api/v1/attempts/${record.attemptId}/files`);
        attempt = {id: record.attemptId};
        if (files.files?.[0]?.content) $('#source').value = files.files[0].content;
        $('#stateText').textContent = 'Attempt resumed · your evidence is ready';
      } catch {
        updateProgress(id, {attemptId: null});
      }
    }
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
    updateProgress(currentLab.id, {attemptId: attempt.id, status: 'started'});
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
    const previous = readJournal().labs[currentLab.id] || {};
    updateProgress(currentLab.id, {
      status: lastEval.status === 'passed' ? 'code_passed' : 'started',
      evaluations: Number(previous.evaluations || 0) + 1,
      latestEvaluation: lastEval,
    });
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
    const previous = readJournal().labs[currentLab.id] || {};
    updateProgress(currentLab.id, {hints: Number(previous.hints || 0) + 1});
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
    saveDraft();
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
    updateProgress(currentLab.id, {status: response.complete ? 'complete' : (lastEval?.status === 'passed' ? 'code_passed' : 'started')});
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
    try {
      const recommendations = await api(`/api/v1/pathways/recommendations?attempt_id=${encodeURIComponent(attempt.id)}`);
      renderNextStep(recommendations[0], response.complete);
    } catch {
      const order = ['function-calling', 'rag', 'evaluation', 'tool-agent', 'secure-agent', 'reliability'];
      const current = order.indexOf(currentLab.id);
      const labId = response.complete ? order[Math.min(current + 1, order.length - 1)] : currentLab.id;
      renderNextStep({lab_id: labId, reason: response.complete ? 'Continue to the adjacent production skill.' : 'Retry the unresolved objective with the latest executed evidence.'}, response.complete);
    }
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

function renderNextStep(recommendation, complete) {
  if (!recommendation) return;
  const lab = labs.find(item => item.id === recommendation.lab_id) || currentLab;
  const host = $('#nextStep');
  host.classList.remove('hidden');
  host.innerHTML = `<div><p class="panelKicker">${complete ? 'YOUR NEXT MOVE' : 'TARGETED PRACTICE'}</p><h3 id="nextStepTitle">${complete ? 'Keep the momentum.' : 'Close the evidence gap.'}</h3><p>${escapeHtml(recommendation.reason)}</p></div><button class="primary" type="button" data-next-lab="${escapeHtml(lab.id)}">${lab.id === currentLab.id ? 'Retry this lab' : `Start ${escapeHtml(lab.title)}`} <span aria-hidden="true">→</span></button>`;
  host.querySelector('[data-next-lab]').onclick = event => openLab(event.currentTarget.dataset.nextLab, event.currentTarget);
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
    if (currentLab) {
      const journal = readJournal();
      delete journal.labs[currentLab.id];
      writeJournal(journal);
      renderLearningPath();
      renderCatalog();
    }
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
  $('#learningPath').classList.remove('hidden');
  $('#catalogWrap').classList.remove('hidden');
  renderLearningPath();
  renderCatalog();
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
  ['#source', '#prediction', '#explanation', '#transfer'].forEach(selector => {
    $(selector).addEventListener('input', saveDraft);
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
