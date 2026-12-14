import { useEffect, useMemo, useRef, useState } from 'react';
import { Copy, Check, Play, Square, Terminal, SlidersHorizontal } from 'lucide-react';
import type {
  BenchJob,
  BenchmarkCase,
  HarnessConfig,
  ModelProfile,
  RunLogLine,
} from '../types';

interface RunBenchViewProps {
  profiles: ModelProfile[];
  cases: BenchmarkCase[];
  harness: HarnessConfig | null;
  localRunnerAvailable: boolean;
  onJobCompleted: () => void;
}

export function RunBenchView({
  profiles,
  cases,
  harness,
  localRunnerAvailable,
  onJobCompleted,
}: RunBenchViewProps) {
  const [selectedModels, setSelectedModels] = useState<string[]>(() =>
    profiles.filter((p) => p.enabled).map((p) => p.name)
  );
  const [selectedCases, setSelectedCases] = useState<string[]>(() =>
    cases.filter((c) => c.tags.includes('eleme')).map((c) => c.id)
  );
  const [runsCount, setRunsCount] = useState(1);
  const [resumeBatchId, setResumeBatchId] = useState('');
  const [sandbox, setSandbox] = useState(harness?.sandbox ?? true);
  const [baseUrl, setBaseUrl] = useState(harness?.base_url ?? 'http://127.0.0.1:8083/v1');
  const [startupTimeoutS, setStartupTimeoutS] = useState(harness?.startup_timeout_s ?? 300);

  const [jobs, setJobs] = useState<BenchJob[]>([]);
  const [activeJobId, setActiveJobId] = useState<string | null>(null);
  const [liveLogs, setLiveLogs] = useState<RunLogLine[]>([]);
  const [logFilter, setLogFilter] = useState<'all' | 'metrics' | 'alerts'>('all');
  const [copiedCmd, setCopiedCmd] = useState<'py' | 'fish' | null>(null);
  const [startError, setStartError] = useState('');
  const [showSettingsDrawer, setShowSettingsDrawer] = useState(true);

  const logEndRef = useRef<HTMLDivElement | null>(null);
  const eventSourceRef = useRef<EventSource | null>(null);

  // Keep selectedModels synced if new profiles are added
  useEffect(() => {
    if (selectedModels.length === 0 && profiles.length > 0) {
      setSelectedModels(profiles.filter((p) => p.enabled).map((p) => p.name));
    }
  }, [profiles, selectedModels.length]);

  useEffect(() => {
    fetch('/api/bench/jobs')
      .then((r) => r.json())
      .then((d) => {
        const list: BenchJob[] = d.jobs ?? [];
        setJobs(list);
        if (list.length > 0 && !activeJobId) {
          setActiveJobId(list[0].id);
          setLiveLogs(list[0].logs);
        }
      })
      .catch(() => {});
  }, [activeJobId]);

  const activeJob = useMemo(
    () => jobs.find((j) => j.id === activeJobId) ?? null,
    [jobs, activeJobId]
  );

  const jobsRef = useRef<BenchJob[]>(jobs);
  jobsRef.current = jobs;
  const onJobCompletedRef = useRef(onJobCompleted);
  onJobCompletedRef.current = onJobCompleted;

  // Attach SSE stream when active job is running
  useEffect(() => {
    if (!activeJobId) return;
    if (eventSourceRef.current) {
      eventSourceRef.current.close();
      eventSourceRef.current = null;
    }

    const jobObj = jobsRef.current.find((j) => j.id === activeJobId);
    if (jobObj && jobObj.status !== 'running') {
      setLiveLogs(jobObj.logs);
      return;
    }

    setLiveLogs([]);
    const es = new EventSource(`/api/bench/stream/${encodeURIComponent(activeJobId)}`);
    eventSourceRef.current = es;

    es.addEventListener('log', (evt) => {
      const line = JSON.parse((evt as MessageEvent).data) as RunLogLine;
      setLiveLogs((prev) => [...prev, line]);
    });

    es.addEventListener('status', (evt) => {
      const st = JSON.parse((evt as MessageEvent).data) as {
        id: string;
        status: BenchJob['status'];
        completed_tasks: number;
        total_tasks: number;
        current_task: string;
        finished_at: string | null;
      };
      setJobs((prev) =>
        prev.map((j) =>
          j.id === st.id
            ? {
                ...j,
                status: st.status,
                completed_tasks: st.completed_tasks,
                total_tasks: st.total_tasks,
                current_task: st.current_task,
                finished_at: st.finished_at,
              }
            : j
        )
      );
      if (st.status === 'completed' || st.status === 'failed' || st.status === 'stopped') {
        es.close();
        fetch(`/api/bench/jobs/${encodeURIComponent(st.id)}`)
          .then((r) => r.json())
          .then((d) => {
            if (d.job) {
              setJobs((prev) => prev.map((j) => (j.id === d.job.id ? d.job : j)));
              setLiveLogs(d.job.logs);
            }
          })
          .finally(() => {
            if (st.status === 'completed') onJobCompletedRef.current();
          });
      }
    });

    return () => {
      es.close();
    };
  }, [activeJobId]);

  useEffect(() => {
    logEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [liveLogs.length]);

  const toggleModel = (name: string) => {
    setSelectedModels((prev) =>
      prev.includes(name) ? prev.filter((x) => x !== name) : [...prev, name]
    );
  };

  const toggleCase = (id: string) => {
    setSelectedCases((prev) =>
      prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]
    );
  };

  const applyCasePreset = (preset: 'all' | 'eleme' | 'coding' | 'daily' | 'general') => {
    if (preset === 'all') setSelectedCases(cases.map((c) => c.id));
    else if (preset === 'eleme') setSelectedCases(cases.filter((c) => c.tags.includes('eleme')).map((c) => c.id));
    else setSelectedCases(cases.filter((c) => c.suite === preset).map((c) => c.id));
  };

  const cliCommands = useMemo(() => {
    const modelsArg =
      selectedModels.length > 0 && selectedModels.length < profiles.length
        ? ` --models ${selectedModels.join(' ')}`
        : '';
    const isAllCases = selectedCases.length === cases.length;
    const elemeIds = cases.filter((c) => c.tags.includes('eleme')).map((c) => c.id);
    const isEleme =
      selectedCases.length === elemeIds.length &&
      elemeIds.every((id) => selectedCases.includes(id));

    const casesArg = isAllCases
      ? ''
      : ` --cases ${selectedCases.join(' ')}`;
    const resumeArg = resumeBatchId.trim() ? ` --resume ${resumeBatchId.trim()}` : '';
    const sandboxPrefix = sandbox ? '' : 'BENCH_SANDBOX=0 ';

    const pyCmd = `${sandboxPrefix}PYTHONUNBUFFERED=1 .cache/venv/bin/python runner/run_bench.py${modelsArg}${casesArg} --runs ${runsCount}${resumeArg}`;

    const fishParts: string[] = [];
    if (!sandbox) fishParts.push('BENCH_SANDBOX=0');
    if (isEleme) fishParts.push('CASES=eleme');
    else if (!isAllCases && selectedCases.length > 0) {
      fishParts.push(`CASES="${selectedCases.join(' ')}"`);
    }
    if (selectedModels.length > 0 && selectedModels.length < profiles.length) {
      fishParts.push(`MODELS="${selectedModels.join(' ')}"`);
    }
    const fishCmd = `${fishParts.length > 0 ? fishParts.join(' ') + ' ' : ''}fish scripts/gece.fish ${runsCount}${
      resumeBatchId.trim() ? ` ${resumeBatchId.trim()}` : ''
    }`;

    return { pyCmd, fishCmd };
  }, [selectedModels, selectedCases, profiles.length, cases, runsCount, resumeBatchId, sandbox]);

  const copyCommand = async (type: 'py' | 'fish', text: string) => {
    await navigator.clipboard.writeText(text);
    setCopiedCmd(type);
    setTimeout(() => setCopiedCmd(null), 1500);
  };

  const handleStartBench = async () => {
    setStartError('');
    const res = await fetch('/api/bench/start', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        models: selectedModels,
        cases: selectedCases,
        runs: runsCount,
        resumeBatchId,
        sandbox,
        baseUrl,
        startupTimeoutS,
        executionMode: localRunnerAvailable ? 'auto' : 'simulate',
      }),
    });
    const data = await res.json();
    if (!res.ok) {
      setStartError(data.error || 'Koşu başlatılamadı.');
      return;
    }
    const createdJob: BenchJob = data.job;
    setJobs((prev) => [createdJob, ...prev]);
    setActiveJobId(createdJob.id);
    setLiveLogs(createdJob.logs);
  };

  const handleStopBench = async () => {
    if (!activeJobId) return;
    await fetch(`/api/bench/jobs/${encodeURIComponent(activeJobId)}/stop`, { method: 'POST' });
  };

  const filteredLogs = useMemo(() => {
    if (logFilter === 'metrics') {
      return liveLogs.filter((l) => l.level === 'metric' || l.level === 'pass' || l.source === 'update_leaderboard.py');
    }
    if (logFilter === 'alerts') {
      return liveLogs.filter((l) => l.level === 'warn' || l.level === 'error');
    }
    return liveLogs;
  }, [liveLogs, logFilter]);

  const isRunning = activeJob?.status === 'running';
  const progressPct =
    activeJob && activeJob.total_tasks > 0
      ? Math.round((activeJob.completed_tasks / activeJob.total_tasks) * 100)
      : 0;

  return (
    <div className="space-y-6">
      {/* Top Run Action Bar */}
      <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4 pb-5 border-b border-zinc-200">
        <div>
          <h2 className="text-lg font-semibold text-zinc-900">
            Benchmark Koşusu Başlat (run_bench.py)
          </h2>
          <p className="text-sm text-zinc-600 mt-1">
            Seçili modellerin güncel <code className="font-mono text-xs">ctx</code>,{' '}
            <code className="font-mono text-xs">kv</code>,{' '}
            <code className="font-mono text-xs">maxTokens</code> ve{' '}
            <code className="font-mono text-xs">sampling</code> ayarları koşu kaydına otomatik işlenir.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <button
            type="button"
            onClick={() => setShowSettingsDrawer(!showSettingsDrawer)}
            className="inline-flex items-center gap-1.5 px-3 py-2 text-sm font-medium text-zinc-700 bg-white border border-zinc-300 rounded-md hover:bg-zinc-50"
          >
            <SlidersHorizontal className="w-4 h-4" />
            {showSettingsDrawer ? 'Ayarları Gizle' : 'Koşu Ayarları'}
          </button>

          {isRunning ? (
            <button
              type="button"
              onClick={handleStopBench}
              className="inline-flex items-center gap-2 px-4 py-2 text-sm font-medium text-white bg-red-700 rounded-md hover:bg-red-800"
            >
              <Square className="w-4 h-4 fill-current" />
              Koşuyu Durdur
            </button>
          ) : (
            <button
              type="button"
              onClick={handleStartBench}
              className="inline-flex items-center gap-2 px-4 py-2 text-sm font-medium text-white bg-zinc-900 rounded-md hover:bg-zinc-800"
            >
              <Play className="w-4 h-4 fill-current" />
              Run Bench ({selectedModels.length}×{selectedCases.length}×{runsCount})
            </button>
          )}
        </div>
      </div>

      {startError && (
        <div className="p-3 text-sm text-red-800 bg-red-50 border border-red-200 rounded-md">
          {startError}
        </div>
      )}

      {/* Main Layout: Run Settings Panel + Logs & Telemetry */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        {showSettingsDrawer && (
          <aside className="lg:col-span-5 bg-white border border-zinc-200 rounded-lg p-5 space-y-6">
            {/* Run parameters */}
            <div className="space-y-3 pb-5 border-b border-zinc-200">
              <h3 className="text-sm font-semibold text-zinc-900">Koşu Parametreleri</h3>
              <div className="grid grid-cols-2 gap-3">
                <label className="block">
                  <span className="text-xs font-medium text-zinc-700">Tekrar (--runs)</span>
                  <div className="mt-1 flex items-center gap-1">
                    {[1, 3, 5].map((n) => (
                      <button
                        key={n}
                        type="button"
                        onClick={() => setRunsCount(n)}
                        className={`px-2.5 py-1.5 text-xs font-mono rounded border ${
                          runsCount === n
                            ? 'bg-zinc-900 text-white border-zinc-900'
                            : 'bg-zinc-50 text-zinc-700 border-zinc-300 hover:bg-zinc-100'
                        }`}
                      >
                        n={n}
                      </button>
                    ))}
                    <input
                      type="number"
                      min={1}
                      max={10}
                      value={runsCount}
                      onChange={(e) => setRunsCount(Math.max(1, Number(e.target.value)))}
                      className="w-14 px-2 py-1.5 text-xs font-mono bg-zinc-50 border border-zinc-300 rounded"
                    />
                  </div>
                </label>

                <label className="block">
                  <span className="text-xs font-medium text-zinc-700">Devam (--resume batch)</span>
                  <input
                    type="text"
                    placeholder="20261213_070205"
                    value={resumeBatchId}
                    onChange={(e) => setResumeBatchId(e.target.value)}
                    className="mt-1 w-full px-2.5 py-1.5 text-xs font-mono bg-zinc-50 border border-zinc-300 rounded"
                  />
                </label>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <label className="block">
                  <span className="text-xs font-medium text-zinc-700">Çıkarım Sunucusu URL</span>
                  <input
                    type="text"
                    value={baseUrl}
                    onChange={(e) => setBaseUrl(e.target.value)}
                    className="mt-1 w-full px-2.5 py-1.5 text-xs font-mono bg-zinc-50 border border-zinc-300 rounded"
                  />
                </label>
                <label className="block">
                  <span className="text-xs font-medium text-zinc-700">Başlatma Timeout (s)</span>
                  <input
                    type="number"
                    value={startupTimeoutS}
                    onChange={(e) => setStartupTimeoutS(Number(e.target.value))}
                    className="mt-1 w-full px-2.5 py-1.5 text-xs font-mono bg-zinc-50 border border-zinc-300 rounded"
                  />
                </label>
              </div>

              <label className="flex items-center gap-2 text-xs text-zinc-700 pt-1 cursor-pointer">
                <input
                  type="checkbox"
                  checked={sandbox}
                  onChange={(e) => setSandbox(e.target.checked)}
                  className="rounded border-zinc-300 accent-zinc-900"
                />
                <span>
                  <code className="font-mono">BENCH_SANDBOX=1</code> (bwrap ile{' '}
                  <code className="font-mono">cases/</code>, <code className="font-mono">results/</code> ve{' '}
                  <code className="font-mono">.git</code> gizle)
                </span>
              </label>
            </div>

            {/* Model Selection */}
            <div className="space-y-2.5 pb-5 border-b border-zinc-200">
              <div className="flex items-center justify-between">
                <h3 className="text-sm font-semibold text-zinc-900">
                  Modeller ({selectedModels.length}/{profiles.length})
                </h3>
                <div className="flex gap-2 text-xs">
                  <button
                    type="button"
                    onClick={() => setSelectedModels(profiles.map((p) => p.name))}
                    className="text-zinc-600 hover:text-zinc-900 underline"
                  >
                    Tümü
                  </button>
                  <button
                    type="button"
                    onClick={() => setSelectedModels([])}
                    className="text-zinc-600 hover:text-zinc-900 underline"
                  >
                    Temizle
                  </button>
                </div>
              </div>
              <div className="space-y-1.5 max-h-56 overflow-y-auto pr-1">
                {profiles.map((p) => {
                  const checked = selectedModels.includes(p.name);
                  return (
                    <label
                      key={p.name}
                      className={`flex items-start gap-2.5 p-2 rounded border cursor-pointer transition-colors ${
                        checked ? 'bg-zinc-50 border-zinc-400' : 'border-zinc-200 hover:bg-zinc-50/50'
                      }`}
                    >
                      <input
                        type="checkbox"
                        checked={checked}
                        onChange={() => toggleModel(p.name)}
                        className="mt-0.5 accent-zinc-900"
                      />
                      <div className="min-w-0 flex-1">
                        <div className="font-mono text-xs font-medium text-zinc-900 truncate">
                          {p.name}
                        </div>
                        <div className="text-[11px] font-mono text-zinc-500 mt-0.5">
                          ctx {Number(p.max_context) / 1024}K · kv {p.kv_cache_quant} · maxTok{' '}
                          {p.max_tokens} · T={p.sampling.temperature}
                        </div>
                      </div>
                    </label>
                  );
                })}
              </div>
            </div>

            {/* Case Selection */}
            <div className="space-y-2.5">
              <div className="flex items-center justify-between">
                <h3 className="text-sm font-semibold text-zinc-900">
                  Senaryolar ({selectedCases.length}/{cases.length})
                </h3>
              </div>
              <div className="flex flex-wrap gap-1.5">
                {(['all', 'eleme', 'coding', 'daily', 'general'] as const).map((preset) => (
                  <button
                    key={preset}
                    type="button"
                    onClick={() => applyCasePreset(preset)}
                    className="px-2 py-1 text-xs font-medium text-zinc-700 bg-zinc-100 border border-zinc-200 rounded hover:bg-zinc-200"
                  >
                    {preset === 'all' ? 'Tümü (19)' : preset === 'eleme' ? 'Eleme (7)' : preset}
                  </button>
                ))}
                <button
                  type="button"
                  onClick={() => setSelectedCases([])}
                  className="px-2 py-1 text-xs text-zinc-500 hover:text-zinc-900"
                >
                  Temizle
                </button>
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-1.5 max-h-60 overflow-y-auto pr-1 pt-1">
                {cases.map((c) => {
                  const checked = selectedCases.includes(c.id);
                  return (
                    <label
                      key={c.id}
                      className={`flex items-center gap-2 px-2 py-1.5 rounded border text-xs cursor-pointer ${
                        checked ? 'bg-zinc-50 border-zinc-400' : 'border-zinc-200'
                      }`}
                    >
                      <input
                        type="checkbox"
                        checked={checked}
                        onChange={() => toggleCase(c.id)}
                        className="accent-zinc-900"
                      />
                      <span className="font-mono text-zinc-900 truncate" title={c.id}>
                        {c.id}
                      </span>
                    </label>
                  );
                })}
              </div>
            </div>
          </aside>
        )}

        {/* Right Side: CLI Preview + Live Stream Logs + Attempt Results */}
        <div className={`${showSettingsDrawer ? 'lg:col-span-7' : 'lg:col-span-12'} space-y-5`}>
          {/* CLI Command Generator */}
          <div className="bg-white border border-zinc-200 rounded-lg p-4 space-y-2.5">
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold uppercase tracking-wider text-zinc-500">
                Karşılık Gelen Yerel Komutlar
              </span>
              <span className="text-xs font-mono text-zinc-500">
                {localRunnerAvailable ? 'Yerel Python Runner Hazır' : 'Web Protokol Modu'}
              </span>
            </div>
            <div className="flex items-center justify-between gap-2 bg-zinc-900 text-zinc-100 rounded px-3 py-2 text-xs font-mono">
              <span className="overflow-x-auto whitespace-nowrap">{cliCommands.pyCmd}</span>
              <button
                type="button"
                onClick={() => copyCommand('py', cliCommands.pyCmd)}
                className="shrink-0 p-1 text-zinc-400 hover:text-white"
                title="Kopyala"
              >
                {copiedCmd === 'py' ? <Check className="w-4 h-4 text-emerald-400" /> : <Copy className="w-4 h-4" />}
              </button>
            </div>
            <div className="flex items-center justify-between gap-2 bg-zinc-100 text-zinc-800 border border-zinc-200 rounded px-3 py-1.5 text-xs font-mono">
              <span className="overflow-x-auto whitespace-nowrap">{cliCommands.fishCmd}</span>
              <button
                type="button"
                onClick={() => copyCommand('fish', cliCommands.fishCmd)}
                className="shrink-0 p-1 text-zinc-500 hover:text-zinc-900"
                title="Kopyala"
              >
                {copiedCmd === 'fish' ? <Check className="w-4 h-4 text-emerald-700" /> : <Copy className="w-4 h-4" />}
              </button>
            </div>
          </div>

          {/* Active Job Progress & Past Job Selector */}
          {jobs.length > 0 && (
            <div className="bg-white border border-zinc-200 rounded-lg p-4 space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div className="flex items-center gap-2">
                  <Terminal className="w-4 h-4 text-zinc-700" />
                  <select
                    value={activeJobId ?? ''}
                    onChange={(e) => setActiveJobId(e.target.value)}
                    className="text-xs font-mono bg-zinc-50 border border-zinc-300 rounded px-2.5 py-1.5"
                  >
                    {jobs.map((j) => (
                      <option key={j.id} value={j.id}>
                        Batch {j.batch_id} · {j.status} ({j.completed_tasks}/{j.total_tasks})
                      </option>
                    ))}
                  </select>
                </div>

                {activeJob && (
                  <div className="text-xs font-mono text-zinc-600">
                    {activeJob.current_task} · {progressPct}%
                  </div>
                )}
              </div>

              {activeJob && (
                <div className="w-full h-1.5 bg-zinc-200 rounded-full overflow-hidden">
                  <div
                    className={`h-full transition-all duration-300 ${
                      activeJob.status === 'failed' || activeJob.status === 'stopped'
                        ? 'bg-amber-600'
                        : 'bg-emerald-700'
                    }`}
                    style={{ width: `${progressPct}%` }}
                  />
                </div>
              )}
            </div>
          )}

          {/* Live Logs Console */}
          <div className="bg-zinc-950 border border-zinc-800 rounded-lg overflow-hidden">
            <div className="flex flex-wrap items-center justify-between gap-2 px-4 py-2.5 bg-zinc-900 border-b border-zinc-800">
              <span className="text-xs font-mono text-zinc-300">
                Koşu Günlükleri ({filteredLogs.length} satır)
              </span>
              <div className="flex items-center gap-1">
                {(['all', 'metrics', 'alerts'] as const).map((f) => (
                  <button
                    key={f}
                    type="button"
                    onClick={() => setLogFilter(f)}
                    className={`px-2 py-1 text-[11px] font-mono rounded ${
                      logFilter === f
                        ? 'bg-zinc-700 text-white'
                        : 'text-zinc-400 hover:text-zinc-200'
                    }`}
                  >
                    {f === 'all' ? 'Tümü' : f === 'metrics' ? 'Metrik & Skor' : 'Uyarı/Hata'}
                  </button>
                ))}
              </div>
            </div>

            <div className="p-4 h-96 overflow-y-auto font-mono text-xs space-y-1.5">
              {filteredLogs.length === 0 ? (
                <div className="text-zinc-500">
                  Henüz log yok. Sağ üstten &ldquo;Run Bench&rdquo; butonuna basarak seçili ayarlarla
                  koşu başlatabilirsiniz.
                </div>
              ) : (
                filteredLogs.map((l, idx) => {
                  const color =
                    l.level === 'pass'
                      ? 'text-emerald-400'
                      : l.level === 'error'
                      ? 'text-red-400'
                      : l.level === 'warn'
                      ? 'text-amber-300'
                      : l.level === 'metric'
                      ? 'text-sky-300'
                      : l.level === 'step'
                      ? 'text-zinc-100 font-semibold'
                      : l.level === 'tool'
                      ? 'text-violet-300'
                      : 'text-zinc-300';
                  return (
                    <div key={idx} className="leading-relaxed break-words">
                      <span className="text-zinc-500 mr-2">{l.ts}</span>
                      <span className="text-zinc-400 mr-2">[{l.source}]</span>
                      <span className={color}>{l.message}</span>
                    </div>
                  );
                })
              )}
              <div ref={logEndRef} />
            </div>
          </div>

          {/* Per-Attempt Telemetry Results Table for Active Job */}
          {activeJob && activeJob.results_summary.length > 0 && (
            <div className="bg-white border border-zinc-200 rounded-lg overflow-hidden">
              <div className="px-4 py-3 bg-zinc-50 border-b border-zinc-200 flex items-center justify-between">
                <h3 className="text-xs font-semibold uppercase tracking-wider text-zinc-600">
                  Deneme Telemetrisi (attempt_result.json)
                </h3>
                <span className="text-xs font-mono text-zinc-500">
                  {activeJob.results_summary.length} deneme
                </span>
              </div>
              <div className="overflow-x-auto max-h-72">
                <table className="w-full text-left border-collapse text-xs">
                  <thead>
                    <tr className="border-b border-zinc-200 bg-zinc-50/50 text-zinc-600">
                      <th className="py-2 px-3">Model</th>
                      <th className="py-2 px-3">Senaryo</th>
                      <th className="py-2 px-2 text-right">Run</th>
                      <th className="py-2 px-2 text-right">Skor</th>
                      <th className="py-2 px-2 text-right">Prefill</th>
                      <th className="py-2 px-2 text-right">Decode</th>
                      <th className="py-2 px-2 text-right">Compact</th>
                      <th className="py-2 px-2 text-right">Expert Hit</th>
                      <th className="py-2 px-3 text-right">Süre</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-zinc-200 font-mono tabular-nums">
                    {activeJob.results_summary.map((r, i) => (
                      <tr key={i}>
                        <td className="py-2 px-3 text-zinc-900">{r.model}</td>
                        <td className="py-2 px-3 text-zinc-700">{r.case_id}</td>
                        <td className="py-2 px-2 text-right text-zinc-500">#{r.run_index}</td>
                        <td
                          className={`py-2 px-2 text-right font-semibold ${
                            r.score >= 100
                              ? 'text-emerald-700'
                              : r.score > 0
                              ? 'text-amber-700'
                              : 'text-red-700'
                          }`}
                        >
                          {r.score}
                        </td>
                        <td className="py-2 px-2 text-right text-zinc-700">
                          {r.prefill_tok_s ?? '-'}
                        </td>
                        <td className="py-2 px-2 text-right text-zinc-900">
                          {r.decode_tok_s ?? '-'}
                        </td>
                        <td className="py-2 px-2 text-right text-zinc-600">{r.compactions}</td>
                        <td className="py-2 px-2 text-right text-zinc-600">
                          {r.expert_hit_pct !== null ? `${r.expert_hit_pct}%` : '-'}
                        </td>
                        <td className="py-2 px-3 text-right text-zinc-600">{r.elapsed_s}s</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
