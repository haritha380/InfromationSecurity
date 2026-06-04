const metricGrid = document.getElementById('metric-grid');
const plotGrid = document.getElementById('plot-grid');
const benchmarkBars = document.getElementById('benchmark-bars');
const benchmarkNote = document.getElementById('benchmark-note');
const summaryStatus = document.getElementById('summary-status');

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

function renderMetrics(data) {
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

function renderPlots(data) {
  plotGrid.innerHTML = data.plots
    .map(
      (plot) => `
        <a class="plot-card" href="../${plot}" target="_blank" rel="noreferrer">
          <img src="../${plot}" alt="${formatPlotLabel(plot)}" />
          <div class="plot-caption">${formatPlotLabel(plot)}</div>
        </a>
      `,
    )
    .join('');
}

async function loadSummary() {
  try {
    const response = await fetch('../results/summary.json', { cache: 'no-store' });
    if (!response.ok) {
      throw new Error(`HTTP ${response.status}`);
    }
    const data = await response.json();
    renderMetrics(data);
    renderBenchmark(data);
    renderPlots(data);
    summaryStatus.textContent = 'Summary loaded';
  } catch (error) {
    summaryStatus.textContent = 'Summary missing';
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
