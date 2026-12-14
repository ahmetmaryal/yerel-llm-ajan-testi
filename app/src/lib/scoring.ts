import type {
  BenchmarkCase,
  LeaderboardEntry,
  ModelProfile,
  ParetoRow,
  SuiteType,
} from '../types';

/**
 * Exact /metrics throughput calculation from GEMINI.md and runner/run_bench.py:
 *   Prefill (t/s): (totals["prompt_tokens"] - totals["reused"]) / (totals["prompt_ms"] / 1000.0)
 *   Decode (t/s):  totals["output_tokens"] / (totals["decode_ms"] / 1000.0)
 */
export function computeMetricsThroughput(totals: {
  prompt_tokens: number;
  reused: number;
  prompt_ms: number;
  output_tokens: number;
  decode_ms: number;
}): {
  fresh_prompt_tokens: number;
  prompt_s: number;
  decode_s: number;
  prefill_tok_s: number | null;
  decode_tok_s: number | null;
} {
  const fresh = Math.max(0, Number(totals.prompt_tokens || 0) - Number(totals.reused || 0));
  const prompt_s = Number(totals.prompt_ms || 0) / 1000.0;
  const out = Number(totals.output_tokens || 0);
  const decode_s = Number(totals.decode_ms || 0) / 1000.0;

  return {
    fresh_prompt_tokens: fresh,
    prompt_s: Number(prompt_s.toFixed(3)),
    decode_s: Number(decode_s.toFixed(3)),
    prefill_tok_s: fresh > 0 && prompt_s > 0 ? Number((fresh / prompt_s).toFixed(1)) : null,
    decode_tok_s: out > 0 && decode_s > 0 ? Number((out / decode_s).toFixed(1)) : null,
  };
}

/**
 * Exact weighted category score calculation from runner/update_leaderboard.py:
 * Excludes manual_review cases and null scores.
 */
export function computeScoresFromCases(
  caseScores: Record<string, number | null>,
  allCases: BenchmarkCase[]
): {
  weighted_score: number;
  mean_score: number;
  coding_score: number | null;
  daily_score: number | null;
  general_score: number | null;
  passed: number;
  covered: number;
} {
  let totalW = 0;
  let weightedSum = 0;
  let rawSum = 0;
  let covered = 0;
  let passed = 0;

  const bySuite: Record<SuiteType, Array<[number, number]>> = {
    coding: [],
    daily: [],
    general: [],
  };

  for (const c of allCases) {
    if (c.manual_review) continue;
    const sc = caseScores[c.shortCode] ?? caseScores[c.id];
    if (sc === null || sc === undefined || Number.isNaN(sc)) continue;

    covered += 1;
    rawSum += sc;
    if (sc >= 100) passed += 1;

    if (c.weight > 0) {
      weightedSum += sc * c.weight;
      totalW += c.weight;
      bySuite[c.suite].push([sc, c.weight]);
    }
  }

  const weighted_score = totalW > 0 ? Number((weightedSum / totalW).toFixed(2)) : 0;
  const mean_score = covered > 0 ? Number((rawSum / covered).toFixed(2)) : 0;

  const calcSuite = (items: Array<[number, number]>): number | null => {
    const sw = items.reduce((acc, [, w]) => acc + w, 0);
    if (sw <= 0) return null;
    const ssum = items.reduce((acc, [sc, w]) => acc + sc * w, 0);
    return Number((ssum / sw).toFixed(2));
  };

  return {
    weighted_score,
    mean_score,
    coding_score: calcSuite(bySuite.coding),
    daily_score: calcSuite(bySuite.daily),
    general_score: calcSuite(bySuite.general),
    passed,
    covered,
  };
}

/**
 * Exact Pareto dominance engine ported from scripts/eleme.py:
 * Filters to `eleme`-tagged scenarios (03, 05, 07, 12, 13, 17, 19)
 * and compares coding, daily, general, decode_tok_s, and optional model size (GB).
 */
export function computeParetoAnalysis(
  entries: LeaderboardEntry[],
  allCases: BenchmarkCase[],
  profiles: ModelProfile[],
  tolScore = 5.0,
  tolSpeedPct = 10.0
): {
  rows: ParetoRow[];
  screenCaseIds: string[];
  freedGb: number;
} {
  const screenCases = allCases.filter((c) => c.tags.includes('eleme'));
  const screenCaseIds = screenCases.map((c) => c.id);
  const tolP = tolSpeedPct / 100.0;
  const profileMap = new Map(profiles.map((p) => [p.name, p]));

  const wmean = (items: Array<[number, number]>): number => {
    const tw = items.reduce((acc, [, w]) => acc + w, 0);
    return tw > 0 ? items.reduce((acc, [s, w]) => acc + s * w, 0) / tw : 0;
  };

  const candidates: Array<Omit<ParetoRow, 'status' | 'dominated_by'>> = [];

  for (const entry of entries) {
    const scores = entry.case_scores || {};
    const hasAllScreen = screenCases.every((c) => {
      const val = scores[c.shortCode] ?? scores[c.id];
      return val !== null && val !== undefined;
    });
    if (!hasAllScreen) continue;

    const bySuite: Record<SuiteType, Array<[number, number]>> = {
      coding: [],
      daily: [],
      general: [],
    };

    for (const c of screenCases) {
      const val = Number(scores[c.shortCode] ?? scores[c.id] ?? 0);
      bySuite[c.suite].push([val, c.weight]);
    }

    const allItems = [...bySuite.coding, ...bySuite.daily, ...bySuite.general];
    const prof = profileMap.get(entry.model);

    candidates.push({
      model: entry.model,
      batch_id: entry.batch_id,
      overall: Number(wmean(allItems).toFixed(1)),
      coding: Number(wmean(bySuite.coding).toFixed(1)),
      daily: Number(wmean(bySuite.daily).toFixed(1)),
      general: Number(wmean(bySuite.general).toFixed(1)),
      decode_tok_s: Number((entry.decode_tok_s ?? 0).toFixed(1)),
      size_gb: prof?.size_gb ?? null,
    });
  }

  const better = (
    a: Omit<ParetoRow, 'status' | 'dominated_by'>,
    b: Omit<ParetoRow, 'status' | 'dominated_by'>
  ): boolean => {
    const nw: boolean[] = [];
    const cb: boolean[] = [];

    for (const k of ['coding', 'daily', 'general'] as const) {
      nw.push(a[k] >= b[k] - tolScore);
      cb.push(a[k] > b[k] + tolScore);
    }

    nw.push(a.decode_tok_s >= b.decode_tok_s * (1 - tolP));
    cb.push(a.decode_tok_s > b.decode_tok_s * (1 + tolP));

    if (a.size_gb && b.size_gb) {
      nw.push(a.size_gb <= b.size_gb * 1.05);
      cb.push(a.size_gb < b.size_gb * 0.95);
    }

    return nw.every(Boolean) && cb.some(Boolean);
  };

  candidates.sort((a, b) => b.overall - a.overall);

  let freedGb = 0;
  const rows: ParetoRow[] = candidates.map((row) => {
    const dominatedBy = candidates
      .filter((other) => other !== row && better(other, row))
      .map((other) => other.model);
    if (dominatedBy.length > 0 && row.size_gb) {
      freedGb += row.size_gb;
    }
    return {
      ...row,
      status: dominatedBy.length > 0 ? 'ELENEBILIR' : 'tut',
      dominated_by: dominatedBy,
    };
  });

  return {
    rows,
    screenCaseIds,
    freedGb: Number(freedGb.toFixed(1)),
  };
}
