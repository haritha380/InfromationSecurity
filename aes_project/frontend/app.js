const isResultsPage = Boolean(document.getElementById('metric-grid'));
const metricGrid = document.getElementById('metric-grid');
const plotGrid = document.getElementById('plot-grid');
const benchmarkBars = document.getElementById('benchmark-bars');
const benchmarkNote = document.getElementById('benchmark-note');
const summaryStatus = document.getElementById('summary-status');
const summaryMeta = document.getElementById('summary-meta');
const runTestsBtn = document.getElementById('run-tests-btn');
const testStatusPill = document.getElementById('test-status-pill');
const testRunMeta = document.getElementById('test-run-meta');
const testLog = document.getElementById('test-log');

let lastTestRunId = null;
let lastSummaryRefreshRunId = null;
let summaryRefreshToken = 0;

const metricCards = [
  {
    title: 'Avalanche effect',
    standard: (data) => `${Number(data.standard.avalanche).toFixed(2)}%`,
    dynamic: (data) => `${Number(data.dynamic.avalanche_mean).toFixed(2)}% ± ${Number(data.dynamic.avalanche_std).toFixed(2)}`,
  },
  {
    title: 'Nonlinearity',
    standard: (data) => `${Number(data.standard.nonlinearity).toFixed(1)}`,
    dynamic: (data) => `${Number(data.dynamic.nonlinearity_mean).toFixed(1)} ± ${Number(data.dynamic.nonlinearity_std).toFixed(1)}`,
  },
  {
    title: 'Differential uniformity',
    standard: (data) => `${Number(data.standard.differential_uniformity).toFixed(0)}`,
    dynamic: (data) => `${Number(data.dynamic.differential_mean).toFixed(2)} ± ${Number(data.dynamic.differential_std).toFixed(2)}`,
  },
  {
    title: 'SAC score',
    standard: (data) => `${Number(data.standard.sac).toFixed(4)}`,
    dynamic: (data) => `${Number(data.dynamic.sac_mean).toFixed(4)} ± ${Number(data.dynamic.sac_std).toFixed(4)}`,
  },
  {
    title: 'Encryption time',
    standard: (data) => `${Number(data.benchmark.std_enc_us).toFixed(2)} µs`,
    dynamic: (data) => `${Number(data.benchmark.dyn_enc_us).toFixed(2)} µs`,
  },
  {
    title: 'Throughput',
    standard: (data) => `${Number(data.benchmark.std_throughput_MBps).toFixed(3)} MB/s`,
    dynamic: (data) => `${Number(data.benchmark.dyn_throughput_MBps).toFixed(3)} MB/s`,
  },
];

const benchmarkRows = [
  { label: 'Standard AES', value: (data) => Number(data.benchmark.std_enc_us), accent: 'var(--accent)' },
  { label: 'Dynamic AES', value: (data) => Number(data.benchmark.dyn_enc_us), accent: 'var(--good)' },
  { label: 'S-Box generation', value: (data) => Number(data.benchmark.sbox_us), accent: 'var(--accent-2)' },
];

const formatPlotLabel = (path) => path.split('/').pop().replace(/\.png$/i, '').replace(/_/g, ' ');

function formatRunTime(unixSeconds) {
  if (!unixSeconds) {
    return 'n/a';
  }
  return new Date(unixSeconds * 1000).toLocaleTimeString();
}

function formatGeneratedAt(isoTimestamp) {
  if (!isoTimestamp) {
    return 'n/a';
  }
  const date = new Date(isoTimestamp);
  if (Number.isNaN(date.getTime())) {
    return isoTimestamp;
  }
  return date.toLocaleString();
}

function renderTestState(state) {
  if (!testStatusPill || !testRunMeta || !testLog || !runTestsBtn) {
    return;
  }

  const hasRun = state.started_at !== null;
  if (state.running) {
    testStatusPill.textContent = 'Running';
    testStatusPill.className = 'pill test-pill running';
    testRunMeta.textContent = `Started at ${formatRunTime(state.started_at)}. Streaming live output...`;
    runTestsBtn.disabled = true;
    runTestsBtn.textContent = 'Running...';
  } else if (!hasRun) {
    testStatusPill.textContent = 'Idle';
    testStatusPill.className = 'pill test-pill';
    testRunMeta.textContent = 'Click "Run tests" to stream output live.';
    runTestsBtn.disabled = false;
    runTestsBtn.textContent = 'Run tests';
  } else if (state.exit_code === 0) {
    testStatusPill.textContent = 'Passed';
    testStatusPill.className = 'pill test-pill pass';
    testRunMeta.textContent = `Completed at ${formatRunTime(state.finished_at)} with exit code 0.`;
    runTestsBtn.disabled = false;
    runTestsBtn.textContent = 'Run tests again';
  } else {
    testStatusPill.textContent = 'Failed';
    testStatusPill.className = 'pill test-pill fail';
    testRunMeta.textContent = `Completed at ${formatRunTime(state.finished_at)} with exit code ${state.exit_code}.`;
    runTestsBtn.disabled = false;
    runTestsBtn.textContent = 'Run tests again';
  }

  testLog.textContent = (state.logs || []).join('\n');
  testLog.scrollTop = testLog.scrollHeight;
}

async function refreshSummary() {
  if (!isResultsPage) {
    return;
  }
  await loadSummary();
}

function reloadDashboard() {
  if (!isResultsPage) {
    return;
  }
  const url = new URL(window.location.href);
  url.searchParams.set('v', String(Date.now()));
  window.location.replace(url.toString());
}

async function waitForTestCompletionAndRefresh(runId) {
  if (!runId) {
    return;
  }

  const pollDelayMs = 1000;
  const timeoutMs = 20 * 60 * 1000;
  const startedAt = Date.now();

  while (Date.now() - startedAt < timeoutMs) {
    try {
      const response = await fetch('/api/tests/status?tail=300', { cache: 'no-store' });
      if (!response.ok) {
        throw new Error(`HTTP ${response.status}`);
      }
      const state = await response.json();
      if (state.run_id === runId && !state.running) {
        renderTestState(state);
        if (state.exit_code === 0 && lastSummaryRefreshRunId !== runId) {
          lastSummaryRefreshRunId = runId;
          reloadDashboard();
        }
        return;
      }
    } catch (error) {
      testRunMeta.textContent = `Waiting for completion failed: ${error.message}`;
    }

    await new Promise((resolve) => setTimeout(resolve, pollDelayMs));
  }

  testRunMeta.textContent = 'Timed out while waiting for the test run to finish.';
}

async function runTestsNow() {
  if (!runTestsBtn) {
    return;
  }
  runTestsBtn.disabled = true;
  try {
    const response = await fetch('/api/tests/run', { method: 'POST' });
    if (!response.ok && response.status !== 409) {
      throw new Error(`HTTP ${response.status}`);
    }
    const state = await response.json();
    if (response.status === 202) {
      lastTestRunId = state.run_id;
      lastSummaryRefreshRunId = null;
      waitForTestCompletionAndRefresh(state.run_id);
    }
    renderTestState(state);
  } catch (error) {
    runTestsBtn.disabled = false;
    testRunMeta.textContent = `Could not start tests: ${error.message}`;
  }
}

async function loadInitialTestState() {
  if (!testStatusPill) {
    return;
  }
  try {
    const response = await fetch('/api/tests/status?tail=300', { cache: 'no-store' });
    if (!response.ok) {
      throw new Error(`HTTP ${response.status}`);
    }
    const state = await response.json();
    renderTestState(state);
  } catch (error) {
    testRunMeta.textContent = `Could not load test status: ${error.message}`;
  }
}

function attachTestEventStream() {
  if (!testStatusPill) {
    return;
  }
  const stream = new EventSource('/api/tests/events');
  stream.onmessage = (event) => {
    try {
      const state = JSON.parse(event.data);
      const shouldRefreshSummary = lastTestRunId !== null && state.run_id === lastTestRunId && !state.running && state.exit_code === 0 && lastSummaryRefreshRunId !== state.run_id;
      renderTestState(state);
      if (shouldRefreshSummary) {
        lastSummaryRefreshRunId = state.run_id;
        reloadDashboard();
      }
    } catch (error) {
      testRunMeta.textContent = `Invalid live update payload: ${error.message}`;
    }
  };
  stream.onerror = () => {
    testRunMeta.textContent = 'Live updates disconnected. Trying to reconnect...';
  };
}

function initRealtimeTests() {
  if (!testStatusPill || !runTestsBtn) {
    return;
  }
  runTestsBtn.addEventListener('click', runTestsNow);
  loadInitialTestState();
  attachTestEventStream();
}

function renderMetrics(data) {
  if (!metricGrid) {
    return;
  }
  metricGrid.innerHTML = metricCards
    .map(
      (card) => `
        <article class="metric">
          <p class="metric-title">${card.title}</p>
          <div class="metric-values">
            <strong>Std</strong>
            <span>${card.standard(data)}</span>
          </div>
          <div class="metric-values">
            <strong>Dyn</strong>
            <span>${card.dynamic(data)}</span>
          </div>
        </article>
      `,
    )
    .join('');
}

function renderBenchmark(data) {
  if (!benchmarkBars || !benchmarkNote) {
    return;
  }
  const values = benchmarkRows.map((row) => row.value(data));
  const maxValue = Math.max(...values, 1);
  benchmarkBars.innerHTML = benchmarkRows
    .map((row, index) => {
      const value = values[index];
      const width = (value / maxValue) * 100;
      return `
        <div class="bar-row">
          <div>${row.label}</div>
          <div class="bar-track">
            <div class="bar-fill" style="width:${width}%; background:${row.accent};"></div>
          </div>
          <div>${value.toFixed(2)} µs</div>
        </div>
      `;
    })
    .join('');
  benchmarkNote.textContent = `Overhead: ${Number(data.benchmark.overhead_pct).toFixed(2)}%`;
}

function renderPlots(data, cacheToken = '') {
  if (!plotGrid) {
    return;
  }
  plotGrid.innerHTML = data.plots
    .map(
      (plot) => `
        <a class="plot-card" href="../${plot}${cacheToken}" target="_blank" rel="noreferrer">
          <img src="../${plot}${cacheToken}" alt="${formatPlotLabel(plot)}" />
          <div class="plot-caption">${formatPlotLabel(plot)}</div>
        </a>
      `,
    )
    .join('');
}

function renderSummaryMeta(data) {
  if (!summaryMeta) {
    return;
  }

  const runId = data.run_id ?? 'n/a';
  const generatedAt = formatGeneratedAt(data.generated_at);
  summaryMeta.textContent = `Run ID: ${runId} • Generated: ${generatedAt}`;
}

async function loadSummary() {
  if (!isResultsPage) {
    return;
  }
  try {
    const cacheToken = `?v=${Date.now()}`;
    const response = await fetch(`../results/summary.json${cacheToken}`, { cache: 'no-store' });
    if (!response.ok) {
      throw new Error(`HTTP ${response.status}`);
    }
    const data = await response.json();
    renderMetrics(data);
    renderBenchmark(data);
    renderSummaryMeta(data);
    summaryRefreshToken += 1;
    renderPlots(data, `?v=${summaryRefreshToken}`);
    if (summaryStatus) {
      summaryStatus.textContent = 'Summary loaded';
    }
  } catch (error) {
    if (summaryStatus) {
      summaryStatus.textContent = 'Summary missing';
    }
    if (summaryMeta) {
      summaryMeta.textContent = 'Run metadata unavailable.';
    }
    metricGrid.innerHTML = `
      <article class="metric">
        <p class="metric-title">No summary found</p>
        <div class="metric-values">
          <span>Run <strong>main.py</strong> first to generate <code>results/summary.json</code>.</span>
        </div>
      </article>
    `;
    plotGrid.innerHTML = '';
    benchmarkBars.innerHTML = '';
    benchmarkNote.textContent = `Could not load results/summary.json: ${error.message}`;
  }
}

loadSummary();
initRealtimeTests();
