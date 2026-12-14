import { useState } from 'react';
import type { ModelProfile, ParetoRow } from '../types';

interface ParetoViewProps {
  rows: ParetoRow[];
  screenCaseIds: string[];
  freedGb: number;
  tolScore: number;
  tolSpeedPct: number;
  profiles: ModelProfile[];
  onToleranceChange: (tolScore: number, tolSpeedPct: number) => void;
  onSizeUpdated: () => void;
}

export function ParetoView({
  rows,
  screenCaseIds,
  freedGb,
  tolScore,
  tolSpeedPct,
  profiles,
  onToleranceChange,
  onSizeUpdated,
}: ParetoViewProps) {
  const [savingModel, setSavingModel] = useState<string | null>(null);
  const profileMap = new Map(profiles.map((p) => [p.name, p]));

  const updateSize = async (model: string, val: string) => {
    setSavingModel(model);
    try {
      await fetch(`/api/profiles/${encodeURIComponent(model)}`, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ size_gb: val === '' ? null : Number(val) }),
      });
      onSizeUpdated();
    } finally {
      setSavingModel(null);
    }
  };

  // SVG scatter bounds
  const minDecode = 30;
  const maxDecode = Math.max(85, ...rows.map((r) => r.decode_tok_s + 5));
  const minScore = 50;
  const maxScore = 102;

  const toX = (decode: number) => 52 + ((decode - minDecode) / (maxDecode - minDecode)) * 480;
  const toY = (score: number) => 220 - ((score - minScore) / (maxScore - minScore)) * 185;

  return (
    <div className="space-y-8">
      <div className="flex flex-col lg:flex-row lg:items-end lg:justify-between gap-6 pb-6 border-b border-zinc-200">
        <div>
          <h2 className="text-lg font-semibold text-zinc-900">
            Pareto Model Eleme Analizi (eleme.py)
          </h2>
          <p className="text-sm text-zinc-600 mt-1">
            Başka bir model gürültü toleransı içinde her eksende (Coding, Daily, General, Decode t/s,
            Model GB) aynı veya iyi, en az bir eksende belirgin iyiyse model{' '}
            <span className="font-mono font-semibold text-zinc-900">ELENEBILIR</span> olarak işaretlenir.
          </p>
          <p className="text-xs font-mono text-zinc-500 mt-2">
            Eleme senaryoları ({screenCaseIds.length}): {screenCaseIds.join(', ')}
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-6 bg-white border border-zinc-200 rounded-lg px-4 py-3">
          <label className="block">
            <span className="block text-xs font-medium text-zinc-700">
              Skor Toleransı: <span className="font-mono font-semibold">{tolScore}</span> puan
            </span>
            <input
              type="range"
              min={0}
              max={15}
              step={1}
              value={tolScore}
              onChange={(e) => onToleranceChange(Number(e.target.value), tolSpeedPct)}
              className="mt-1.5 w-36 accent-zinc-900"
            />
          </label>
          <label className="block">
            <span className="block text-xs font-medium text-zinc-700">
              Hız Toleransı: <span className="font-mono font-semibold">%{tolSpeedPct}</span>
            </span>
            <input
              type="range"
              min={0}
              max={30}
              step={2}
              value={tolSpeedPct}
              onChange={(e) => onToleranceChange(tolScore, Number(e.target.value))}
              className="mt-1.5 w-36 accent-zinc-900"
            />
          </label>
        </div>
      </div>

      {/* Pareto Frontier Scatter Plot */}
      <div className="bg-white border border-zinc-200 rounded-lg p-5">
        <div className="flex items-center justify-between mb-3">
          <h3 className="text-sm font-semibold text-zinc-900">
            Pareto Sınırı: Decode Hızı (t/s) vs. Eleme Ağırlıklı Skoru
          </h3>
          <div className="flex items-center gap-4 text-xs text-zinc-600">
            <span className="inline-flex items-center gap-1.5">
              <span className="w-2.5 h-2.5 rounded-full bg-emerald-700 inline-block" />
              Pareto Optimal (tut)
            </span>
            <span className="inline-flex items-center gap-1.5">
              <span className="w-2.5 h-2.5 rounded-full bg-red-600 inline-block" />
              ELENEBILIR
            </span>
          </div>
        </div>

        <div className="w-full overflow-x-auto">
          <svg viewBox="0 0 580 260" className="w-full max-w-3xl h-auto">
            {/* Axes & Grid */}
            {[60, 70, 80, 90, 100].map((s) => (
              <g key={s}>
                <line
                  x1={52}
                  y1={toY(s)}
                  x2={545}
                  y2={toY(s)}
                  stroke="#E4E4E7"
                  strokeDasharray="3 3"
                />
                <text x={44} y={toY(s) + 4} textAnchor="end" className="fill-zinc-500 text-[10px] font-mono">
                  {s}
                </text>
              </g>
            ))}
            {[35, 45, 55, 65, 75].map((d) => (
              <g key={d}>
                <line
                  x1={toX(d)}
                  y1={30}
                  x2={toX(d)}
                  y2={225}
                  stroke="#F4F4F5"
                />
                <text x={toX(d)} y={240} textAnchor="middle" className="fill-zinc-500 text-[10px] font-mono">
                  {d} t/s
                </text>
              </g>
            ))}
            <line x1={52} y1={30} x2={52} y2={225} stroke="#A1A1AA" />
            <line x1={52} y1={225} x2={545} y2={225} stroke="#A1A1AA" />

            {/* Points */}
            {rows.map((r, i) => {
              const cx = toX(r.decode_tok_s);
              const cy = toY(r.overall);
              const isKeep = r.status === 'tut';
              const labelOffset = i % 2 === 0 ? -10 : 14;
              return (
                <g key={r.model}>
                  <circle
                    cx={cx}
                    cy={cy}
                    r={6}
                    fill={isKeep ? '#047857' : '#DC2626'}
                    stroke="#FFFFFF"
                    strokeWidth={1.5}
                  />
                  <text
                    x={cx}
                    y={cy + labelOffset}
                    textAnchor={cx > 430 ? 'end' : 'middle'}
                    className="fill-zinc-800 text-[10px] font-mono font-medium"
                  >
                    {r.model.replace('-64k', '')} ({r.overall})
                  </text>
                </g>
              );
            })}
          </svg>
        </div>
      </div>

      {/* Pareto Table */}
      <div className="bg-white border border-zinc-200 rounded-lg overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse text-sm">
            <thead>
              <tr className="border-b border-zinc-200 bg-zinc-50 text-xs font-medium text-zinc-600">
                <th className="py-3 px-4">Model</th>
                <th className="py-3 px-3 text-right">Eleme Skor</th>
                <th className="py-3 px-3 text-right">Coding</th>
                <th className="py-3 px-3 text-right">Daily</th>
                <th className="py-3 px-3 text-right">General</th>
                <th className="py-3 px-3 text-right">Decode (t/s)</th>
                <th className="py-3 px-3 text-right">Model Boyutu (GB)</th>
                <th className="py-3 px-4">Durum</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-zinc-200">
              {rows.map((r) => {
                const prof = profileMap.get(r.model);
                const curSize = prof?.size_gb ?? '';
                return (
                  <tr key={r.model} className="hover:bg-zinc-50/70">
                    <td className="py-3 px-4 font-mono font-medium text-zinc-900">{r.model}</td>
                    <td className="py-3 px-3 text-right font-mono tabular-nums font-semibold text-zinc-900">
                      {r.overall.toFixed(1)}
                    </td>
                    <td className="py-3 px-3 text-right font-mono tabular-nums text-zinc-700">
                      {r.coding.toFixed(1)}
                    </td>
                    <td className="py-3 px-3 text-right font-mono tabular-nums text-zinc-700">
                      {r.daily.toFixed(1)}
                    </td>
                    <td className="py-3 px-3 text-right font-mono tabular-nums text-zinc-700">
                      {r.general.toFixed(1)}
                    </td>
                    <td className="py-3 px-3 text-right font-mono tabular-nums text-zinc-900">
                      {r.decode_tok_s.toFixed(1)}
                    </td>
                    <td className="py-3 px-3 text-right">
                      <input
                        type="number"
                        step="0.1"
                        min="0"
                        placeholder="-"
                        disabled={savingModel === r.model}
                        defaultValue={curSize === null ? '' : String(curSize)}
                        onBlur={(e) => {
                          const next = e.target.value;
                          if (String(curSize) !== next) {
                            updateSize(r.model, next);
                          }
                        }}
                        className="w-20 px-2 py-1 text-right font-mono text-xs bg-zinc-50 border border-zinc-300 rounded focus:outline-none focus:border-zinc-900"
                      />
                    </td>
                    <td className="py-3 px-4 font-mono text-xs">
                      {r.status === 'tut' ? (
                        <span className="font-semibold text-emerald-800">tut</span>
                      ) : (
                        <span className="text-red-700">
                          <strong>ELENEBILIR</strong> ({r.dominated_by.join(', ')} üstün)
                        </span>
                      )}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
        <div className="px-4 py-3 bg-zinc-50 border-t border-zinc-200 text-xs text-zinc-600 flex flex-wrap justify-between gap-2">
          <span>
            Elenebilir modellerin toplam disk boyutu: <strong className="font-mono">{freedGb.toFixed(1)} GB</strong>
          </span>
          <span>Model boyutunu (GB) tabloda girip Enter veya dışarı tıklayarak Pareto hesabına katabilirsiniz.</span>
        </div>
      </div>
    </div>
  );
}
