import { render, screen, waitFor } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import App from '@/App'

const responsePayload = {
  single: [
    {
      topology: 'single',
      output: 'x',
      input_tokens: 100,
      output_tokens: 80,
      latency_seconds: 9,
      quality_score: 7.9,
      quality_reasoning: 'ok',
      timestamp: '2026-03-17T10:00:00.000Z',
    },
  ],
  star: [],
  pipeline: [],
  mesh: [],
}

const tracesPayload = {
  single: [],
  star: [],
  pipeline: [],
  mesh: [],
}

describe('App', () => {
  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('renders the dashboard shell and loads API data', async () => {
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = String(input)
      if (url.includes('/api/traces')) {
        return {
          ok: true,
          json: async () => tracesPayload,
        } as Response
      }
      return {
        ok: true,
        json: async () => responsePayload,
      } as Response
    })

    render(<App />)

    expect(screen.getByText('Orchestration Performance Dashboard')).toBeInTheDocument()
    expect(screen.getByRole('combobox', { name: 'Filter topology' })).toBeInTheDocument()
    await waitFor(() => {
      expect(screen.getByText('Run Details')).toBeInTheDocument()
    })
    expect(screen.getByText('Execution Graph')).toBeInTheDocument()
  })
})
