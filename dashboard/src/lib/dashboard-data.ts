import type {
  BenchmarkRun,
  KpiMetric,
  ResultsByTopology,
  RunRequest,
  Topology,
  TracesByTopology,
} from '@/models'

const TOPOLOGIES: Topology[] = ['single', 'star', 'pipeline', 'mesh']

const emptyResults = (): ResultsByTopology => ({
  single: [],
  star: [],
  pipeline: [],
  mesh: [],
})

export async function fetchResults(): Promise<ResultsByTopology> {
  try {
    const response = await fetch('/api/results')
    if (!response.ok) {
      throw new Error('Could not load API results')
    }
    const payload = (await response.json()) as Partial<ResultsByTopology>
    return normalizeResults(payload)
  } catch {
    return sampleResults
  }
}

export async function fetchTraces(): Promise<TracesByTopology> {
  try {
    const response = await fetch('/api/traces')
    if (!response.ok) {
      throw new Error('Could not load trace API')
    }
    const payload = (await response.json()) as Partial<TracesByTopology>
    return normalizeTraces(payload)
  } catch {
    return emptyTraces()
  }
}

export async function triggerRunJob(request: RunRequest): Promise<void> {
  const response = await fetch('/api/run', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(request),
  })
  if (!response.ok) {
    const payload = (await response.json().catch(() => ({}))) as { error?: string }
    throw new Error(payload.error ?? 'Failed to launch run job')
  }
}

export function normalizeResults(payload: Partial<ResultsByTopology>): ResultsByTopology {
  const normalized = emptyResults()
  for (const topology of TOPOLOGIES) {
    const runs = payload[topology] ?? []
    normalized[topology] = [...runs].sort(
      (a, b) => new Date(b.timestamp).getTime() - new Date(a.timestamp).getTime(),
    )
  }
  return normalized
}

export function normalizeTraces(payload: Partial<TracesByTopology>): TracesByTopology {
  const normalized = emptyTraces()
  for (const topology of TOPOLOGIES) {
    const runs = payload[topology] ?? []
    normalized[topology] = [...runs].sort(
      (a, b) => new Date(b.started_at).getTime() - new Date(a.started_at).getTime(),
    )
  }
  return normalized
}

export function flattenResults(results: ResultsByTopology): BenchmarkRun[] {
  return TOPOLOGIES.flatMap((topology) => results[topology])
}

export function buildKpis(results: ResultsByTopology): KpiMetric[] {
  const allRuns = flattenResults(results)
  const previousRuns = allRuns.slice(1)
  const avgQuality = average(allRuns.map((run) => run.quality_score))
  const prevAvgQuality = average(previousRuns.map((run) => run.quality_score))
  const avgLatency = average(allRuns.map((run) => run.latency_seconds))
  const prevAvgLatency = average(previousRuns.map((run) => run.latency_seconds))
  const totalTokens = allRuns.reduce(
    (sum, run) => sum + run.input_tokens + run.output_tokens,
    0,
  )
  const prevTotalTokens = previousRuns.reduce(
    (sum, run) => sum + run.input_tokens + run.output_tokens,
    0,
  )

  return [
    {
      label: 'Average Quality',
      value: avgQuality.toFixed(2),
      delta: signedPercent(avgQuality, prevAvgQuality),
      trend: avgQuality >= prevAvgQuality ? 'up' : 'down',
    },
    {
      label: 'Average Latency',
      value: `${avgLatency.toFixed(2)}s`,
      delta: signedPercent(avgLatency, prevAvgLatency),
      trend: avgLatency <= prevAvgLatency ? 'up' : 'down',
    },
    {
      label: 'Token Consumption',
      value: totalTokens.toLocaleString(),
      delta: signedPercent(totalTokens, prevTotalTokens),
      trend: totalTokens <= prevTotalTokens ? 'up' : 'down',
    },
  ]
}

export function buildTrendRows(results: ResultsByTopology) {
  return flattenResults(results)
    .slice()
    .sort((a, b) => new Date(a.timestamp).getTime() - new Date(b.timestamp).getTime())
    .map((run, index) => ({
      index: index + 1,
      topology: run.topology,
      quality: Number(run.quality_score.toFixed(2)),
      latency: Number(run.latency_seconds.toFixed(2)),
      totalTokens: run.input_tokens + run.output_tokens,
    }))
}

export function buildTopologySummaries(results: ResultsByTopology) {
  return TOPOLOGIES.map((topology) => {
    const runs = results[topology]
    const totalTokens = runs.reduce((sum, run) => sum + run.input_tokens + run.output_tokens, 0)
    const avgQuality = average(runs.map((run) => run.quality_score))
    const avgLatency = average(runs.map((run) => run.latency_seconds))
    const avgTokens = runs.length > 0 ? totalTokens / runs.length : 0
    return {
      topology,
      runs: runs.length,
      quality: avgQuality,
      latency: avgLatency,
      tokens: totalTokens,
      avgTokens,
      qualityPer1kTokens: avgTokens > 0 ? avgQuality / (avgTokens / 1000) : 0,
      qualityPerSecond: avgLatency > 0 ? avgQuality / avgLatency : 0,
    }
  })
}

export function buildFrontierRows(results: ResultsByTopology) {
  const rows = buildTopologySummaries(results)
    .filter((row) => row.runs > 0)
    .map((row) => ({
      topology: row.topology,
      quality: Number(row.quality.toFixed(3)),
      costPer1kTokens: Number((row.avgTokens / 1000).toFixed(3)),
      qualityPer1kTokens: Number(row.qualityPer1kTokens.toFixed(3)),
      qualityPerSecond: Number(row.qualityPerSecond.toFixed(3)),
    }))

  return rows.map((row) => ({
    ...row,
    isPareto: isParetoPoint(rows, row),
  }))
}

export function buildEfficiencyRows(results: ResultsByTopology) {
  return buildTopologySummaries(results)
    .filter((row) => row.runs > 0)
    .map((row) => ({
      topology: row.topology,
      runs: row.runs,
      qualityPer1kTokens: Number(row.qualityPer1kTokens.toFixed(3)),
      qualityPerSecond: Number(row.qualityPerSecond.toFixed(3)),
    }))
}

function average(values: number[]): number {
  if (values.length === 0) {
    return 0
  }
  return values.reduce((sum, value) => sum + value, 0) / values.length
}

function signedPercent(current: number, previous: number): string {
  if (!previous) {
    return '+0.0%'
  }
  const diff = ((current - previous) / previous) * 100
  return `${diff >= 0 ? '+' : ''}${diff.toFixed(1)}%`
}

function isParetoPoint(
  all: Array<{ quality: number; costPer1kTokens: number }>,
  target: { quality: number; costPer1kTokens: number },
): boolean {
  return !all.some((candidate) => {
    const noWorse =
      candidate.quality >= target.quality &&
      candidate.costPer1kTokens <= target.costPer1kTokens
    const strictlyBetter =
      candidate.quality > target.quality ||
      candidate.costPer1kTokens < target.costPer1kTokens
    return noWorse && strictlyBetter
  })
}

function emptyTraces(): TracesByTopology {
  return {
    single: [],
    star: [],
    pipeline: [],
    mesh: [],
  }
}

const sampleResults: ResultsByTopology = {
  single: [
    {
      topology: 'single',
      output: 'Single-agent output for baseline.',
      input_tokens: 760,
      output_tokens: 618,
      latency_seconds: 17.25,
      quality_score: 8.5,
      quality_reasoning: 'Strong baseline synthesis with balanced contrast.',
      timestamp: '2026-03-17T10:35:14.061037+00:00',
    },
  ],
  star: [
    {
      topology: 'star',
      output: 'Star topology synthesis output.',
      input_tokens: 4111,
      output_tokens: 1838,
      latency_seconds: 33.81,
      quality_score: 8.5,
      quality_reasoning: 'Broad coverage with clear contradiction handling.',
      timestamp: '2026-03-17T10:35:53.866765+00:00',
    },
  ],
  pipeline: [
    {
      topology: 'pipeline',
      output: 'Pipeline topology synthesis output.',
      input_tokens: 2593,
      output_tokens: 1587,
      latency_seconds: 39.95,
      quality_score: 8.5,
      quality_reasoning: 'Clear drafting and critique integration.',
      timestamp: '2026-03-17T10:36:40.049340+00:00',
    },
  ],
  mesh: [
    {
      topology: 'mesh',
      output: 'Mesh topology synthesis output.',
      input_tokens: 9597,
      output_tokens: 3717,
      latency_seconds: 92.85,
      quality_score: 10,
      quality_reasoning: 'Highest quality score with concise synthesis.',
      timestamp: '2026-03-17T11:15:20.370524+00:00',
    },
  ],
}
