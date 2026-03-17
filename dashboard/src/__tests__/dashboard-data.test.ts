import { afterEach, describe, expect, it, vi } from 'vitest'

import {
  buildEfficiencyRows,
  buildFrontierRows,
  buildKpis,
  buildTopologySummaries,
  buildTrendRows,
  normalizeResults,
  triggerRunJob,
} from '@/lib/dashboard-data'
import type { ResultsByTopology } from '@/models'

const fixture: ResultsByTopology = {
  single: [
    {
      topology: 'single',
      output: 'a',
      input_tokens: 100,
      output_tokens: 50,
      latency_seconds: 10,
      quality_score: 8,
      quality_reasoning: 'ok',
      timestamp: '2026-03-17T00:00:00.000Z',
    },
  ],
  star: [
    {
      topology: 'star',
      output: 'b',
      input_tokens: 140,
      output_tokens: 80,
      latency_seconds: 14,
      quality_score: 9,
      quality_reasoning: 'ok',
      timestamp: '2026-03-17T00:01:00.000Z',
    },
  ],
  pipeline: [],
  mesh: [],
}

describe('dashboard data transforms', () => {
  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('normalizes topology keys and sorts by timestamp desc', () => {
    const normalized = normalizeResults({
      single: [
        fixture.single[0],
        { ...fixture.single[0], timestamp: '2026-03-17T00:03:00.000Z' },
      ],
    })

    expect(normalized.single).toHaveLength(2)
    expect(normalized.single[0].timestamp).toBe('2026-03-17T00:03:00.000Z')
    expect(normalized.star).toEqual([])
    expect(normalized.pipeline).toEqual([])
    expect(normalized.mesh).toEqual([])
  })

  it('builds KPI values with stable formatting', () => {
    const kpis = buildKpis(fixture)
    expect(kpis).toHaveLength(3)
    expect(kpis[0].label).toBe('Average Quality')
    expect(kpis[0].value).toBe('8.50')
  })

  it('builds trend and topology summary rows', () => {
    const trendRows = buildTrendRows(fixture)
    const summaries = buildTopologySummaries(fixture)

    expect(trendRows).toHaveLength(2)
    expect(trendRows[0].index).toBe(1)
    expect(summaries.find((row) => row.topology === 'single')?.tokens).toBe(150)
  })

  it('builds frontier and efficiency metrics', () => {
    const frontier = buildFrontierRows(fixture)
    const efficiency = buildEfficiencyRows(fixture)

    expect(frontier).toHaveLength(2)
    expect(frontier.every((row) => typeof row.isPareto === 'boolean')).toBe(true)
    expect(efficiency.find((row) => row.topology === 'single')?.qualityPer1kTokens).toBeGreaterThan(
      0,
    )
    expect(efficiency.find((row) => row.topology === 'single')?.qualityPerSecond).toBeGreaterThan(
      0,
    )
  })

  it('triggers run jobs through api endpoint', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue({
      ok: true,
      json: async () => ({}),
    } as Response)
    await expect(triggerRunJob({ topology: 'single', params: { max_tokens: 512 } })).resolves.toBe(
      undefined,
    )
  })
})
