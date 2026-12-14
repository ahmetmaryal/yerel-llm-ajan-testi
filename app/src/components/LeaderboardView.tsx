import { useState } from 'react';
import {
  ArrowDown,
  ArrowUp,
  ChevronDown,
  ChevronRight,
  Download,
  Plus,
  Upload,
  X,
} from 'lucide-react';
import type { BenchmarkCase, HarnessConfig, LeaderboardEntry } from '../types';

interface LeaderboardViewProps {
  dataset: 'current' | 'archive';
  onDatasetChange: (d: 'current' | 'archive') => void;
  entries: LeaderboardEntry[];
  harness: HarnessConfig | null;
  cases: BenchmarkCase[];
  onRunSaved: () => void;
}

type SortKey =
  | 'weighted_score'
  | 'pass_pct'
  | 'decode_tok_s'
  | 'prefill_tok_s'
  | 'coding_score'
  | 'daily_score'
  | 'general_score'
  | 'mean_elapsed_s';

export function LeaderboardView({
  dataset,
  onDatasetChange,
  entries,
  harness,
  cases,
  onRunSaved,
}: LeaderboardViewProps) {
  const [sortKey, setSortKey] = useState<SortKey>('weighted_score');
  const [sortDesc, setSortDesc] = useState(true);
  const [showAddRun, setShowAddRun] = useState(false);
  const [showImport, setShowImport] = useState(false);
  const [expandedRow, setExpandedRow] = useState<string | null>(null);

  // Import all_models.json state
  const [importBatchId, setImportBatchId] = useState('');
  const [importJson, setImportJson] = useState('');
  const [importMsg, setImportMsg] = useState('');

  // Form state for manual /metrics evaluation
  const [modelName, setModelName] = useState('custom-q4km-64k');
  const [kvQuant, setKvQuant] = useState('q8_0');
  const [ctx, setCtx] = useState('65536');
  const [maxTokens, setMaxTokens] = useState('8192');
  const [promptTokens, setPromptTokens] = useState('420000');
  const [reusedTokens, setReusedTokens] = useState('180000');
  const [promptMs, setPromptMs] = useState('920000');
  const [outputTokens, setOutputTokens] = useState('96000');
  const [decodeMs, setDecodeMs] = useState('1450000');
  const [caseScores, setCaseScores] = useState<Record<string, string>>(() => {
    const init: Record<string, string> = {};
    for (const c of cases) {
      if (!c.manual_review) init[c.shortCode] = '100';
    }
    init['02'] = '0';
    init['17'] = '75';
    return init;
  });
  const [evalResult, setEvalResult] = useState<{
    entry: LeaderboardEntry;
    saved: boolean;
  } | null>(null);
  const [formError, setFormError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const sorted = [...entries].sort((a, b) => {
    const av = a[sortKey] ?? -1;
    const bv = b[sortKey] ?? -1;
    return sortDesc ? Number(bv) - Number(av) : Number(av) - Number(bv);
  });

  const handleSort = (key: SortKey) => {
    if (sortKey === key) {
      setSortDesc(!sortDesc);
    } else {
      setSortKey(key);
      setSortDesc(key !== 'mean_elapsed_s');
    }
  };

  const topWeighted = [...entries].sort((a, b) => b.weighted_score - a.weighted_score)[0];
  const fastestDecode = [...entries].sort((a, b) => (b.decode_tok_s ?? 0) - (a.decode_tok_s ?? 0))[0];
  const scoredCases = cases.filter((c) => !c.manual_review);

  const handleEvaluate = async (save: boolean) => {
    setSubmitting(true);
    setFormError('');
    try {
      const numericCaseScores: Record<string, number | null> = {};
      for (const c of scoredCases) {
        const raw = caseScores[c.shortCode];
        numericCaseScores[c.shortCode] = raw === '' || raw === undefined ? null : Number(raw);
      }
      const res = await fetch('/api/runs/evaluate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          model: modelName,
          kv_quant: kvQuant,
          ctx,
          max_tokens: Number(maxTokens),
          metrics: {
            prompt_tokens: Number(promptTokens),
            reused: Number(reusedTokens),
            prompt_ms: Number(promptMs),
            output_tokens: Number(outputTokens),
            decode_ms: Number(decodeMs),
          },
          case_scores: numericCaseScores,
          save,
        }),
      });
      const data = await res.json();
      if (!res.ok) {
        setFormError(data.error || 'Hesaplama sırasında hata oluştu.');
      } else {
        setEvalResult({ entry: data.entry, saved: data.saved });
        if (data.saved) {
          onRunSaved();
        }
      }
    } catch {
      setFormError('Sunucu bağlantısı kurulamadı.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleImportAllModels = async () => {
    setImportMsg('');
    try {
      const parsed = JSON.parse(importJson);
      const res = await fetch('/api/results/import', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          batch_id: importBatchId.trim() || undefined,
          all_models: parsed,
        }),
      });
      const data = await res.json();
      if (!res.ok) {
        setImportMsg(data.error || 'İçe aktarım başarısız.');
      } else {
        setImportMsg(`İçe aktarıldı: ${data.importedModels.join(', ')}`);
        setShowImport(false);
        setImportJson('');
        onRunSaved();
      }
    } catch {
      setImportMsg('Geçersiz JSON formatı.');
    }
  };

  const handleFileUpload = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = () => {
      if (typeof reader.result === 'string') setImportJson(reader.result);
    };
    reader.readAsText(file);
  };

  const SortIcon = ({ col }: { col: SortKey }) => {
    if (sortKey !== col) return null;
    return sortDesc ? (
      <ArrowDown className="inline w-3.5 h-3.5 ml-1 text-zinc-900" />
    ) : (
      <ArrowUp className="inline w-3.5 h-3.5 ml-1 text-zinc-900" />
    );
  };

  return (
    <div className="space-y-8">
      {/* Top Toolbar */}
      <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4 pb-5 border-b border-zinc-200">
        <div className="flex flex-wrap items-center gap-2">
          <div className="inline-flex p-1 bg-zinc-100 rounded-md border border-zinc-200">
            <button
              type="button"
              onClick={() => onDatasetChange('current')}
              className={`px-3 py-1.5 text-sm font-medium rounded transition-colors ${
                dataset === 'current'
                  ? 'bg-white text-zinc-900 shadow-xs'
                  : 'text-zinc-600 hover:text-zinc-900'
              }`}
            >
              Güncel — Ryzen 5 5600 / RX 6700 XT
            </button>
            <button
              type="button"
              onClick={() => onDatasetChange('archive')}
              className={`px-3 py-1.5 text-sm font-medium rounded transition-colors ${
                dataset === 'archive'
                  ? 'bg-white text-zinc-900 shadow-xs'
                  : 'text-zinc-600 hover:text-zinc-900'
              }`}
            >
              Arşiv — 2026-12-08 (pi 0.73.1)
            </button>
          </div>
          {dataset === 'archive' && (
            <span className="text-xs text-amber-800 ml-2">
              Arşiv batchlerde prefill hızı eski log-parse yöntemiyle hesaplandığından şişkindir.
            </span>
          )}
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <a
            href="/api/export/leaderboard.md"
            download="LEADERBOARD.md"
            className="inline-flex items-center gap-1.5 px-3 py-2 text-sm font-medium text-zinc-700 bg-white border border-zinc-300 rounded-md hover:bg-zinc-50 transition-colors"
          >
            <Download className="w-4 h-4" />
            LEADERBOARD.md
          </a>
          {dataset === 'current' && (
            <>
              <button
                type="button"
                onClick={() => {
                  setShowImport(!showImport);
                  setShowAddRun(false);
                }}
                className="inline-flex items-center gap-1.5 px-3 py-2 text-sm font-medium text-zinc-700 bg-white border border-zinc-300 rounded-md hover:bg-zinc-50 transition-colors"
              >
                <Upload className="w-4 h-4" />
                all_models.json Yükle
              </button>
              <button
                type="button"
                onClick={() => {
                  setShowAddRun(!showAddRun);
                  setShowImport(false);
                }}
                className="inline-flex items-center gap-1.5 px-3.5 py-2 text-sm font-medium text-white bg-zinc-900 rounded-md hover:bg-zinc-800 transition-colors"
              >
                {showAddRun ? <X className="w-4 h-4" /> : <Plus className="w-4 h-4" />}
                {showAddRun ? 'Hesaplayıcıyı Kapat' : 'Koşu Hesapla / Ekle'}
              </button>
            </>
          )}
        </div>
      </div>

      {/* Key Metrics Strip */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6 pb-6 border-b border-zinc-200">
        <div>
          <p className="text-xs font-medium uppercase tracking-wider text-zinc-500">
            En Yüksek Ağırlıklı Skor
          </p>
          <p className="mt-1.5 text-2xl font-semibold tabular-nums text-zinc-900">
            {topWeighted ? `${topWeighted.weighted_score.toFixed(1)}` : '-'}
          </p>
          <p className="mt-1 text-xs font-mono text-zinc-600 truncate">
            {topWeighted?.model ?? '-'} · {topWeighted ? `${topWeighted.pass_pct}% pass` : ''}
          </p>
        </div>

        <div>
          <p className="text-xs font-medium uppercase tracking-wider text-zinc-500">
            En Hızlı Decode
          </p>
          <p className="mt-1.5 text-2xl font-semibold tabular-nums text-zinc-900">
            {fastestDecode?.decode_tok_s ? `${fastestDecode.decode_tok_s.toFixed(1)} t/s` : '-'}
          </p>
          <p className="mt-1 text-xs font-mono text-zinc-600 truncate">
            {fastestDecode?.model ?? '-'} · Prefill {fastestDecode?.prefill_tok_s ?? '-'} t/s
          </p>
        </div>

        <div>
          <p className="text-xs font-medium uppercase tracking-wider text-zinc-500">
            Ajan Koşucusu & Compaction
          </p>
          <p className="mt-1.5 text-lg font-semibold text-zinc-900">
            {harness ? `${harness.harness} ${harness.pi_version}` : 'pi-coding-agent'}
          </p>
          <p className="mt-1 text-xs font-mono text-zinc-600">
            reserveTokens {harness?.compaction.reserveTokens ?? 16384} · keepRecent{' '}
            {harness?.compaction.keepRecentTokens ?? 4096}
          </p>
        </div>

        <div>
          <p className="text-xs font-medium uppercase tracking-wider text-zinc-500">
            Değerlendirme Paketi
          </p>
          <p className="mt-1.5 text-2xl font-semibold tabular-nums text-zinc-900">
            {scoredCases.length} Otomatik + 1 Manuel
          </p>
          <p className="mt-1 text-xs text-zinc-600">
            {harness?.hardware_reference.cpu} · {harness?.hardware_reference.gpu}
          </p>
        </div>
      </div>

      {/* all_models.json Import Panel */}
      {showImport && (
        <section className="p-6 bg-white border border-zinc-200 rounded-lg space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-base font-semibold text-zinc-900">
                Gerçek Koşu Çıktısı İçe Aktar (results/&lt;batch&gt;/all_models.json)
              </h2>
              <p className="text-xs text-zinc-600 mt-0.5">
                Yerelde çalışan <code className="font-mono">run_bench.py</code> çıktısını yükleyerek
                liderlik tablosunu, matrisi ve Pareto analizini güncelleyin.
              </p>
            </div>
            <button
              type="button"
              onClick={() => setShowImport(false)}
              className="text-zinc-500 hover:text-zinc-900"
            >
              <X className="w-4 h-4" />
            </button>
          </div>
          <div className="flex flex-wrap items-center gap-3">
            <input
              type="text"
              placeholder="Batch ID (opsiyonel, ör. 20261214_010000)"
              value={importBatchId}
              onChange={(e) => setImportBatchId(e.target.value)}
              className="px-3 py-1.5 text-xs font-mono bg-zinc-50 border border-zinc-300 rounded w-64"
            />
            <input type="file" accept=".json" onChange={handleFileUpload} className="text-xs" />
          </div>
          <textarea
            rows={6}
            placeholder='{"groot-64k": {"model": "groot-64k", "engine": {...}, "throughput": {...}, "cases": [...]}}'
            value={importJson}
            onChange={(e) => setImportJson(e.target.value)}
            className="w-full p-3 text-xs font-mono bg-zinc-50 border border-zinc-300 rounded"
          />
          {importMsg && <p className="text-xs text-zinc-800">{importMsg}</p>}
          <button
            type="button"
            onClick={handleImportAllModels}
            className="px-4 py-2 text-sm font-medium text-white bg-zinc-900 rounded hover:bg-zinc-800"
          >
            Tabloya İçe Aktar
          </button>
        </section>
      )}

      {/* Interactive Run Evaluator / Adder */}
      {showAddRun && (
        <section className="p-6 bg-white border border-zinc-200 rounded-lg space-y-5">
          <div>
            <h2 className="text-base font-semibold text-zinc-900">
              Yeni Koşu Değerlendirici (/metrics & Ağırlıklı Skor)
            </h2>
            <p className="mt-1 text-sm text-zinc-600">
              Sunucu <code className="font-mono text-xs">/metrics</code> sayaçları ve senaryo
              puanlarıyla <code className="font-mono text-xs">update_leaderboard.py</code> formülünü
              canlı hesaplayın.
            </p>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-4 gap-4">
            <label className="block">
              <span className="text-xs font-medium text-zinc-700">Model Profil Adı</span>
              <input
                type="text"
                value={modelName}
                onChange={(e) => setModelName(e.target.value)}
                className="mt-1 w-full px-3 py-2 text-sm font-mono bg-zinc-50 border border-zinc-300 rounded-md"
              />
            </label>
            <label className="block">
              <span className="text-xs font-medium text-zinc-700">KV Cache Quant</span>
              <input
                type="text"
                value={kvQuant}
                onChange={(e) => setKvQuant(e.target.value)}
                className="mt-1 w-full px-3 py-2 text-sm font-mono bg-zinc-50 border border-zinc-300 rounded-md"
              />
            </label>
            <label className="block">
              <span className="text-xs font-medium text-zinc-700">Context Penceresi</span>
              <input
                type="text"
                value={ctx}
                onChange={(e) => setCtx(e.target.value)}
                className="mt-1 w-full px-3 py-2 text-sm font-mono bg-zinc-50 border border-zinc-300 rounded-md"
              />
            </label>
            <label className="block">
              <span className="text-xs font-medium text-zinc-700">maxTokens</span>
              <input
                type="number"
                value={maxTokens}
                onChange={(e) => setMaxTokens(e.target.value)}
                className="mt-1 w-full px-3 py-2 text-sm font-mono bg-zinc-50 border border-zinc-300 rounded-md"
              />
            </label>
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-5 gap-3">
            <label className="block">
              <span className="text-xs font-medium text-zinc-700">prompt_tokens</span>
              <input
                type="number"
                value={promptTokens}
                onChange={(e) => setPromptTokens(e.target.value)}
                className="mt-1 w-full px-2.5 py-1.5 text-sm font-mono bg-zinc-50 border border-zinc-300 rounded-md"
              />
            </label>
            <label className="block">
              <span className="text-xs font-medium text-zinc-700">reused (cache)</span>
              <input
                type="number"
                value={reusedTokens}
                onChange={(e) => setReusedTokens(e.target.value)}
                className="mt-1 w-full px-2.5 py-1.5 text-sm font-mono bg-zinc-50 border border-zinc-300 rounded-md"
              />
            </label>
            <label className="block">
              <span className="text-xs font-medium text-zinc-700">prompt_ms</span>
              <input
                type="number"
                value={promptMs}
                onChange={(e) => setPromptMs(e.target.value)}
                className="mt-1 w-full px-2.5 py-1.5 text-sm font-mono bg-zinc-50 border border-zinc-300 rounded-md"
              />
            </label>
            <label className="block">
              <span className="text-xs font-medium text-zinc-700">output_tokens</span>
              <input
                type="number"
                value={outputTokens}
                onChange={(e) => setOutputTokens(e.target.value)}
                className="mt-1 w-full px-2.5 py-1.5 text-sm font-mono bg-zinc-50 border border-zinc-300 rounded-md"
              />
            </label>
            <label className="block">
              <span className="text-xs font-medium text-zinc-700">decode_ms</span>
              <input
                type="number"
                value={decodeMs}
                onChange={(e) => setDecodeMs(e.target.value)}
                className="mt-1 w-full px-2.5 py-1.5 text-sm font-mono bg-zinc-50 border border-zinc-300 rounded-md"
              />
            </label>
          </div>

          <div>
            <p className="text-xs font-medium text-zinc-700 mb-2">
              Senaryo Puanları (0–100, boş bırakılanlar kapsam dışı sayılır)
            </p>
            <div className="grid grid-cols-3 sm:grid-cols-6 md:grid-cols-9 gap-2">
              {scoredCases.map((c) => (
                <label key={c.id} className="block">
                  <span className="text-[11px] font-mono text-zinc-600">
                    {c.shortCode} (w={c.weight})
                  </span>
                  <input
                    type="number"
                    min={0}
                    max={100}
                    value={caseScores[c.shortCode] ?? ''}
                    onChange={(e) =>
                      setCaseScores((prev) => ({ ...prev, [c.shortCode]: e.target.value }))
                    }
                    className="mt-0.5 w-full px-2 py-1 text-xs font-mono bg-zinc-50 border border-zinc-300 rounded"
                  />
                </label>
              ))}
            </div>
          </div>

          {formError && <p className="text-sm text-red-700">{formError}</p>}

          <div className="flex flex-wrap items-center gap-3">
            <button
              type="button"
              disabled={submitting}
              onClick={() => handleEvaluate(false)}
              className="px-4 py-2 text-sm font-medium text-zinc-900 bg-zinc-100 border border-zinc-300 rounded-md hover:bg-zinc-200 disabled:opacity-50"
            >
              Önizleme Hesapla
            </button>
            <button
              type="button"
              disabled={submitting}
              onClick={() => handleEvaluate(true)}
              className="px-4 py-2 text-sm font-medium text-white bg-zinc-900 rounded-md hover:bg-zinc-800 disabled:opacity-50"
            >
              Liderlik Tablosuna Kaydet
            </button>

            {evalResult && (
              <div className="text-sm text-zinc-700 font-mono">
                Ağırlıklı: <strong>{evalResult.entry.weighted_score}</strong> · Coding:{' '}
                {evalResult.entry.coding_score ?? '-'} · Daily:{' '}
                {evalResult.entry.daily_score ?? '-'} · General:{' '}
                {evalResult.entry.general_score ?? '-'} · Prefill:{' '}
                {evalResult.entry.prefill_tok_s ?? '-'} t/s · Decode:{' '}
                {evalResult.entry.decode_tok_s ?? '-'} t/s
                {evalResult.saved ? ' (Kaydedildi)' : ''}
              </div>
            )}
          </div>
        </section>
      )}

      {/* Main Leaderboard Table */}
      <div className="bg-white border border-zinc-200 rounded-lg overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="border-b border-zinc-200 bg-zinc-50/70 text-xs font-medium text-zinc-600">
                <th className="py-3 px-4">Model (Detay için satıra tıkla)</th>
                <th className="py-3 px-3">Tarih / Kapsama</th>
                <th className="py-3 px-3">KV / Ctx / maxTok</th>
                <th
                  onClick={() => handleSort('prefill_tok_s')}
                  className="py-3 px-3 text-right cursor-pointer hover:text-zinc-900 select-none"
                >
                  Prefill (t/s)
                  <SortIcon col="prefill_tok_s" />
                </th>
                <th
                  onClick={() => handleSort('decode_tok_s')}
                  className="py-3 px-3 text-right cursor-pointer hover:text-zinc-900 select-none"
                >
                  Decode (t/s)
                  <SortIcon col="decode_tok_s" />
                </th>
                <th
                  onClick={() => handleSort('pass_pct')}
                  className="py-3 px-3 text-right cursor-pointer hover:text-zinc-900 select-none"
                >
                  Pass Rate
                  <SortIcon col="pass_pct" />
                </th>
                <th
                  onClick={() => handleSort('weighted_score')}
                  className="py-3 px-3 text-right cursor-pointer hover:text-zinc-900 select-none"
                >
                  Ağırlıklı
                  <SortIcon col="weighted_score" />
                </th>
                <th
                  onClick={() => handleSort('coding_score')}
                  className="py-3 px-3 text-right cursor-pointer hover:text-zinc-900 select-none"
                >
                  Coding
                  <SortIcon col="coding_score" />
                </th>
                <th
                  onClick={() => handleSort('daily_score')}
                  className="py-3 px-3 text-right cursor-pointer hover:text-zinc-900 select-none"
                >
                  Daily
                  <SortIcon col="daily_score" />
                </th>
                <th
                  onClick={() => handleSort('general_score')}
                  className="py-3 px-3 text-right cursor-pointer hover:text-zinc-900 select-none"
                >
                  General
                  <SortIcon col="general_score" />
                </th>
                <th
                  onClick={() => handleSort('mean_elapsed_s')}
                  className="py-3 px-4 text-right cursor-pointer hover:text-zinc-900 select-none"
                >
                  Ort. Süre
                  <SortIcon col="mean_elapsed_s" />
                </th>
              </tr>
            </thead>
            <tbody className="divide-y divide-zinc-200 text-sm">
              {sorted.map((r, idx) => {
                const rowKey = `${r.batch_id}-${r.model}-${idx}`;
                const isExpanded = expandedRow === rowKey;
                return (
                  <>
                    <tr
                      key={rowKey}
                      onClick={() => setExpandedRow(isExpanded ? null : rowKey)}
                      className="hover:bg-zinc-50/80 transition-colors cursor-pointer"
                    >
                      <td className="py-3.5 px-4">
                        <div className="flex items-center gap-1.5 font-mono font-medium text-zinc-900">
                          {isExpanded ? (
                            <ChevronDown className="w-3.5 h-3.5 text-zinc-500 shrink-0" />
                          ) : (
                            <ChevronRight className="w-3.5 h-3.5 text-zinc-400 shrink-0" />
                          )}
                          <span>{r.model}</span>
                        </div>
                        <div className="text-xs text-zinc-500 mt-0.5 pl-5">{r.sampling}</div>
                      </td>
                      <td className="py-3.5 px-3 text-xs text-zinc-600 tabular-nums whitespace-nowrap">
                        <div>{r.date}</div>
                        <div className="text-zinc-500">
                          {r.covered}/{r.n_scored_total} senaryo
                        </div>
                      </td>
                      <td className="py-3.5 px-3 text-xs font-mono text-zinc-700 whitespace-nowrap">
                        {r.kv_quant} · {Number(r.ctx) / 1024}K · {r.max_tokens ?? 8192}
                      </td>
                      <td className="py-3.5 px-3 text-right font-mono tabular-nums text-zinc-700">
                        {r.prefill_tok_s !== null ? r.prefill_tok_s.toFixed(1) : '-'}
                      </td>
                      <td className="py-3.5 px-3 text-right font-mono tabular-nums font-medium text-zinc-900">
                        {r.decode_tok_s !== null ? r.decode_tok_s.toFixed(1) : '-'}
                      </td>
                      <td className="py-3.5 px-3 text-right font-mono tabular-nums text-zinc-700 whitespace-nowrap">
                        {r.passed}/{r.total_attempts} ({r.pass_pct}%)
                      </td>
                      <td className="py-3.5 px-3 text-right">
                        <div className="inline-flex flex-col items-end gap-1">
                          <span className="font-mono font-semibold tabular-nums text-zinc-900">
                            {r.weighted_score.toFixed(1)}
                          </span>
                          <div className="w-16 h-1.5 bg-zinc-200 rounded-full overflow-hidden">
                            <div
                              className="h-full bg-emerald-700"
                              style={{
                                width: `${Math.min(100, Math.max(0, r.weighted_score))}%`,
                              }}
                            />
                          </div>
                        </div>
                      </td>
                      <td className="py-3.5 px-3 text-right font-mono tabular-nums text-zinc-700">
                        {r.coding_score !== null ? r.coding_score.toFixed(1) : '-'}
                      </td>
                      <td className="py-3.5 px-3 text-right font-mono tabular-nums text-zinc-700">
                        {r.daily_score !== null ? r.daily_score.toFixed(1) : '-'}
                      </td>
                      <td className="py-3.5 px-3 text-right font-mono tabular-nums text-zinc-700">
                        {r.general_score !== null ? r.general_score.toFixed(1) : '-'}
                      </td>
                      <td className="py-3.5 px-4 text-right font-mono tabular-nums text-zinc-600 whitespace-nowrap">
                        {r.mean_elapsed_s.toFixed(1)}s
                      </td>
                    </tr>
                    {isExpanded && (
                      <tr key={`${rowKey}-detail`} className="bg-zinc-50/70">
                        <td colSpan={11} className="px-6 py-4 text-xs text-zinc-700">
                          <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 font-mono">
                            <div>
                              <span className="text-zinc-500 block">Batch ID</span>
                              <span>{r.batch_id}</span>
                            </div>
                            <div>
                              <span className="text-zinc-500 block">Ort. Out / Toplam Token</span>
                              <span>
                                {Math.round(r.mean_output_tokens)} / {Math.round(r.mean_tokens)}
                              </span>
                            </div>
                            <div>
                              <span className="text-zinc-500 block">Ort. Compaction</span>
                              <span>{r.mean_compactions}</span>
                            </div>
                            <div>
                              <span className="text-zinc-500 block">Ham Ortalama</span>
                              <span>{r.mean_score.toFixed(2)}</span>
                            </div>
                          </div>
                          {r.settings_snapshot && (
                            <div className="mt-3 pt-3 border-t border-zinc-200 font-mono text-[11px] text-zinc-600">
                              Kayıtlı Ayar Anlık Görüntüsü: backend={r.settings_snapshot.backend} ·
                              ctx={r.settings_snapshot.max_context} · kv=
                              {r.settings_snapshot.kv_cache_quant}
                              {r.settings_snapshot.kv_whole ? ' (--kv-whole)' : ''} · maxTokens=
                              {r.settings_snapshot.max_tokens} · threads=
                              {r.settings_snapshot.threads ?? '-'} · prompt_batch=
                              {r.settings_snapshot.prompt_batch ?? '-'} · expert_swaps=
                              {r.settings_snapshot.expert_swaps ?? '-'} · reserveTokens=
                              {r.settings_snapshot.compaction.reserveTokens} · sandbox=
                              {r.settings_snapshot.sandbox ? '1' : '0'}
                              {r.system_probe?.expert_hit_pct !== null &&
                                r.system_probe?.expert_hit_pct !== undefined &&
                                ` · expert_hit=${r.system_probe.expert_hit_pct}%`}
                            </div>
                          )}
                        </td>
                      </tr>
                    )}
                  </>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>

      {/* Hardware & Methodology Notes */}
      {harness?.hardware_reference && (
        <div className="pt-2 space-y-2">
          <h3 className="text-sm font-semibold text-zinc-900">
            Ölçüm ve Koşu Notları ({harness.hardware_reference.engine}, commit{' '}
            {harness.hardware_reference.commit})
          </h3>
          <ul className="space-y-1.5 text-sm text-zinc-600 list-disc pl-5">
            {harness.hardware_reference.notes.map((note, i) => (
              <li key={i}>{note}</li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}
