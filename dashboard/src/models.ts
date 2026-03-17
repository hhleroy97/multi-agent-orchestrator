export type Topology = 'single' | 'star' | 'pipeline' | 'mesh'

export type BenchmarkRun = {
  topology: Topology
  run_id?: string
  topology_params?: Record<string, unknown> | null
  output: string
  input_tokens: number
  output_tokens: number
  latency_seconds: number
  quality_score: number
  quality_reasoning: string
  timestamp: string
}

export type ResultsByTopology = Record<Topology, BenchmarkRun[]>

export type KpiMetric = {
  label: string
  value: string
  delta: string
  trend: 'up' | 'down'
}

export type TraceEvent = {
  seq: number
  timestamp: string
  kind: string
  agent: string
  stage: string
  content: string
  input_tokens?: number
  output_tokens?: number
  quality_score?: number
}

export type RunTrace = {
  run_id: string
  topology: Topology
  task_prompt: string
  status: 'running' | 'completed' | 'failed'
  started_at: string
  completed_at: string | null
  final_output: string
  error: string | null
  events: TraceEvent[]
}

export type TracesByTopology = Record<Topology, RunTrace[]>

export type TopologyRunParams = Record<string, unknown>

export type RunRequest = {
  topology: Topology | 'all'
  judge?: boolean
  params?: TopologyRunParams | Record<Topology, TopologyRunParams>
}
