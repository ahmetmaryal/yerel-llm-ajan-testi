import { useState } from 'react';
import { Check, Pencil } from 'lucide-react';
import type { AblationRow, BenchmarkCase, ManualReviewEntry } from '../types';

interface MatrixRow {
  model: string;
  batch_id: string;
  mean_score: number;
  weighted_score: number;
  covered: number;
  n_scored_total: number;
  scores: Record<string, number | null>;
}

interface MatrixViewProps {
  dataset: 'current' | 'archive';
  onDatasetChange: (d: 'current' | 'archive') => void;
  cases: BenchmarkCase[];
  rows: MatrixRow[];
  ablation: AblationRow[];
  manualReviews: ManualReviewEntry[];
  onManualReviewUpdated: () => void;
}

function cellTone(val: number | null | undefined): string {
  if (val === null || val === undefined) return 'text-zinc-400 bg-transparent';
  if (val >= 100) return 'text-emerald-900 bg-emerald-50 font-semibold';
  if (val >= 70) return 'text-amber-900 bg-amber-50 font-medium';
  if (val > 0) return 'text-orange-900 bg-orange-50 font-medium';
  return 'text-red-800 bg-red-50 font-medium';
}

export function MatrixView({
  dataset,
  onDatasetChange,
  cases,
  rows,
  ablation,
  manualReviews,
  onManualReviewUpdated,
}: MatrixViewProps) {
  const [editingId, setEditingId] = useState<string | null>(null);
  const [editScore, setEditScore] = useState<string>('');
  const [editNote, setEditNote] = useState<string>('');
  const [saving, setSaving] = useState(false);

  const startEdit = (item: ManualReviewEntry) => {
    setEditingId(item.id);
    setEditScore(item.score !== null ? String(item.score) : '');
    setEditNote(item.note);
  };

  const saveEdit = async (id: string) => {
    setSaving(true);
    try {
      const res = await fetch('/api/manual-reviews', {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          id,
          score: editScore === '' ? null : Number(editScore),
          note: editNote,
        }),
      });
      if (res.ok) {
        setEditingId(null);
        onManualReviewUpdated();
      }
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-10">
      {/* Header & Dataset Switch */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 pb-5 border-b border-zinc-200">
        <div>
          <h2 className="text-lg font-semibold text-zinc-900">
            Senaryo Bazlı Skor Matrisi (18 Otomatik Senaryo)
          </h2>
          <p className="text-sm text-zinc-600 mt-1">
            Manuel inceleme gerektiren 18_voxel_pagoda_3d genel ortalamaya dahil edilmez.
          </p>
        </div>
        <div className="inline-flex p-1 bg-zinc-100 rounded-md border border-zinc-200 self-start">
          <button
            type="button"
            onClick={() => onDatasetChange('current')}
            className={`px-3 py-1.5 text-sm font-medium rounded transition-colors ${
              dataset === 'current'
                ? 'bg-white text-zinc-900 shadow-xs'
                : 'text-zinc-600 hover:text-zinc-900'
            }`}
          >
            Güncel Batch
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
            Arşiv (pi 0.73.1)
          </button>
        </div>
      </div>

      {/* 18-case Matrix Table */}
      <div className="bg-white border border-zinc-200 rounded-lg overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full border-collapse text-xs">
            <thead>
              <tr className="border-b border-zinc-200 bg-zinc-50 text-zinc-600">
                <th className="py-3 px-4 text-left font-medium sticky left-0 bg-zinc-50 z-10 min-w-[220px]">
                  Model
                </th>
                {cases.map((c) => (
                  <th
                    key={c.id}
                    title={`${c.id} (${c.suite}, w=${c.weight})`}
                    className="py-3 px-2 text-center font-mono font-medium"
                  >
                    {c.shortCode}
                  </th>
                ))}
                <th className="py-3 px-4 text-right font-medium whitespace-nowrap">Ort. Skor</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-zinc-200">
              {rows.map((row) => (
                <tr key={`${row.batch_id}-${row.model}`} className="hover:bg-zinc-50/60">
                  <td className="py-3 px-4 font-mono font-medium text-zinc-900 sticky left-0 bg-white border-r border-zinc-100">
                    {row.model}
                  </td>
                  {cases.map((c) => {
                    const val = row.scores[c.shortCode] ?? row.scores[c.id];
                    const formatted =
                      val === null || val === undefined
                        ? '-'
                        : Number.isInteger(val)
                        ? String(val)
                        : val.toFixed(1);
                    return (
                      <td
                        key={c.id}
                        className={`py-3 px-2 text-center font-mono tabular-nums border-l border-zinc-100 ${cellTone(
                          val
                        )}`}
                        title={`${row.model} · ${c.id}: ${formatted}`}
                      >
                        {formatted}
                      </td>
                    );
                  })}
                  <td className="py-3 px-4 text-right font-mono tabular-nums whitespace-nowrap border-l border-zinc-200">
                    <span className="font-semibold text-zinc-900">
                      {row.mean_score.toFixed(1)}
                    </span>{' '}
                    <span className="text-zinc-500">
                      ({row.covered}/{row.n_scored_total})
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Case Legend */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-x-8 gap-y-1.5 text-xs text-zinc-600 pt-1">
        {cases.map((c) => (
          <div key={c.id} className="flex items-baseline gap-2 py-0.5">
            <span className="font-mono font-semibold text-zinc-900 w-6">{c.shortCode}</span>
            <span className="font-mono text-zinc-800">{c.id}</span>
            <span className="text-zinc-400">·</span>
            <span>
              {c.suite} (w={c.weight})
            </span>
          </div>
        ))}
      </div>

      {/* Manual Review Section (18_voxel_pagoda_3d) */}
      <section className="pt-6 border-t border-zinc-200 space-y-4">
        <div>
          <h3 className="text-base font-semibold text-zinc-900">
            Manuel İnceleme Senaryosu: 18_voxel_pagoda_3d
          </h3>
          <p className="text-sm text-zinc-600 mt-1">
            Three.js 3B sahne üretimi çıktıları öznel olarak puanlanır ve genel ağırlıklı skora katılmaz.
          </p>
        </div>

        <div className="bg-white border border-zinc-200 rounded-lg overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse text-sm">
              <thead>
                <tr className="border-b border-zinc-200 bg-zinc-50 text-xs font-medium text-zinc-600">
                  <th className="py-3 px-4">Model</th>
                  <th className="py-3 px-3">Run / Çıktı</th>
                  <th className="py-3 px-3 text-right">Puan</th>
                  <th className="py-3 px-4">Değerlendirme Notu</th>
                  <th className="py-3 px-4 text-right">Düzenle</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-zinc-200">
                {manualReviews.map((item) => {
                  const isEditing = editingId === item.id;
                  return (
                    <tr key={item.id}>
                      <td className="py-3 px-4 font-mono text-xs font-medium text-zinc-900">
                        {item.model}
                      </td>
                      <td className="py-3 px-3 text-xs font-mono text-zinc-600">
                        {item.run} · {item.artifact_file}
                      </td>
                      <td className="py-3 px-3 text-right font-mono tabular-nums font-semibold text-zinc-900">
                        {isEditing ? (
                          <input
                            type="number"
                            min={0}
                            max={100}
                            value={editScore}
                            onChange={(e) => setEditScore(e.target.value)}
                            className="w-20 px-2 py-1 text-right bg-zinc-50 border border-zinc-300 rounded"
                          />
                        ) : item.score !== null ? (
                          item.score
                        ) : (
                          'Bekliyor'
                        )}
                      </td>
                      <td className="py-3 px-4 text-sm text-zinc-700">
                        {isEditing ? (
                          <input
                            type="text"
                            value={editNote}
                            onChange={(e) => setEditNote(e.target.value)}
                            className="w-full px-2.5 py-1 bg-zinc-50 border border-zinc-300 rounded text-sm"
                          />
                        ) : (
                          item.note || '-'
                        )}
                      </td>
                      <td className="py-3 px-4 text-right">
                        {isEditing ? (
                          <button
                            type="button"
                            disabled={saving}
                            onClick={() => saveEdit(item.id)}
                            className="inline-flex items-center gap-1 px-2.5 py-1 text-xs font-medium text-white bg-zinc-900 rounded hover:bg-zinc-800"
                          >
                            <Check className="w-3.5 h-3.5" />
                            Kaydet
                          </button>
                        ) : (
                          <button
                            type="button"
                            onClick={() => startEdit(item)}
                            className="inline-flex items-center gap-1 px-2.5 py-1 text-xs font-medium text-zinc-700 border border-zinc-300 rounded hover:bg-zinc-50"
                          >
                            <Pencil className="w-3.5 h-3.5" />
                            Puanla
                          </button>
                        )}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
      </section>

      {/* maxTokens Ablation Table */}
      <section className="pt-6 border-t border-zinc-200 space-y-4">
        <div>
          <h3 className="text-base font-semibold text-zinc-900">
            Ablasyon: maxTokens 4096 ve 16384 Karşılaştırması (batch 20261213_164632, n=1)
          </h3>
          <p className="text-sm text-zinc-600 mt-1">
            Sistematik bir iyileşme görülmedi; tek run varyansı ağırlıklı skoru 4–5 puan etkileyebiliyor.
          </p>
        </div>

        <div className="bg-white border border-zinc-200 rounded-lg overflow-hidden max-w-3xl">
          <table className="w-full text-left border-collapse text-sm">
            <thead>
              <tr className="border-b border-zinc-200 bg-zinc-50 text-xs font-medium text-zinc-600">
                <th className="py-2.5 px-4">Model</th>
                <th className="py-2.5 px-4">Senaryo</th>
                <th className="py-2.5 px-4 text-right">4096</th>
                <th className="py-2.5 px-4 text-right">16384</th>
                <th className="py-2.5 px-4 text-right">Fark</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-zinc-200">
              {ablation.map((row, i) => {
                const diff = row.score_16384 - row.score_4096;
                return (
                  <tr key={i}>
                    <td className="py-2.5 px-4 font-mono text-xs text-zinc-900">{row.model}</td>
                    <td className="py-2.5 px-4 font-mono text-xs text-zinc-700">{row.case_id}</td>
                    <td className="py-2.5 px-4 text-right font-mono tabular-nums">{row.score_4096}</td>
                    <td className="py-2.5 px-4 text-right font-mono tabular-nums">{row.score_16384}</td>
                    <td
                      className={`py-2.5 px-4 text-right font-mono tabular-nums font-medium ${
                        diff > 0 ? 'text-emerald-700' : diff < 0 ? 'text-red-700' : 'text-zinc-500'
                      }`}
                    >
                      {diff > 0 ? `+${diff}` : diff}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
