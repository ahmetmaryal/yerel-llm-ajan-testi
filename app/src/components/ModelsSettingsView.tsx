import { useEffect, useState } from 'react';
import { Copy, Check, Download, Plus, Save, Trash2 } from 'lucide-react';
import type { HarnessConfig, ModelProfile } from '../types';

interface ModelsSettingsViewProps {
  harness: HarnessConfig | null;
  profiles: ModelProfile[];
  onUpdated: () => void;
}

function formatCtxLabel(maxContext: string | number): string {
  const n = Number(maxContext);
  if (!Number.isFinite(n) || n <= 0) return '64k';
  if (n >= 1024) return `${Math.round(n / 1024)}k`;
  return String(Math.round(n));
}

function withCtxProfileName(name: string, maxContext: string | number): string {
  const ctxLabel = formatCtxLabel(maxContext);
  const trimmed = name.trim() || 'model';
  const base = trimmed.replace(/[-_]\d+k$/i, '');
  return `${base || trimmed}-${ctxLabel}`;
}

function withCtxFilePath(filePath: string, maxContext: string | number): string {
  if (!filePath.trim()) return filePath;
  const ctxLabel = formatCtxLabel(maxContext);
  const slashIdx = filePath.lastIndexOf('/');
  const dir = slashIdx >= 0 ? filePath.slice(0, slashIdx + 1) : '';
  const baseFile = slashIdx >= 0 ? filePath.slice(slashIdx + 1) : filePath;
  const dotIdx = baseFile.lastIndexOf('.');
  const stem = dotIdx > 0 ? baseFile.slice(0, dotIdx) : baseFile;
  const ext = dotIdx > 0 ? baseFile.slice(dotIdx) : '';
  const match = stem.match(/([_-])\d+k$/i);
  const nextStem = match ? stem.replace(/([_-])\d+k$/i, `$1${ctxLabel}`) : `${stem}-${ctxLabel}`;
  return `${dir}${nextStem}${ext}`;
}

export function ModelsSettingsView({
  harness,
  profiles,
  onUpdated,
}: ModelsSettingsViewProps) {
  const [selectedName, setSelectedName] = useState<string>(profiles[0]?.name ?? '');
  const [draft, setDraft] = useState<ModelProfile | null>(profiles[0] ? structuredClone(profiles[0]) : null);
  const [harnessDraft, setHarnessDraft] = useState<HarnessConfig | null>(
    harness ? structuredClone(harness) : null
  );
  const [saveMessage, setSaveMessage] = useState('');
  const [showAddForm, setShowAddForm] = useState(false);
  const [newName, setNewName] = useState('');
  const [newCtx, setNewCtx] = useState('65536');
  const [newKv, setNewKv] = useState('q8_0');
  const [newMaxTok, setNewMaxTok] = useState('8192');
  const [jsonTab, setJsonTab] = useState<'profiles.json' | 'models.json' | 'settings.json'>('profiles.json');
  const [configFiles, setConfigFiles] = useState<Record<string, unknown>>({});
  const [copiedJson, setCopiedJson] = useState(false);
  const [confirmDelete, setConfirmDelete] = useState(false);

  const loadConfigFiles = async () => {
    const res = await fetch('/api/configs');
    if (res.ok) {
      const data = await res.json();
      setConfigFiles(data.files ?? {});
    }
  };

  useEffect(() => {
    loadConfigFiles();
  }, [profiles, harness]);

  useEffect(() => {
    const found = profiles.find((p) => p.name === selectedName) ?? profiles[0];
    setConfirmDelete(false);
    if (found) {
      setSelectedName(found.name);
      setDraft(structuredClone(found));
    } else {
      setSelectedName('');
      setDraft(null);
    }
  }, [selectedName, profiles]);

  useEffect(() => {
    if (harness) setHarnessDraft(structuredClone(harness));
  }, [harness]);

  const handleSaveProfile = async () => {
    if (!draft || !selectedName) return;
    setSaveMessage('');
    const res = await fetch(`/api/profiles/${encodeURIComponent(selectedName)}`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(draft),
    });
    const data = await res.json();
    if (!res.ok) {
      setSaveMessage(data.error || 'Ayarlar kaydedilemedi.');
      return;
    }
    setConfigFiles((prev) => ({ ...prev, ...(data.files ?? {}) }));
    if (data.profile?.name && data.profile.name !== selectedName) {
      setSelectedName(data.profile.name);
    }
    setSaveMessage(
      data.diskSynced
        ? `${data.profile?.name || draft.name} kaydedildi ve diske yazıldı (${data.writtenFiles.join(', ')})`
        : `${data.profile?.name || draft.name} ayarları güncellendi (profiles.json & models.json senkronize)`
    );
    onUpdated();
  };

  const handleSaveHarness = async () => {
    if (!harnessDraft) return;
    setSaveMessage('');
    const res = await fetch('/api/configs/harness', {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        base_url: harnessDraft.base_url,
        startup_timeout_s: harnessDraft.startup_timeout_s,
        defaultProvider: harnessDraft.defaultProvider,
        defaultModel: harnessDraft.defaultModel,
        sandbox: harnessDraft.sandbox,
        compaction: harnessDraft.compaction,
      }),
    });
    const data = await res.json();
    if (res.ok) {
      setConfigFiles((prev) => ({ ...prev, ...(data.files ?? {}) }));
      setSaveMessage('Harness ve compaction ayarları güncellendi.');
      onUpdated();
    }
  };

  const handleCloneCtx = async (targetCtx: string, fromDraft = false) => {
    if (!draft || !selectedName) return;
    setSaveMessage('');
    const payload = fromDraft
      ? {
          new_name: withCtxProfileName(draft.name, targetCtx),
          display_name: draft.display_name,
          expert_profile: draft.expert_profile,
          max_context: targetCtx,
          max_tokens: draft.max_tokens,
          kv_cache_quant: draft.kv_cache_quant,
          kv_whole: draft.kv_whole,
          prompt_batch: draft.prompt_batch,
          expert_swaps: draft.expert_swaps,
          defer_rank: draft.defer_rank,
          threads: draft.threads,
          conversation_cache_mib: draft.conversation_cache_mib,
          prompt_cache: draft.prompt_cache,
          vram_reserve_mib: draft.vram_reserve_mib,
          stage_ring: draft.stage_ring,
          stage_ahead: draft.stage_ahead,
          cold_lut: draft.cold_lut,
          reasoning_budget_tokens: draft.reasoning_budget_tokens,
          size_gb: draft.size_gb,
          enabled: draft.enabled,
          sampling: draft.sampling,
        }
      : { max_context: targetCtx };

    const res = await fetch(`/api/profiles/${encodeURIComponent(selectedName)}/clone`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    const data = await res.json();
    if (!res.ok) {
      setSaveMessage(data.error || 'Klonlama başarısız.');
      return;
    }
    setConfigFiles((prev) => ({ ...prev, ...(data.files ?? {}) }));
    setSelectedName(data.profile.name);
    setSaveMessage(
      data.diskSynced
        ? `Ayrı profil oluşturuldu: ${data.profile.name} (${data.writtenFiles.join(', ')})`
        : `${formatCtxLabel(targetCtx).toUpperCase()} profil oluşturuldu: ${data.profile.name}`
    );
    onUpdated();
  };

  const handleDeleteProfile = async () => {
    if (!draft) return;
    setSaveMessage('');
    const res = await fetch(`/api/profiles/${encodeURIComponent(draft.name)}`, {
      method: 'DELETE',
    });
    const data = await res.json();
    if (!res.ok) {
      setSaveMessage(data.error || 'Profil silinemedi.');
      return;
    }
    setConfirmDelete(false);
    setConfigFiles((prev) => ({ ...prev, ...(data.files ?? {}) }));
    const nextProfile = (data.profiles as ModelProfile[])?.[0]?.name ?? '';
    setSelectedName(nextProfile);
    setSaveMessage(
      data.diskSynced
        ? `${data.deleted} silindi ve diskteki configs/ güncellendi (motor --config JSON dosyasına dokunulmadı).`
        : `${data.deleted} profili kaldırıldı.`
    );
    onUpdated();
  };

  const handleCreateProfile = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaveMessage('');
    const res = await fetch('/api/profiles', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        name: newName,
        max_context: newCtx,
        kv_cache_quant: newKv,
        max_tokens: Number(newMaxTok),
      }),
    });
    const data = await res.json();
    if (!res.ok) {
      setSaveMessage(data.error || 'Profil oluşturulamadı.');
      return;
    }
    setShowAddForm(false);
    setNewName('');
    setSelectedName(data.profile.name);
    setSaveMessage(`Yeni profil eklendi: ${data.profile.name}`);
    onUpdated();
  };

  const jsonPreviewText = JSON.stringify(configFiles[jsonTab] ?? {}, null, 2);

  const handleCopyJson = async () => {
    await navigator.clipboard.writeText(jsonPreviewText);
    setCopiedJson(true);
    setTimeout(() => setCopiedJson(false), 1500);
  };

  return (
    <div className="space-y-8">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 pb-5 border-b border-zinc-200">
        <div>
          <h2 className="text-lg font-semibold text-zinc-900">
            Modeller & Motor Ayarları (profiles.json · models.json · settings.json)
          </h2>
          <p className="text-sm text-zinc-600 mt-1">
            Değiştirdiğiniz <code className="font-mono text-xs">maxTokens</code>,{' '}
            <code className="font-mono text-xs">kv_cache_quant</code>,{' '}
            <code className="font-mono text-xs">max_context</code> ve{' '}
            <code className="font-mono text-xs">sampling</code> değerleri doğrudan koşu profiline ve
            JSON çıktısına yazılır.
          </p>
        </div>

        <button
          type="button"
          onClick={() => setShowAddForm(!showAddForm)}
          className="inline-flex items-center gap-1.5 px-3.5 py-2 text-sm font-medium text-white bg-zinc-900 rounded-md hover:bg-zinc-800 self-start"
        >
          <Plus className="w-4 h-4" />
          Yeni Model Profili
        </button>
      </div>

      {saveMessage && (
        <div className="p-3 text-sm text-emerald-900 bg-emerald-50 border border-emerald-200 rounded-md">
          {saveMessage}
        </div>
      )}

      {showAddForm && (
        <form
          onSubmit={handleCreateProfile}
          className="p-5 bg-white border border-zinc-200 rounded-lg grid grid-cols-1 sm:grid-cols-5 gap-3 items-end"
        >
          <label className="sm:col-span-2 block">
            <span className="text-xs font-medium text-zinc-700">
              Profil Adı <span className="text-zinc-400 font-normal">→ {withCtxProfileName(newName || 'model', newCtx)}</span>
            </span>
            <input
              type="text"
              required
              placeholder="qwen3-30b-q4km"
              value={newName}
              onChange={(e) => setNewName(e.target.value)}
              className="mt-1 w-full px-3 py-2 text-sm font-mono bg-zinc-50 border border-zinc-300 rounded"
            />
          </label>
          <label className="block">
            <span className="text-xs font-medium text-zinc-700">Context</span>
            <input
              type="text"
              value={newCtx}
              onChange={(e) => setNewCtx(e.target.value)}
              className="mt-1 w-full px-3 py-2 text-sm font-mono bg-zinc-50 border border-zinc-300 rounded"
            />
          </label>
          <label className="block">
            <span className="text-xs font-medium text-zinc-700">KV / maxTokens</span>
            <div className="mt-1 flex gap-1">
              <input
                type="text"
                value={newKv}
                onChange={(e) => setNewKv(e.target.value)}
                className="w-1/2 px-2 py-2 text-sm font-mono bg-zinc-50 border border-zinc-300 rounded"
              />
              <input
                type="number"
                value={newMaxTok}
                onChange={(e) => setNewMaxTok(e.target.value)}
                className="w-1/2 px-2 py-2 text-sm font-mono bg-zinc-50 border border-zinc-300 rounded"
              />
            </div>
          </label>
          <button
            type="submit"
            className="px-4 py-2 text-sm font-medium text-white bg-zinc-900 rounded hover:bg-zinc-800"
          >
            Oluştur
          </button>
        </form>
      )}

      {/* Main Split: Profile List + Editor */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        {/* Profile Selector */}
        <div className="lg:col-span-4 bg-white border border-zinc-200 rounded-lg divide-y divide-zinc-200 overflow-hidden">
          {profiles.map((p) => {
            const active = p.name === draft?.name;
            return (
              <button
                key={p.name}
                type="button"
                onClick={() => setSelectedName(p.name)}
                className={`w-full text-left px-4 py-3 transition-colors ${
                  active ? 'bg-zinc-900 text-white' : 'hover:bg-zinc-50 text-zinc-900'
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="font-mono text-xs font-semibold truncate">{p.name}</span>
                  <span
                    className={`text-[11px] font-mono ${
                      active
                        ? 'text-zinc-300'
                        : p.enabled
                        ? 'text-emerald-700'
                        : 'text-zinc-400'
                    }`}
                  >
                    {p.enabled ? 'aktif' : 'pasif'}
                  </span>
                </div>
                <div
                  className={`mt-1 text-[11px] font-mono ${
                    active ? 'text-zinc-300' : 'text-zinc-500'
                  }`}
                >
                  ctx {p.max_context} · kv {p.kv_cache_quant} · maxTok {p.max_tokens} · T=
                  {p.sampling.temperature}
                </div>
              </button>
            );
          })}
        </div>

        {/* Profile Settings Form */}
        {draft && (() => {
          const resolvedSaveName = withCtxProfileName(draft.name, draft.max_context);
          const ctxChanged = resolvedSaveName !== selectedName;
          const quickCloneCtx = formatCtxLabel(draft.max_context) === '128k' ? '65536' : '131072';
          const quickCloneLabel = formatCtxLabel(quickCloneCtx).toUpperCase();
          return (
          <div className="lg:col-span-8 bg-white border border-zinc-200 rounded-lg p-6 space-y-6">
            <div className="flex flex-wrap items-center justify-between gap-3 pb-4 border-b border-zinc-200">
              <div>
                <h3 className="font-mono text-base font-semibold text-zinc-900">{draft.name}</h3>
                <p className="text-xs text-zinc-500 mt-0.5">{draft.display_name}</p>
                {ctxChanged && (
                  <p className="text-xs font-mono text-amber-800 bg-amber-50 border border-amber-200 rounded px-2 py-0.5 mt-1.5 inline-block">
                    Dosya/profil adı ctx ile kaydedilecek: {resolvedSaveName}
                  </p>
                )}
              </div>
              <div className="flex flex-wrap items-center gap-2">
                {confirmDelete ? (
                  <div className="inline-flex items-center gap-1.5 bg-red-50 border border-red-200 rounded px-2 py-1">
                    <span className="text-xs text-red-800 font-medium">Silinsin mi?</span>
                    <button
                      type="button"
                      onClick={handleDeleteProfile}
                      className="px-2 py-0.5 text-xs font-medium text-white bg-red-700 rounded hover:bg-red-800"
                    >
                      Evet, Sil
                    </button>
                    <button
                      type="button"
                      onClick={() => setConfirmDelete(false)}
                      className="px-2 py-0.5 text-xs text-zinc-700 hover:text-zinc-900"
                    >
                      İptal
                    </button>
                  </div>
                ) : (
                  <button
                    type="button"
                    onClick={() => setConfirmDelete(true)}
                    className="inline-flex items-center gap-1 px-2.5 py-1.5 text-xs font-medium text-red-700 bg-white border border-red-200 rounded hover:bg-red-50"
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                    Sil
                  </button>
                )}
                {ctxChanged ? (
                  <button
                    type="button"
                    onClick={() => handleCloneCtx(draft.max_context, true)}
                    className="px-3 py-1.5 text-xs font-medium text-zinc-800 bg-amber-50 border border-amber-300 rounded hover:bg-amber-100"
                  >
                    Ayrı Profil Olarak Ekle ({resolvedSaveName})
                  </button>
                ) : (
                  <button
                    type="button"
                    onClick={() => handleCloneCtx(quickCloneCtx)}
                    className="px-3 py-1.5 text-xs font-medium text-zinc-700 bg-zinc-100 border border-zinc-300 rounded hover:bg-zinc-200"
                  >
                    {quickCloneLabel} Klonla (profil_ekle.py)
                  </button>
                )}
                <button
                  type="button"
                  onClick={handleSaveProfile}
                  className="inline-flex items-center gap-1.5 px-3.5 py-1.5 text-xs font-medium text-white bg-zinc-900 rounded hover:bg-zinc-800"
                >
                  <Save className="w-3.5 h-3.5" />
                  Model Ayarlarını Kaydet
                </button>
              </div>
            </div>

            {/* Context, Max Tokens & KV Quant */}
            <div className="space-y-4 pb-5 border-b border-zinc-200">
              <h4 className="text-xs font-semibold uppercase tracking-wider text-zinc-500">
                Bağlam Sınırı, Max Tokens & KV Cache
              </h4>

              <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                <div>
                  <span className="block text-xs font-medium text-zinc-700">
                    Context Sınırı (max_context)
                  </span>
                  <input
                    type="text"
                    value={draft.max_context}
                    onChange={(e) => setDraft({ ...draft, max_context: e.target.value })}
                    className="mt-1 w-full px-3 py-1.5 text-sm font-mono bg-zinc-50 border border-zinc-300 rounded"
                  />
                  <div className="mt-1.5 flex flex-wrap gap-1">
                    {['32768', '65536', '131072', '262144'].map((v) => (
                      <button
                        key={v}
                        type="button"
                        onClick={() => setDraft({ ...draft, max_context: v })}
                        className={`px-2 py-0.5 text-[11px] font-mono rounded border ${
                          draft.max_context === v
                            ? 'bg-zinc-900 text-white border-zinc-900'
                            : 'bg-zinc-50 text-zinc-600 border-zinc-200'
                        }`}
                      >
                        {Number(v) / 1024}K
                      </button>
                    ))}
                  </div>
                </div>

                <div>
                  <span className="block text-xs font-medium text-zinc-700">
                    Çıktı Sınırı (maxTokens)
                  </span>
                  <input
                    type="number"
                    value={draft.max_tokens}
                    onChange={(e) => setDraft({ ...draft, max_tokens: Number(e.target.value) })}
                    className="mt-1 w-full px-3 py-1.5 text-sm font-mono bg-zinc-50 border border-zinc-300 rounded"
                  />
                  <div className="mt-1.5 flex flex-wrap gap-1">
                    {[4096, 8192, 16384, 32768].map((v) => (
                      <button
                        key={v}
                        type="button"
                        onClick={() => setDraft({ ...draft, max_tokens: v })}
                        className={`px-2 py-0.5 text-[11px] font-mono rounded border ${
                          draft.max_tokens === v
                            ? 'bg-zinc-900 text-white border-zinc-900'
                            : 'bg-zinc-50 text-zinc-600 border-zinc-200'
                        }`}
                      >
                        {v}
                      </button>
                    ))}
                  </div>
                </div>

                <div>
                  <span className="block text-xs font-medium text-zinc-700">KV Cache Quant</span>
                  <select
                    value={draft.kv_cache_quant}
                    onChange={(e) => setDraft({ ...draft, kv_cache_quant: e.target.value })}
                    className="mt-1 w-full px-3 py-1.5 text-sm font-mono bg-zinc-50 border border-zinc-300 rounded"
                  >
                    <option value="q8_0">q8_0</option>
                    <option value="int8">int8</option>
                    <option value="q4_0">q4_0</option>
                    <option value="q5_0">q5_0</option>
                    <option value="f16">f16</option>
                  </select>
                  <label className="mt-2 flex items-center gap-2 text-xs text-zinc-700 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={draft.kv_whole}
                      onChange={(e) => setDraft({ ...draft, kv_whole: e.target.checked })}
                      className="accent-zinc-900"
                    />
                    <code className="font-mono">--kv-whole</code>
                  </label>
                </div>
              </div>
            </div>

            {/* Sampling Parameters */}
            <div className="space-y-4 pb-5 border-b border-zinc-200">
              <h4 className="text-xs font-semibold uppercase tracking-wider text-zinc-500">
                Sampling & Reasoning Değerleri
              </h4>
              <div className="grid grid-cols-2 sm:grid-cols-6 gap-3">
                <label className="block">
                  <span className="text-xs font-medium text-zinc-700">temperature</span>
                  <input
                    type="number"
                    step="0.05"
                    value={draft.sampling.temperature}
                    onChange={(e) =>
                      setDraft({
                        ...draft,
                        sampling: { ...draft.sampling, temperature: Number(e.target.value) },
                      })
                    }
                    className="mt-1 w-full px-2.5 py-1.5 text-sm font-mono bg-zinc-50 border border-zinc-300 rounded"
                  />
                </label>
                <label className="block">
                  <span className="text-xs font-medium text-zinc-700">top_p</span>
                  <input
                    type="number"
                    step="0.05"
                    value={draft.sampling.top_p}
                    onChange={(e) =>
                      setDraft({
                        ...draft,
                        sampling: { ...draft.sampling, top_p: Number(e.target.value) },
                      })
                    }
                    className="mt-1 w-full px-2.5 py-1.5 text-sm font-mono bg-zinc-50 border border-zinc-300 rounded"
                  />
                </label>
                <label className="block">
                  <span className="text-xs font-medium text-zinc-700">top_k</span>
                  <input
                    type="number"
                    step="1"
                    value={draft.sampling.top_k}
                    onChange={(e) =>
                      setDraft({
                        ...draft,
                        sampling: { ...draft.sampling, top_k: Number(e.target.value) },
                      })
                    }
                    className="mt-1 w-full px-2.5 py-1.5 text-sm font-mono bg-zinc-50 border border-zinc-300 rounded"
                  />
                </label>
                <label className="block">
                  <span className="text-xs font-medium text-zinc-700">repeat_penalty</span>
                  <input
                    type="number"
                    step="0.01"
                    value={draft.sampling.repeat_penalty}
                    onChange={(e) =>
                      setDraft({
                        ...draft,
                        sampling: { ...draft.sampling, repeat_penalty: Number(e.target.value) },
                      })
                    }
                    className="mt-1 w-full px-2.5 py-1.5 text-sm font-mono bg-zinc-50 border border-zinc-300 rounded"
                  />
                </label>
                <label className="block">
                  <span className="text-xs font-medium text-zinc-700">presence_penalty</span>
                  <input
                    type="number"
                    step="0.05"
                    placeholder="-"
                    value={draft.sampling.presence_penalty ?? ''}
                    onChange={(e) =>
                      setDraft({
                        ...draft,
                        sampling: {
                          ...draft.sampling,
                          presence_penalty: e.target.value === '' ? null : Number(e.target.value),
                        },
                      })
                    }
                    className="mt-1 w-full px-2.5 py-1.5 text-sm font-mono bg-zinc-50 border border-zinc-300 rounded"
                  />
                </label>
                <label className="block">
                  <span className="text-xs font-medium text-zinc-700">reasoning_budget</span>
                  <input
                    type="number"
                    step="256"
                    placeholder="-"
                    value={draft.reasoning_budget_tokens ?? ''}
                    onChange={(e) =>
                      setDraft({
                        ...draft,
                        reasoning_budget_tokens: e.target.value === '' ? null : Number(e.target.value),
                      })
                    }
                    className="mt-1 w-full px-2.5 py-1.5 text-sm font-mono bg-zinc-50 border border-zinc-300 rounded"
                  />
                </label>
              </div>
            </div>

            {/* Engine & PolyStrata / llama.cpp Flags */}
            <div className="space-y-4">
              <h4 className="text-xs font-semibold uppercase tracking-wider text-zinc-500">
                Motor Bayrakları & Başlatma Betiği
              </h4>
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                <label className="block">
                  <span className="text-xs font-medium text-zinc-700">prompt_batch</span>
                  <input
                    type="number"
                    value={draft.prompt_batch ?? ''}
                    onChange={(e) =>
                      setDraft({
                        ...draft,
                        prompt_batch: e.target.value === '' ? null : Number(e.target.value),
                      })
                    }
                    className="mt-1 w-full px-2.5 py-1.5 text-xs font-mono bg-zinc-50 border border-zinc-300 rounded"
                  />
                </label>
                <label className="block">
                  <span className="text-xs font-medium text-zinc-700">expert_swaps</span>
                  <input
                    type="number"
                    value={draft.expert_swaps ?? ''}
                    onChange={(e) =>
                      setDraft({
                        ...draft,
                        expert_swaps: e.target.value === '' ? null : Number(e.target.value),
                      })
                    }
                    className="mt-1 w-full px-2.5 py-1.5 text-xs font-mono bg-zinc-50 border border-zinc-300 rounded"
                  />
                </label>
                <label className="block">
                  <span className="text-xs font-medium text-zinc-700">defer_rank</span>
                  <input
                    type="number"
                    value={draft.defer_rank ?? ''}
                    onChange={(e) =>
                      setDraft({
                        ...draft,
                        defer_rank: e.target.value === '' ? null : Number(e.target.value),
                      })
                    }
                    className="mt-1 w-full px-2.5 py-1.5 text-xs font-mono bg-zinc-50 border border-zinc-300 rounded"
                  />
                </label>
                <label className="block">
                  <span className="text-xs font-medium text-zinc-700">threads</span>
                  <input
                    type="number"
                    value={draft.threads ?? ''}
                    onChange={(e) =>
                      setDraft({
                        ...draft,
                        threads: e.target.value === '' ? null : Number(e.target.value),
                      })
                    }
                    className="mt-1 w-full px-2.5 py-1.5 text-xs font-mono bg-zinc-50 border border-zinc-300 rounded"
                  />
                </label>
                <label className="block">
                  <span className="text-xs font-medium text-zinc-700">vram_reserve_mib</span>
                  <input
                    type="number"
                    value={draft.vram_reserve_mib ?? ''}
                    onChange={(e) =>
                      setDraft({
                        ...draft,
                        vram_reserve_mib: e.target.value === '' ? null : Number(e.target.value),
                      })
                    }
                    className="mt-1 w-full px-2.5 py-1.5 text-xs font-mono bg-zinc-50 border border-zinc-300 rounded"
                  />
                </label>
                <label className="block">
                  <span className="text-xs font-medium text-zinc-700">prompt_cache</span>
                  <input
                    type="text"
                    value={draft.prompt_cache}
                    onChange={(e) => setDraft({ ...draft, prompt_cache: e.target.value })}
                    className="mt-1 w-full px-2.5 py-1.5 text-xs font-mono bg-zinc-50 border border-zinc-300 rounded"
                  />
                </label>
                <label className="block">
                  <span className="text-xs font-medium text-zinc-700">Boyut (GB)</span>
                  <input
                    type="number"
                    step="0.1"
                    value={draft.size_gb ?? ''}
                    onChange={(e) =>
                      setDraft({
                        ...draft,
                        size_gb: e.target.value === '' ? null : Number(e.target.value),
                      })
                    }
                    className="mt-1 w-full px-2.5 py-1.5 text-xs font-mono bg-zinc-50 border border-zinc-300 rounded"
                  />
                </label>
                <label className="block">
                  <span className="text-xs font-medium text-zinc-700">conversation_cache_mib</span>
                  <input
                    type="number"
                    placeholder="-"
                    value={draft.conversation_cache_mib ?? ''}
                    onChange={(e) =>
                      setDraft({
                        ...draft,
                        conversation_cache_mib: e.target.value === '' ? null : Number(e.target.value),
                      })
                    }
                    className="mt-1 w-full px-2.5 py-1.5 text-xs font-mono bg-zinc-50 border border-zinc-300 rounded"
                  />
                </label>
                <label className="block">
                  <span className="text-xs font-medium text-zinc-700">stage_ring</span>
                  <input
                    type="number"
                    placeholder="-"
                    value={draft.stage_ring ?? ''}
                    onChange={(e) =>
                      setDraft({
                        ...draft,
                        stage_ring: e.target.value === '' ? null : Number(e.target.value),
                      })
                    }
                    className="mt-1 w-full px-2.5 py-1.5 text-xs font-mono bg-zinc-50 border border-zinc-300 rounded"
                  />
                </label>
                <label className="block">
                  <span className="text-xs font-medium text-zinc-700">stage_ahead</span>
                  <input
                    type="number"
                    placeholder="-"
                    value={draft.stage_ahead ?? ''}
                    onChange={(e) =>
                      setDraft({
                        ...draft,
                        stage_ahead: e.target.value === '' ? null : Number(e.target.value),
                      })
                    }
                    className="mt-1 w-full px-2.5 py-1.5 text-xs font-mono bg-zinc-50 border border-zinc-300 rounded"
                  />
                </label>
                <div className="flex flex-col justify-end gap-1.5 pb-1">
                  <label className="flex items-center gap-2 text-xs text-zinc-700 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={Boolean(draft.cold_lut)}
                      onChange={(e) => setDraft({ ...draft, cold_lut: e.target.checked })}
                      className="accent-zinc-900"
                    />
                    <code className="font-mono">--cold-lut</code>
                  </label>
                  <label className="flex items-center gap-2 text-xs text-zinc-700 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={draft.enabled}
                      onChange={(e) => setDraft({ ...draft, enabled: e.target.checked })}
                      className="accent-zinc-900"
                    />
                    <span>Koşuda aktif</span>
                  </label>
                </div>
              </div>

              <div className="pt-1">
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs font-medium text-zinc-700">
                    expert_profile (--expert-profile · Expert Lock Dosyası)
                  </span>
                  {draft.expert_profile && (
                    <button
                      type="button"
                      onClick={() =>
                        setDraft({
                          ...draft,
                          expert_profile: withCtxFilePath(draft.expert_profile || '', draft.max_context),
                        })
                      }
                      className="text-[11px] font-mono text-zinc-700 hover:text-zinc-950 underline"
                    >
                      -{formatCtxLabel(draft.max_context)} soneki uygula
                    </button>
                  )}
                </div>
                <input
                  type="text"
                  placeholder="/home/.../packs/.../expert-profile-64k.txt"
                  value={draft.expert_profile ?? ''}
                  onChange={(e) => setDraft({ ...draft, expert_profile: e.target.value })}
                  className="mt-1 w-full px-2.5 py-1.5 text-xs font-mono bg-zinc-50 border border-zinc-300 rounded"
                />
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 pt-1">
                <label className="block">
                  <span className="text-xs font-medium text-zinc-700">start_script</span>
                  <input
                    type="text"
                    value={draft.start_script}
                    onChange={(e) => setDraft({ ...draft, start_script: e.target.value })}
                    className="mt-1 w-full px-2.5 py-1.5 text-xs font-mono bg-zinc-50 border border-zinc-300 rounded"
                  />
                </label>
                <label className="block">
                  <span className="text-xs font-medium text-zinc-700">
                    engine_config_path (--config JSON)
                  </span>
                  <input
                    type="text"
                    placeholder="start_script içinden otomatik çözülür"
                    value={draft.engine_config_path ?? ''}
                    onChange={(e) => setDraft({ ...draft, engine_config_path: e.target.value })}
                    className="mt-1 w-full px-2.5 py-1.5 text-xs font-mono bg-zinc-50 border border-zinc-300 rounded"
                  />
                </label>
                <label className="block">
                  <span className="text-xs font-medium text-zinc-700">model_path</span>
                  <input
                    type="text"
                    value={draft.model_path}
                    onChange={(e) => setDraft({ ...draft, model_path: e.target.value })}
                    className="mt-1 w-full px-2.5 py-1.5 text-xs font-mono bg-zinc-50 border border-zinc-300 rounded"
                  />
                </label>
              </div>
            </div>
          </div>
          );
        })()}
      </div>

      {/* Harness Compaction & Global Settings + JSON Exporter */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start pt-4 border-t border-zinc-200">
        {harnessDraft && (
          <div className="lg:col-span-5 bg-white border border-zinc-200 rounded-lg p-5 space-y-4">
            <div className="flex items-center justify-between">
              <h3 className="text-sm font-semibold text-zinc-900">
                Harness & Compaction (settings.json)
              </h3>
              <button
                type="button"
                onClick={handleSaveHarness}
                className="px-3 py-1.5 text-xs font-medium text-white bg-zinc-900 rounded hover:bg-zinc-800"
              >
                Harness Kaydet
              </button>
            </div>

            <div className="grid grid-cols-2 gap-3">
              <label className="block col-span-2">
                <span className="text-xs font-medium text-zinc-700">base_url</span>
                <input
                  type="text"
                  value={harnessDraft.base_url}
                  onChange={(e) =>
                    setHarnessDraft({ ...harnessDraft, base_url: e.target.value })
                  }
                  className="mt-1 w-full px-2.5 py-1.5 text-xs font-mono bg-zinc-50 border border-zinc-300 rounded"
                />
              </label>
              <label className="block">
                <span className="text-xs font-medium text-zinc-700">reserveTokens</span>
                <input
                  type="number"
                  value={harnessDraft.compaction.reserveTokens}
                  onChange={(e) =>
                    setHarnessDraft({
                      ...harnessDraft,
                      compaction: {
                        ...harnessDraft.compaction,
                        reserveTokens: Number(e.target.value),
                      },
                    })
                  }
                  className="mt-1 w-full px-2.5 py-1.5 text-xs font-mono bg-zinc-50 border border-zinc-300 rounded"
                />
              </label>
              <label className="block">
                <span className="text-xs font-medium text-zinc-700">keepRecentTokens</span>
                <input
                  type="number"
                  value={harnessDraft.compaction.keepRecentTokens}
                  onChange={(e) =>
                    setHarnessDraft({
                      ...harnessDraft,
                      compaction: {
                        ...harnessDraft.compaction,
                        keepRecentTokens: Number(e.target.value),
                      },
                    })
                  }
                  className="mt-1 w-full px-2.5 py-1.5 text-xs font-mono bg-zinc-50 border border-zinc-300 rounded"
                />
              </label>
            </div>

            <div className="text-xs text-zinc-500 pt-1">
              Araçlar: <span className="font-mono text-zinc-700">{harnessDraft.tools.join(', ')}</span>
            </div>
          </div>
        )}

        {/* Live Config JSON Inspector & Downloader */}
        <div className="lg:col-span-7 bg-white border border-zinc-200 rounded-lg overflow-hidden">
          <div className="flex flex-wrap items-center justify-between gap-2 px-4 py-2.5 bg-zinc-50 border-b border-zinc-200">
            <div className="flex items-center gap-1">
              {(['profiles.json', 'models.json', 'settings.json'] as const).map((fn) => (
                <button
                  key={fn}
                  type="button"
                  onClick={() => setJsonTab(fn)}
                  className={`px-2.5 py-1 text-xs font-mono rounded ${
                    jsonTab === fn
                      ? 'bg-zinc-900 text-white'
                      : 'text-zinc-600 hover:bg-zinc-200'
                  }`}
                >
                  {fn}
                </button>
              ))}
            </div>
            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={handleCopyJson}
                className="inline-flex items-center gap-1 px-2.5 py-1 text-xs text-zinc-700 bg-white border border-zinc-300 rounded hover:bg-zinc-50"
              >
                {copiedJson ? <Check className="w-3.5 h-3.5 text-emerald-700" /> : <Copy className="w-3.5 h-3.5" />}
                Kopyala
              </button>
              <a
                href={`/api/configs/export/${jsonTab}`}
                download={jsonTab}
                className="inline-flex items-center gap-1 px-2.5 py-1 text-xs text-zinc-700 bg-white border border-zinc-300 rounded hover:bg-zinc-50"
              >
                <Download className="w-3.5 h-3.5" />
                İndir
              </a>
            </div>
          </div>
          <pre className="p-4 h-64 overflow-auto text-xs font-mono text-zinc-800 bg-zinc-50/40">
            {jsonPreviewText}
          </pre>
        </div>
      </div>
    </div>
  );
}

