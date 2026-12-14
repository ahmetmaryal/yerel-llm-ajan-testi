import { useMemo, useState } from 'react';
import { Search } from 'lucide-react';
import type { BenchmarkCase } from '../types';

interface CasesCatalogViewProps {
  cases: BenchmarkCase[];
}

export function CasesCatalogView({ cases }: CasesCatalogViewProps) {
  const [suiteFilter, setSuiteFilter] = useState<'all' | 'coding' | 'daily' | 'general'>('all');
  const [elemeOnly, setElemeOnly] = useState(false);
  const [query, setQuery] = useState('');
  const [selectedId, setSelectedId] = useState<string>(cases[0]?.id ?? '');

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return cases.filter((c) => {
      if (suiteFilter !== 'all' && c.suite !== suiteFilter) return false;
      if (elemeOnly && !c.tags.includes('eleme')) return false;
      if (q) {
        const hay = `${c.id} ${c.category} ${c.prompt} ${c.required_tools.join(' ')}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });
  }, [cases, suiteFilter, elemeOnly, query]);

  const activeCase =
    filtered.find((c) => c.id === selectedId) ?? filtered[0] ?? cases[0] ?? null;

  return (
    <div className="space-y-6">
      {/* Filter Bar */}
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4 pb-5 border-b border-zinc-200">
        <div className="flex flex-wrap items-center gap-3">
          <div className="inline-flex p-1 bg-zinc-100 rounded-md border border-zinc-200">
            {(['all', 'coding', 'daily', 'general'] as const).map((s) => (
              <button
                key={s}
                type="button"
                onClick={() => setSuiteFilter(s)}
                className={`px-3 py-1.5 text-sm font-medium rounded transition-colors ${
                  suiteFilter === s
                    ? 'bg-white text-zinc-900 shadow-xs'
                    : 'text-zinc-600 hover:text-zinc-900'
                }`}
              >
                {s === 'all' ? 'Tümü (19)' : s}
              </button>
            ))}
          </div>

          <button
            type="button"
            onClick={() => setElemeOnly(!elemeOnly)}
            className={`px-3 py-1.5 text-sm font-medium rounded-md border transition-colors ${
              elemeOnly
                ? 'bg-zinc-900 text-white border-zinc-900'
                : 'bg-white text-zinc-700 border-zinc-300 hover:bg-zinc-50'
            }`}
          >
            Yalnızca Eleme Etiketli (7)
          </button>
        </div>

        <div className="relative w-full md:w-72">
          <Search className="w-4 h-4 text-zinc-400 absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Senaryo, araç veya kategori ara..."
            className="w-full pl-9 pr-3 py-2 text-sm bg-white border border-zinc-300 rounded-md focus:outline-none focus:border-zinc-900"
          />
        </div>
      </div>

      {/* Master-Detail View */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        {/* List */}
        <div className="lg:col-span-5 bg-white border border-zinc-200 rounded-lg divide-y divide-zinc-200 overflow-hidden">
          {filtered.length === 0 ? (
            <div className="p-6 text-sm text-zinc-500">Eşleşen senaryo bulunamadı.</div>
          ) : (
            filtered.map((c) => {
              const selected = activeCase?.id === c.id;
              return (
                <button
                  key={c.id}
                  type="button"
                  onClick={() => setSelectedId(c.id)}
                  className={`w-full text-left px-4 py-3.5 transition-colors ${
                    selected ? 'bg-zinc-900 text-white' : 'hover:bg-zinc-50 text-zinc-900'
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-mono text-sm font-semibold">{c.id}</span>
                    <span
                      className={`font-mono text-xs ${
                        selected ? 'text-zinc-300' : 'text-zinc-500'
                      }`}
                    >
                      {c.manual_review ? 'Manuel' : `w=${c.weight}`}
                    </span>
                  </div>
                  <div
                    className={`mt-1 text-xs flex flex-wrap items-center gap-1.5 ${
                      selected ? 'text-zinc-300' : 'text-zinc-500'
                    }`}
                  >
                    <span>{c.suite}</span>
                    <span aria-hidden="true">·</span>
                    <span>{c.category}</span>
                    <span aria-hidden="true">·</span>
                    <span>ctx {c.expected_context_tier}</span>
                    {c.tags.includes('eleme') && (
                      <>
                        <span aria-hidden="true">·</span>
                        <span className={selected ? 'text-emerald-300' : 'text-emerald-700 font-medium'}>
                          eleme
                        </span>
                      </>
                    )}
                  </div>
                </button>
              );
            })
          )}
        </div>

        {/* Detail */}
        {activeCase && (
          <div className="lg:col-span-7 bg-white border border-zinc-200 rounded-lg p-6 space-y-5">
            <div className="pb-4 border-b border-zinc-200">
              <div className="text-xs text-zinc-500 flex flex-wrap items-center gap-2">
                <span className="font-medium text-zinc-800">{activeCase.suite}</span>
                <span aria-hidden="true">·</span>
                <span>{activeCase.category}</span>
                <span aria-hidden="true">·</span>
                <span>
                  {activeCase.manual_review
                    ? 'Manuel Değerlendirme (Skor Dışı)'
                    : `Ağırlık ${activeCase.weight}`}
                </span>
                {activeCase.tags.length > 0 && (
                  <>
                    <span aria-hidden="true">·</span>
                    <span>Etiketler: {activeCase.tags.join(', ')}</span>
                  </>
                )}
              </div>
              <h3 className="mt-1.5 text-xl font-mono font-semibold text-zinc-900">
                {activeCase.id}
              </h3>
            </div>

            <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 text-xs">
              <div>
                <span className="text-zinc-500 block">Hedef Bağlam</span>
                <span className="font-mono font-medium text-zinc-900">
                  {activeCase.expected_context_tier}
                </span>
              </div>
              <div>
                <span className="text-zinc-500 block">Zaman Aşımı</span>
                <span className="font-mono font-medium text-zinc-900">
                  {activeCase.timeout_s} sn
                </span>
              </div>
              <div>
                <span className="text-zinc-500 block">Maks. Puan</span>
                <span className="font-mono font-medium text-zinc-900">
                  {activeCase.max_score}
                </span>
              </div>
              <div>
                <span className="text-zinc-500 block">Gerekli Araçlar</span>
                <span className="font-mono font-medium text-zinc-900">
                  {activeCase.required_tools.join(', ')}
                </span>
              </div>
            </div>

            {activeCase.protected_files.length > 0 && (
              <div className="text-xs text-zinc-700 bg-zinc-50 border border-zinc-200 rounded px-3 py-2">
                <span className="font-medium">Korumalı dosyalar (verify öncesi sıfırlanır):</span>{' '}
                <span className="font-mono">{activeCase.protected_files.join(', ')}</span>
              </div>
            )}

            <div>
              <h4 className="text-xs font-medium uppercase tracking-wider text-zinc-500 mb-2">
                Senaryo İstemi (prompt.md)
              </h4>
              <pre className="p-4 bg-zinc-50 border border-zinc-200 rounded-md text-xs font-mono text-zinc-800 whitespace-pre-wrap leading-relaxed overflow-x-auto">
                {activeCase.prompt}
              </pre>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
