export type SuiteType = 'coding' | 'daily' | 'general';

export interface BenchmarkCase {
  id: string;
  shortCode: string;
  suite: SuiteType;
  category: string;
  weight: number;
  timeout_s: number;
  expected_context_tier: string;
  required_tools: string[];
  must_use_tools: string[];
  protected_files: string[];
  tags: string[];
  manual_review: boolean;
  max_score: number;
  prompt: string;
}

export interface EngineMetadata {
  backend: string;
  start_script: string;
  model_path: string;
  draft_model_path: string;
  expert_profile?: string;
  max_context: string;
  kv_cache_quant: string;
  kv_whole: boolean;
  prompt_batch: number | null;
  expert_swaps: number | null;
  defer_rank: number | null;
  threads: number | null;
  conversation_cache_mib?: number | null;
  prompt_cache: string;
  vram_reserve_mib: number | null;
  stage_ring?: number | null;
  stage_ahead?: number | null;
  cold_lut?: boolean;
}

export interface SamplingConfig {
  temperature: number;
  top_p: number;
  top_k: number;
  repeat_penalty: number;
  presence_penalty?: number | null;
}

export interface ModelProfile {
  name: string;
  display_name: string;
  enabled: boolean;
  provider: string;
  model_id: string;
  reasoning: boolean;
  backend: string;
  start_script: string;
  engine_config_path?: string;
  model_path: string;
  draft_model_path: string;
  expert_profile?: string;
  max_context: string;
  kv_cache_quant: string;
  kv_whole: boolean;
  prompt_batch: number | null;
  expert_swaps: number | null;
  defer_rank: number | null;
  threads: number | null;
  conversation_cache_mib?: number | null;
  prompt_cache: string;
  vram_reserve_mib: number | null;
  stage_ring?: number | null;
  stage_ahead?: number | null;
  cold_lut?: boolean;
  reasoning_budget_tokens?: number | null;
  max_tokens: number;
  size_gb: number | null;
  sampling: SamplingConfig;
}

export interface RunSettingsSnapshot {
  model: string;
  max_context: string;
  kv_cache_quant: string;
  kv_whole: boolean;
  max_tokens: number;
  sampling: SamplingConfig;
  backend: string;
  threads: number | null;
  prompt_batch: number | null;
  expert_swaps: number | null;
  defer_rank: number | null;
  vram_reserve_mib: number | null;
  compaction: {
    enabled: boolean;
    reserveTokens: number;
    keepRecentTokens: number;
  };
  sandbox: boolean;
  runs_per_case: number;
}

export interface LeaderboardEntry {
  batch_id: string;
  covered: number;
  n_scored_total: number;
  date: string;
  model: string;
  kv_quant: string;
  ctx: string;
  max_tokens?: number;
  sampling: string;
  prefill_tok_s: number | null;
  decode_tok_s: number | null;
  total_cases: number;
  passed: number;
  total_attempts: number;
  pass_pct: number;
  mean_score: number;
  weighted_score: number;
  coding_score: number | null;
  daily_score: number | null;
  general_score: number | null;
  mean_output_tokens: number;
  mean_tokens: number;
  mean_compactions: number;
  mean_elapsed_s: number;
  dataset?: 'current' | 'archive' | 'custom';
  case_scores?: Record<string, number | null>;
  settings_snapshot?: RunSettingsSnapshot;
  system_probe?: {
    expert_hit_pct: number | null;
    mem_available_mib: number | null;
    mem_psi_some_avg10: number | null;
  };
}

export interface ManualReviewEntry {
  id: string;
  dataset: 'current' | 'archive';
  batch_id: string;
  model: string;
  case_id: string;
  run: string;
  score: number | null;
  artifact_file: string;
  note: string;
}

export interface AblationRow {
  model: string;
  case_id: string;
  score_4096: number;
  score_16384: number;
}

export interface ParetoRow {
  model: string;
  batch_id: string;
  overall: number;
  coding: number;
  daily: number;
  general: number;
  decode_tok_s: number;
  size_gb: number | null;
  status: 'tut' | 'ELENEBILIR';
  dominated_by: string[];
}

export interface HarnessConfig {
  base_url: string;
  startup_timeout_s: number;
  harness: string;
  pi_version: string;
  defaultProvider: string;
  defaultModel: string;
  sandbox: boolean;
  compaction: {
    enabled: boolean;
    reserveTokens: number;
    keepRecentTokens: number;
  };
  tools: string[];
  extensions: string[];
  hardware_reference: {
    cpu: string;
    gpu: string;
    os: string;
    engine: string;
    commit: string;
    notes: string[];
  };
}

export type LogLevel = 'info' | 'step' | 'tool' | 'metric' | 'warn' | 'error' | 'pass';

export interface RunLogLine {
  ts: string;
  level: LogLevel;
  source: string;
  message: string;
}

export interface BenchRunConfig {
  models: string[];
  cases: string[];
  runs: number;
  resumeBatchId: string;
  sandbox: boolean;
  baseUrl: string;
  startupTimeoutS: number;
  executionMode: 'auto' | 'simulate';
}

export interface BenchJob {
  id: string;
  batch_id: string;
  status: 'running' | 'completed' | 'failed' | 'stopped';
  mode: 'python-local' | 'simulation';
  started_at: string;
  finished_at: string | null;
  config: BenchRunConfig;
  settings_snapshots: Record<string, RunSettingsSnapshot>;
  total_tasks: number;
  completed_tasks: number;
  current_task: string;
  logs: RunLogLine[];
  results_summary: Array<{
    model: string;
    case_id: string;
    run_index: number;
    score: number;
    prefill_tok_s: number | null;
    decode_tok_s: number | null;
    compactions: number;
    elapsed_s: number;
    tool_calls: number;
    expert_hit_pct: number | null;
  }>;
}

