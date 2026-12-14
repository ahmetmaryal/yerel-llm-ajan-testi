import { useCallback, useEffect, useState } from 'react';
import { CasesCatalogView } from './components/CasesCatalogView';
import { LeaderboardView } from './components/LeaderboardView';
import { MatrixView } from './components/MatrixView';
import { ModelsSettingsView } from './components/ModelsSettingsView';
import { ParetoView } from './components/ParetoView';
import { RunBenchView } from './components/RunBenchView';
import type {
  AblationRow,
  BenchmarkCase,
  HarnessConfig,
  LeaderboardEntry,
  ManualReviewEntry,
  ModelProfile,
  ParetoRow,
} from './types';

type TabKey = 'run' | 'models' | 'leaderboard' | 'matrix' | 'pareto' | 'cases';

interface MatrixPayload {
  cases: BenchmarkCase[];
  rows: Array<{
    model: string;
    batch_id: string;
    mean_score: number;
    weighted_score: number;
    covered: number;
    n_scored_total: number;
    scores: Record<string, number | null>;
  }>;
  ablation: AblationRow[];
  manualReviews: ManualReviewEntry[];
}

export default function App() {
  const [tab, setTab] = useState<TabKey>('run');
  const [dataset, setDataset] = useState<'current' | 'archive'>('current');
  const [cases, setCases] = useState<BenchmarkCase[]>([]);
  const [leaderboard, setLeaderboard] = useState<LeaderboardEntry[]>([]);
  const [harness, setHarness] = useState<HarnessConfig | null>(null);
  const [localRunnerAvailable, setLocalRunnerAvailable] = useState(false);
  const [matrix, setMatrix] = useState<MatrixPayload | null>(null);
  const [pareto, setPareto] = useState<{
    rows: ParetoRow[];
    screenCaseIds: string[];
    freedGb: number;
  }>({ rows: [], screenCaseIds: [], freedGb: 0 });
  const [tolScore, setTolScore] = useState(5);
  const [tolSpeedPct, setTolSpeedPct] = useState(10);
  const [profiles, setProfiles] = useState<ModelProfile[]>([]);
  const [loading, setLoading] = useState(true);

  const fetchCasesAndProfiles = useCallback(async () => {
    const [casesRes, configsRes] = await Promise.all([
      fetch('/api/cases'),
      fetch('/api/configs'),
    ]);
    if (casesRes.ok) {
      const cData = await casesRes.json();
      setCases(cData.cases ?? []);
    }
    if (configsRes.ok) {
      const cfgData = await configsRes.json();
      setProfiles(cfgData.profiles ?? []);
      setHarness(cfgData.harness ?? null);
      setLocalRunnerAvailable(Boolean(cfgData.localRunnerAvailable));
    }
  }, []);

  const fetchDatasetData = useCallback(async (ds: 'current' | 'archive') => {
    const [lbRes, mxRes] = await Promise.all([
      fetch(`/api/leaderboard?dataset=${ds}`),
      fetch(`/api/matrix?dataset=${ds}`),
    ]);
    if (lbRes.ok) {
      const lbData = await lbRes.json();
      setLeaderboard(lbData.entries ?? []);
    }
    if (mxRes.ok) {
      const mxData = await mxRes.json();
      setMatrix(mxData);
    }
  }, []);

  const fetchPareto = useCallback(async (ts: number, tsp: number) => {
    const res = await fetch(`/api/pareto?tolScore=${ts}&tolSpeedPct=${tsp}`);
    if (res.ok) {
      const data = await res.json();
      setPareto({
        rows: data.rows ?? [],
        screenCaseIds: data.screenCaseIds ?? [],
        freedGb: data.freedGb ?? 0,
      });
    }
  }, []);

  useEffect(() => {
    Promise.all([
      fetchCasesAndProfiles(),
      fetchDatasetData(dataset),
      fetchPareto(tolScore, tolSpeedPct),
    ]).finally(() => setLoading(false));
  }, [fetchCasesAndProfiles, fetchDatasetData, fetchPareto, dataset, tolScore, tolSpeedPct]);

  const handleRefreshAll = () => {
    fetchCasesAndProfiles();
    fetchDatasetData(dataset);
    fetchPareto(tolScore, tolSpeedPct);
  };

  const navItems: Array<{ key: TabKey; label: string }> = [
    { key: 'run', label: 'Run Bench' },
    { key: 'models', label: 'Modeller & Ayarlar' },
    { key: 'leaderboard', label: 'Liderlik Tablosu' },
    { key: 'matrix', label: 'Senaryo Matrisi' },
    { key: 'pareto', label: 'Pareto Eleme' },
    { key: 'cases', label: '19 Senaryo' },
  ];

  return (
    <div className="min-h-screen flex flex-col">
      <header className="border-b border-zinc-200 bg-white">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 pt-6 pb-0">
          <div className="flex flex-col md:flex-row md:items-baseline md:justify-between gap-2 pb-5">
            <div>
              <h1 className="text-2xl font-semibold tracking-tight text-zinc-900">
                Yerel Ajan Ölçütü
              </h1>
              <p className="text-sm text-zinc-600 mt-1">
                Yerel LLM ajanlarının model ayar yönetimi, koşu orkestrasyonu ve deterministik liderlik
                panosu
              </p>
            </div>
            <div className="text-xs font-mono text-zinc-500">
              yerel-llm-ajan-testi · {profiles.length} profil · {cases.length} senaryo
            </div>
          </div>

          <nav className="flex items-center gap-6 overflow-x-auto -mb-px" aria-label="Ana Menü">
            {navItems.map((item) => {
              const active = tab === item.key;
              return (
                <button
                  key={item.key}
                  type="button"
                  onClick={() => setTab(item.key)}
                  className={`py-3 text-sm font-medium whitespace-nowrap border-b-2 transition-colors ${
                    active
                      ? 'border-zinc-900 text-zinc-900'
                      : 'border-transparent text-zinc-500 hover:text-zinc-900 hover:border-zinc-300'
                  }`}
                >
                  {item.label}
                </button>
              );
            })}
          </nav>
        </div>
      </header>

      <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {loading ? (
          <div className="py-12 text-sm text-zinc-500">Veriler yükleniyor...</div>
        ) : (
          <>
            {tab === 'run' && (
              <RunBenchView
                profiles={profiles}
                cases={cases}
                harness={harness}
                localRunnerAvailable={localRunnerAvailable}
                onJobCompleted={handleRefreshAll}
              />
            )}
            {tab === 'models' && (
              <ModelsSettingsView
                harness={harness}
                profiles={profiles}
                onUpdated={handleRefreshAll}
              />
            )}
            {tab === 'leaderboard' && (
              <LeaderboardView
                dataset={dataset}
                onDatasetChange={setDataset}
                entries={leaderboard}
                harness={harness}
                cases={cases}
                onRunSaved={handleRefreshAll}
              />
            )}
            {tab === 'matrix' && matrix && (
              <MatrixView
                dataset={dataset}
                onDatasetChange={setDataset}
                cases={matrix.cases}
                rows={matrix.rows}
                ablation={matrix.ablation}
                manualReviews={matrix.manualReviews}
                onManualReviewUpdated={() => fetchDatasetData(dataset)}
              />
            )}
            {tab === 'pareto' && (
              <ParetoView
                rows={pareto.rows}
                screenCaseIds={pareto.screenCaseIds}
                freedGb={pareto.freedGb}
                tolScore={tolScore}
                tolSpeedPct={tolSpeedPct}
                profiles={profiles}
                onToleranceChange={(ts, tsp) => {
                  setTolScore(ts);
                  setTolSpeedPct(tsp);
                }}
                onSizeUpdated={handleRefreshAll}
              />
            )}
            {tab === 'cases' && <CasesCatalogView cases={cases} />}
          </>
        )}
      </main>
    </div>
  );
}
