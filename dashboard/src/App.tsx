import { useEffect, useMemo, useState } from 'react'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Scatter,
  ScatterChart,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { Activity, Clock3, RefreshCcw, Sparkles } from 'lucide-react'

import { NetworkDiagramView } from '@/components/NetworkDiagramView'
import { TraceExecutionGraph } from '@/components/TraceExecutionGraph'
import { Badge } from '@/components/ui/badgex'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/cardx'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/tablex'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabsx'
import {
  buildKpis,
  buildEfficiencyRows,
  buildFrontierRows,
  buildTopologySummaries,
  buildTrendRows,
  fetchResults,
  fetchTraces,
  triggerRunJob,
} from '@/lib/dashboard-data'
import type { ResultsByTopology, Topology, TracesByTopology } from '@/models'

const topologyLabels: Record<Topology, string> = {
  single: 'Single',
  star: 'Star',
  pipeline: 'Pipeline',
  mesh: 'Mesh',
}

const allTopologies: Topology[] = ['single', 'star', 'pipeline', 'mesh']

const initialResults: ResultsByTopology = {
  single: [],
  star: [],
  pipeline: [],
  mesh: [],
}

const initialTraces: TracesByTopology = {
  single: [],
  star: [],
  pipeline: [],
  mesh: [],
}

function App() {
  const [results, setResults] = useState<ResultsByTopology>(initialResults)
  const [traces, setTraces] = useState<TracesByTopology>(initialTraces)
  const [selectedTopology, setSelectedTopology] = useState<Topology | 'all'>('all')
  const [selectedTraceTopology, setSelectedTraceTopology] = useState<Topology>('single')
  const [selectedRunId, setSelectedRunId] = useState<string>('')
  const [isPlaying, setIsPlaying] = useState(false)
  const [playbackIndex, setPlaybackIndex] = useState(0)
  const [refreshing, setRefreshing] = useState(false)
  const [runTopology, setRunTopology] = useState<Topology | 'all'>('single')
  const [runWithJudge, setRunWithJudge] = useState(true)
  const [runBusy, setRunBusy] = useState(false)
  const [runError, setRunError] = useState<string | null>(null)
  const [singleMaxTokens, setSingleMaxTokens] = useState(1024)
  const [starWorkerCount, setStarWorkerCount] = useState(3)
  const [starWorkerMaxTokens, setStarWorkerMaxTokens] = useState(512)
  const [starFinalMaxTokens, setStarFinalMaxTokens] = useState(1024)
  const [pipelineDraftMaxTokens, setPipelineDraftMaxTokens] = useState(1024)
  const [pipelineCritiqueMaxTokens, setPipelineCritiqueMaxTokens] = useState(512)
  const [pipelineRefineMaxTokens, setPipelineRefineMaxTokens] = useState(1024)
  const [meshAgentCount, setMeshAgentCount] = useState(3)
  const [meshRounds, setMeshRounds] = useState(2)
  const [meshAgentMaxTokens, setMeshAgentMaxTokens] = useState(512)
  const [meshFinalMaxTokens, setMeshFinalMaxTokens] = useState(1024)

  const refresh = async () => {
    setRefreshing(true)
    const [resultsData, tracesData] = await Promise.all([fetchResults(), fetchTraces()])
    setResults(resultsData)
    setTraces(tracesData)
    setRefreshing(false)
  }

  useEffect(() => {
    void refresh()
    const interval = window.setInterval(() => {
      void refresh()
    }, 5000)
    return () => window.clearInterval(interval)
  }, [])

  const kpis = useMemo(() => buildKpis(results), [results])
  const trendRows = useMemo(() => buildTrendRows(results), [results])
  const topologySummaries = useMemo(() => buildTopologySummaries(results), [results])
  const frontierRows = useMemo(() => buildFrontierRows(results), [results])
  const efficiencyRows = useMemo(() => buildEfficiencyRows(results), [results])
  const traceRuns = useMemo(
    () => traces[selectedTraceTopology],
    [traces, selectedTraceTopology],
  )
  const selectedRun = useMemo(
    () => traceRuns.find((run) => run.run_id === selectedRunId) ?? traceRuns[0] ?? null,
    [traceRuns, selectedRunId],
  )
  const playbackEvents = selectedRun?.events ?? []
  const boundedIndex =
    playbackEvents.length === 0 ? 0 : Math.min(playbackIndex, playbackEvents.length - 1)
  const activeEvent = playbackEvents[boundedIndex]
  const playbackOutput = activeEvent?.content ?? selectedRun?.final_output ?? 'No trace output yet.'
  const activeResults =
    selectedTopology === 'all'
      ? allTopologies.flatMap((topology) => results[topology])
      : results[selectedTopology]

  const singleParams = { max_tokens: singleMaxTokens }
  const starParams = {
    worker_count: starWorkerCount,
    worker_max_tokens: starWorkerMaxTokens,
    final_max_tokens: starFinalMaxTokens,
  }
  const pipelineParams = {
    draft_max_tokens: pipelineDraftMaxTokens,
    critique_max_tokens: pipelineCritiqueMaxTokens,
    refine_max_tokens: pipelineRefineMaxTokens,
  }
  const meshParams = {
    agent_count: meshAgentCount,
    rounds: meshRounds,
    agent_max_tokens: meshAgentMaxTokens,
    final_max_tokens: meshFinalMaxTokens,
  }

  const launchRun = async () => {
    setRunError(null)
    setRunBusy(true)
    try {
      if (runTopology === 'all') {
        await triggerRunJob({
          topology: 'all',
          params: {
            single: singleParams,
            star: starParams,
            pipeline: pipelineParams,
            mesh: meshParams,
          },
        })
      } else {
        const paramsByTopology = {
          single: singleParams,
          star: starParams,
          pipeline: pipelineParams,
          mesh: meshParams,
        } as const
        await triggerRunJob({
          topology: runTopology,
          judge: runWithJudge,
          params: paramsByTopology[runTopology],
        })
      }
      await refresh()
    } catch (error) {
      setRunError(error instanceof Error ? error.message : 'Failed to run job')
    } finally {
      setRunBusy(false)
    }
  }
  const playbackPanel = (
    <Card className="mt-4">
      <CardHeader>
        <CardTitle>Interaction Playback</CardTitle>
        <CardDescription>
          Replay agent-to-agent interactions and inspect the aggregated output.
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        <div className="flex flex-wrap items-center gap-2">
          <select
            aria-label="Trace topology"
            className="h-9 rounded-md border border-border bg-background px-3 text-sm"
            value={selectedTraceTopology}
            onChange={(event) => setSelectedTraceTopology(event.target.value as Topology)}
          >
            {allTopologies.map((topology) => (
              <option key={topology} value={topology}>
                {topologyLabels[topology]}
              </option>
            ))}
          </select>

          <select
            aria-label="Trace run"
            className="h-9 min-w-72 rounded-md border border-border bg-background px-3 text-sm"
            value={selectedRun?.run_id ?? ''}
            onChange={(event) => {
              setSelectedRunId(event.target.value)
              setPlaybackIndex(0)
              setIsPlaying(false)
            }}
          >
            {traceRuns.length === 0 ? (
              <option value="">No runs yet</option>
            ) : (
              traceRuns.map((run) => (
                <option key={run.run_id} value={run.run_id}>
                  {new Date(run.started_at).toLocaleString()} - {run.status}
                </option>
              ))
            )}
          </select>

          <Button
            variant="outline"
            size="sm"
            onClick={() => setIsPlaying((playing) => !playing)}
            disabled={playbackEvents.length === 0}
          >
            {isPlaying ? 'Pause' : 'Play'}
          </Button>
          <Button
            variant="ghost"
            size="sm"
            onClick={() => {
              setPlaybackIndex(Math.max(playbackEvents.length - 1, 0))
              setIsPlaying(false)
            }}
            disabled={playbackEvents.length === 0}
          >
            Jump to Live
          </Button>
        </div>

        <div>
          <input
            type="range"
            min={0}
            max={Math.max(playbackEvents.length - 1, 0)}
            value={boundedIndex}
            onChange={(event) => {
              setPlaybackIndex(Number(event.target.value))
              setIsPlaying(false)
            }}
            className="w-full"
            disabled={playbackEvents.length === 0}
          />
          <p className="mt-1 text-xs text-muted-foreground">
            Event {playbackEvents.length === 0 ? 0 : boundedIndex + 1} of {playbackEvents.length}
            {selectedRun ? ` • status: ${selectedRun.status}` : ''}
          </p>
        </div>

        <div className="grid gap-3 lg:grid-cols-[1fr_1.3fr]">
          <div className="rounded-lg border border-border/80 bg-muted/30 p-3">
            <h4 className="text-xs font-semibold uppercase tracking-[0.12em] text-muted-foreground">
              Event Stream
            </h4>
            <div className="mt-2 max-h-64 overflow-auto space-y-2 text-xs">
              {playbackEvents.map((event, index) => (
                <button
                  key={`${event.seq}-${event.timestamp}`}
                  type="button"
                  onClick={() => {
                    setPlaybackIndex(index)
                    setIsPlaying(false)
                  }}
                  className={`w-full rounded-md border px-2 py-2 text-left ${
                    index === boundedIndex
                      ? 'border-primary bg-primary/5'
                      : 'border-border bg-background'
                  }`}
                >
                  <div className="font-semibold">
                    {event.agent} • {event.stage}
                  </div>
                  <div className="text-muted-foreground">
                    {new Date(event.timestamp).toLocaleTimeString()}
                  </div>
                </button>
              ))}
            </div>
          </div>

          <div className="rounded-lg border border-border/80 bg-background p-3">
            <h4 className="text-xs font-semibold uppercase tracking-[0.12em] text-muted-foreground">
              Output Snapshot
            </h4>
            <pre className="mt-2 max-h-64 overflow-auto whitespace-pre-wrap text-xs leading-relaxed text-foreground">
              {playbackOutput}
            </pre>
          </div>
        </div>
      </CardContent>
    </Card>
  )

  useEffect(() => {
    if (traceRuns.length === 0) {
      setSelectedRunId('')
      setPlaybackIndex(0)
      setIsPlaying(false)
      return
    }
    const hasSelectedRun = traceRuns.some((run) => run.run_id === selectedRunId)
    if (!hasSelectedRun) {
      setSelectedRunId(traceRuns[0].run_id)
      setPlaybackIndex(0)
      setIsPlaying(false)
    }
  }, [traceRuns, selectedRunId])

  useEffect(() => {
    if (!selectedRun) {
      return
    }
    setPlaybackIndex((current) =>
      selectedRun.events.length === 0 ? 0 : Math.min(current, selectedRun.events.length - 1),
    )
  }, [selectedRun])

  useEffect(() => {
    if (!isPlaying || playbackEvents.length === 0) {
      return
    }
    const timer = window.setInterval(() => {
      setPlaybackIndex((current) => {
        const next = current + 1
        if (next >= playbackEvents.length) {
          return playbackEvents.length - 1
        }
        return next
      })
    }, 850)
    return () => window.clearInterval(timer)
  }, [isPlaying, playbackEvents.length])

  return (
    <div className="min-h-screen bg-background text-foreground">
      <div className="mx-auto flex w-full max-w-[1380px] flex-col gap-6 px-6 py-7 lg:px-10">
        <header className="grid gap-4 rounded-2xl border border-border/70 bg-card/70 p-5 backdrop-blur-xl lg:grid-cols-[1.4fr_1fr]">
          <div>
            <Badge className="mb-3">Agent Topology Intelligence</Badge>
            <h1 className="text-2xl font-semibold leading-tight lg:text-3xl">
              Orchestration Performance Dashboard
            </h1>
            <p className="mt-2 max-w-2xl text-sm text-muted-foreground">
              A Power BI-style workspace for quality, latency, and token analytics across single,
              star, pipeline, and mesh networks.
            </p>
          </div>
          <div className="flex items-center justify-start gap-3 lg:justify-end">
            <select
              aria-label="Filter topology"
              className="h-9 rounded-md border border-border bg-background px-3 text-sm outline-none ring-primary transition focus:ring-2"
              value={selectedTopology}
              onChange={(event) => setSelectedTopology(event.target.value as Topology | 'all')}
            >
              <option value="all">All Topologies</option>
              {allTopologies.map((topology) => (
                <option key={topology} value={topology}>
                  {topologyLabels[topology]}
                </option>
              ))}
            </select>
            <Button variant="outline" size="sm" onClick={() => void refresh()} disabled={refreshing}>
              <RefreshCcw className={`mr-1.5 size-3.5 ${refreshing ? 'animate-spin' : ''}`} />
              Refresh
            </Button>
          </div>
        </header>

        <Card>
          <CardHeader>
            <CardTitle>Run Jobs</CardTitle>
            <CardDescription>
              Parameterize topology behavior and launch jobs directly from the dashboard.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="grid gap-3 md:grid-cols-3 xl:grid-cols-5">
              <label className="space-y-1 text-xs">
                <span className="font-semibold uppercase tracking-[0.12em] text-muted-foreground">
                  Topology
                </span>
                <select
                  className="h-9 w-full rounded-md border border-border bg-background px-3 text-sm"
                  value={runTopology}
                  onChange={(event) => setRunTopology(event.target.value as Topology | 'all')}
                >
                  <option value="single">Single</option>
                  <option value="star">Star</option>
                  <option value="pipeline">Pipeline</option>
                  <option value="mesh">Mesh</option>
                  <option value="all">Run All</option>
                </select>
              </label>

              <label className="space-y-1 text-xs">
                <span className="font-semibold uppercase tracking-[0.12em] text-muted-foreground">
                  Judge
                </span>
                <select
                  className="h-9 w-full rounded-md border border-border bg-background px-3 text-sm"
                  value={runWithJudge ? 'yes' : 'no'}
                  onChange={(event) => setRunWithJudge(event.target.value === 'yes')}
                  disabled={runTopology === 'all'}
                >
                  <option value="yes">With judge</option>
                  <option value="no">Skip judge</option>
                </select>
              </label>
            </div>

            {(runTopology === 'single' || runTopology === 'all') && (
              <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-4">
                <label className="space-y-1 text-xs">
                  <span className="font-semibold uppercase tracking-[0.12em] text-muted-foreground">
                    Single max tokens
                  </span>
                  <input
                    type="number"
                    min={64}
                    max={4096}
                    value={singleMaxTokens}
                    onChange={(event) => setSingleMaxTokens(Number(event.target.value) || 1024)}
                    className="h-9 w-full rounded-md border border-border bg-background px-3 text-sm"
                  />
                </label>
              </div>
            )}

            {(runTopology === 'star' || runTopology === 'all') && (
              <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-4">
                <label className="space-y-1 text-xs">
                  <span className="font-semibold uppercase tracking-[0.12em] text-muted-foreground">
                    Star workers
                  </span>
                  <input
                    type="number"
                    min={2}
                    max={8}
                    value={starWorkerCount}
                    onChange={(event) => setStarWorkerCount(Number(event.target.value) || 3)}
                    className="h-9 w-full rounded-md border border-border bg-background px-3 text-sm"
                  />
                </label>
                <label className="space-y-1 text-xs">
                  <span className="font-semibold uppercase tracking-[0.12em] text-muted-foreground">
                    Worker max tokens
                  </span>
                  <input
                    type="number"
                    min={64}
                    max={4096}
                    value={starWorkerMaxTokens}
                    onChange={(event) => setStarWorkerMaxTokens(Number(event.target.value) || 512)}
                    className="h-9 w-full rounded-md border border-border bg-background px-3 text-sm"
                  />
                </label>
                <label className="space-y-1 text-xs">
                  <span className="font-semibold uppercase tracking-[0.12em] text-muted-foreground">
                    Final max tokens
                  </span>
                  <input
                    type="number"
                    min={64}
                    max={4096}
                    value={starFinalMaxTokens}
                    onChange={(event) => setStarFinalMaxTokens(Number(event.target.value) || 1024)}
                    className="h-9 w-full rounded-md border border-border bg-background px-3 text-sm"
                  />
                </label>
              </div>
            )}

            {(runTopology === 'pipeline' || runTopology === 'all') && (
              <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-4">
                <label className="space-y-1 text-xs">
                  <span className="font-semibold uppercase tracking-[0.12em] text-muted-foreground">
                    Draft max tokens
                  </span>
                  <input
                    type="number"
                    min={64}
                    max={4096}
                    value={pipelineDraftMaxTokens}
                    onChange={(event) =>
                      setPipelineDraftMaxTokens(Number(event.target.value) || 1024)
                    }
                    className="h-9 w-full rounded-md border border-border bg-background px-3 text-sm"
                  />
                </label>
                <label className="space-y-1 text-xs">
                  <span className="font-semibold uppercase tracking-[0.12em] text-muted-foreground">
                    Critique max tokens
                  </span>
                  <input
                    type="number"
                    min={64}
                    max={4096}
                    value={pipelineCritiqueMaxTokens}
                    onChange={(event) =>
                      setPipelineCritiqueMaxTokens(Number(event.target.value) || 512)
                    }
                    className="h-9 w-full rounded-md border border-border bg-background px-3 text-sm"
                  />
                </label>
                <label className="space-y-1 text-xs">
                  <span className="font-semibold uppercase tracking-[0.12em] text-muted-foreground">
                    Refine max tokens
                  </span>
                  <input
                    type="number"
                    min={64}
                    max={4096}
                    value={pipelineRefineMaxTokens}
                    onChange={(event) =>
                      setPipelineRefineMaxTokens(Number(event.target.value) || 1024)
                    }
                    className="h-9 w-full rounded-md border border-border bg-background px-3 text-sm"
                  />
                </label>
              </div>
            )}

            {(runTopology === 'mesh' || runTopology === 'all') && (
              <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-5">
                <label className="space-y-1 text-xs">
                  <span className="font-semibold uppercase tracking-[0.12em] text-muted-foreground">
                    Mesh agents
                  </span>
                  <input
                    type="number"
                    min={2}
                    max={8}
                    value={meshAgentCount}
                    onChange={(event) => setMeshAgentCount(Number(event.target.value) || 3)}
                    className="h-9 w-full rounded-md border border-border bg-background px-3 text-sm"
                  />
                </label>
                <label className="space-y-1 text-xs">
                  <span className="font-semibold uppercase tracking-[0.12em] text-muted-foreground">
                    Rounds
                  </span>
                  <input
                    type="number"
                    min={1}
                    max={5}
                    value={meshRounds}
                    onChange={(event) => setMeshRounds(Number(event.target.value) || 2)}
                    className="h-9 w-full rounded-md border border-border bg-background px-3 text-sm"
                  />
                </label>
                <label className="space-y-1 text-xs">
                  <span className="font-semibold uppercase tracking-[0.12em] text-muted-foreground">
                    Agent max tokens
                  </span>
                  <input
                    type="number"
                    min={64}
                    max={4096}
                    value={meshAgentMaxTokens}
                    onChange={(event) => setMeshAgentMaxTokens(Number(event.target.value) || 512)}
                    className="h-9 w-full rounded-md border border-border bg-background px-3 text-sm"
                  />
                </label>
                <label className="space-y-1 text-xs">
                  <span className="font-semibold uppercase tracking-[0.12em] text-muted-foreground">
                    Final max tokens
                  </span>
                  <input
                    type="number"
                    min={64}
                    max={4096}
                    value={meshFinalMaxTokens}
                    onChange={(event) => setMeshFinalMaxTokens(Number(event.target.value) || 1024)}
                    className="h-9 w-full rounded-md border border-border bg-background px-3 text-sm"
                  />
                </label>
              </div>
            )}

            <div className="flex items-center gap-3">
              <Button size="sm" onClick={() => void launchRun()} disabled={runBusy}>
                {runBusy ? 'Running...' : 'Run job'}
              </Button>
              {runError ? (
                <p className="text-xs text-red-600">{runError}</p>
              ) : (
                <p className="text-xs text-muted-foreground">
                  {runTopology === 'all'
                    ? 'Run all executes all topologies concurrently with comparative judging.'
                    : 'Result is logged and appears in charts/matrix after completion.'}
                </p>
              )}
            </div>
          </CardContent>
        </Card>

        <section className="grid gap-4 md:grid-cols-3">
          {kpis.map((kpi, index) => (
            <Card key={kpi.label} aria-label={kpi.label}>
              <CardHeader className="pb-2">
                <CardDescription>{kpi.label}</CardDescription>
                <CardTitle className="text-2xl">
                  {index === 0 && <Sparkles className="mr-2 inline size-4 text-primary" />}
                  {index === 1 && <Clock3 className="mr-2 inline size-4 text-primary" />}
                  {index === 2 && <Activity className="mr-2 inline size-4 text-primary" />}
                  {kpi.value}
                </CardTitle>
              </CardHeader>
              <CardContent className="pt-0">
                <Badge variant={kpi.trend === 'up' ? 'success' : 'secondary'}>{kpi.delta}</Badge>
              </CardContent>
            </Card>
          ))}
        </section>

        <section className="grid gap-4 xl:grid-cols-[1.4fr_1fr]">
          <Card>
            <CardHeader>
              <CardTitle>Quality and Latency Trend</CardTitle>
              <CardDescription>Timeline by run completion order.</CardDescription>
            </CardHeader>
            <CardContent className="h-72">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={trendRows}>
                  <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
                  <XAxis dataKey="index" tick={{ fontSize: 11 }} />
                  <YAxis yAxisId="quality" tick={{ fontSize: 11 }} domain={[0, 10]} />
                  <YAxis yAxisId="latency" orientation="right" tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Line yAxisId="quality" dataKey="quality" stroke="hsl(var(--primary))" strokeWidth={2} dot={false} />
                  <Line yAxisId="latency" dataKey="latency" stroke="#f59e0b" strokeWidth={2} dot={false} />
                </LineChart>
              </ResponsiveContainer>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Topology Throughput</CardTitle>
              <CardDescription>Total tokens consumed by network type.</CardDescription>
            </CardHeader>
            <CardContent className="h-72">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={topologySummaries}>
                  <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
                  <XAxis dataKey="topology" tickFormatter={(v) => topologyLabels[v as Topology]} tick={{ fontSize: 11 }} />
                  <YAxis tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Bar dataKey="tokens" fill="hsl(var(--primary))" radius={[8, 8, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </CardContent>
          </Card>
        </section>

        <section className="grid gap-4 xl:grid-cols-[1.4fr_1fr]">
          <Card>
            <CardHeader>
              <CardTitle>Cost-Quality Frontier</CardTitle>
              <CardDescription>
                Pareto-optimal topologies maximize quality while minimizing token cost.
              </CardDescription>
            </CardHeader>
            <CardContent className="h-80">
              <ResponsiveContainer width="100%" height="100%">
                <ScatterChart>
                  <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
                  <XAxis
                    type="number"
                    dataKey="costPer1kTokens"
                    name="Cost / 1k tokens"
                    tick={{ fontSize: 11 }}
                  />
                  <YAxis
                    type="number"
                    dataKey="quality"
                    name="Quality"
                    domain={[0, 10]}
                    tick={{ fontSize: 11 }}
                  />
                  <Tooltip
                    cursor={{ strokeDasharray: '3 3' }}
                    formatter={(value, name) => {
                      const numericValue =
                        typeof value === 'number' ? value : Number(value ?? 0)
                      if (name === 'quality') {
                        return [numericValue.toFixed(2), 'Quality']
                      }
                      if (name === 'costPer1kTokens') {
                        return [numericValue.toFixed(2), 'Cost / 1k tokens']
                      }
                      return [String(value ?? ''), String(name)]
                    }}
                    labelFormatter={(_label, payload) =>
                      payload?.[0]?.payload?.topology
                        ? `Topology: ${topologyLabels[payload[0].payload.topology as Topology]}`
                        : ''
                    }
                  />
                  <Scatter
                    name="All topologies"
                    data={frontierRows.filter((row) => !row.isPareto)}
                    fill="hsl(var(--muted-foreground))"
                  />
                  <Scatter
                    name="Pareto frontier"
                    data={frontierRows.filter((row) => row.isPareto)}
                    fill="hsl(var(--primary))"
                  />
                </ScatterChart>
              </ResponsiveContainer>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Efficiency Metrics</CardTitle>
              <CardDescription>
                Utility metrics to compare practical cost/performance tradeoffs.
              </CardDescription>
            </CardHeader>
            <CardContent>
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Topology</TableHead>
                    <TableHead>Q / 1k Tokens</TableHead>
                    <TableHead>Q / Sec</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {efficiencyRows.map((row) => (
                    <TableRow key={row.topology}>
                      <TableCell>{topologyLabels[row.topology]}</TableCell>
                      <TableCell>{row.qualityPer1kTokens.toFixed(3)}</TableCell>
                      <TableCell>{row.qualityPerSecond.toFixed(3)}</TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </CardContent>
          </Card>
        </section>

        <Tabs defaultValue="results">
          <TabsList>
            <TabsTrigger value="results">Results Matrix</TabsTrigger>
            <TabsTrigger value="topology">Topology Explorer</TabsTrigger>
            <TabsTrigger value="execution">Execution Graph</TabsTrigger>
          </TabsList>

          <TabsContent value="results">
            <Card>
              <CardHeader>
                <CardTitle>Run Details</CardTitle>
                <CardDescription>
                  {selectedTopology === 'all'
                    ? 'Combined runs from all orchestration modes.'
                    : `Showing ${topologyLabels[selectedTopology]} runs.`}
                </CardDescription>
              </CardHeader>
              <CardContent>
                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead>Topology</TableHead>
                      <TableHead>Quality</TableHead>
                      <TableHead>Latency</TableHead>
                      <TableHead>Total Tokens</TableHead>
                      <TableHead>Completed</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {activeResults.map((run) => (
                      <TableRow key={`${run.topology}-${run.timestamp}`}>
                        <TableCell>{topologyLabels[run.topology]}</TableCell>
                        <TableCell>{run.quality_score.toFixed(1)}</TableCell>
                        <TableCell>{run.latency_seconds.toFixed(2)}s</TableCell>
                        <TableCell>{(run.input_tokens + run.output_tokens).toLocaleString()}</TableCell>
                        <TableCell>{new Date(run.timestamp).toLocaleString()}</TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              </CardContent>
            </Card>
          </TabsContent>

          <TabsContent value="topology">
            <div className="grid gap-4 lg:grid-cols-2">
              {allTopologies.map((topology) => (
                <Card key={topology}>
                  <CardHeader>
                    <CardTitle>{topologyLabels[topology]} Network</CardTitle>
                    <CardDescription>{results[topology].length} run(s) recorded</CardDescription>
                  </CardHeader>
                  <CardContent>
                    <NetworkDiagramView topology={topology} />
                  </CardContent>
                </Card>
              ))}
            </div>
            {playbackPanel}
          </TabsContent>

          <TabsContent value="execution">
            {playbackPanel}
            <Card>
              <CardHeader>
                <CardTitle>Git-Style Execution Graph</CardTitle>
                <CardDescription>
                  Topology-presets + train-line styling for cleaner branch readability.
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="grid gap-4 xl:grid-cols-[1.6fr_1fr]">
                  <TraceExecutionGraph
                    run={selectedRun}
                    activeEventIndex={boundedIndex}
                    onSelectEvent={(index) => {
                      setPlaybackIndex(index)
                      setIsPlaying(false)
                    }}
                  />

                  <div className="rounded-lg border border-border/80 bg-background p-3">
                    <h4 className="text-xs font-semibold uppercase tracking-[0.12em] text-muted-foreground">
                      Active Event Details
                    </h4>
                    {activeEvent ? (
                      <div className="mt-2 space-y-2 text-xs">
                        <p>
                          <span className="font-semibold">Agent:</span> {activeEvent.agent}
                        </p>
                        <p>
                          <span className="font-semibold">Stage:</span> {activeEvent.stage}
                        </p>
                        <p>
                          <span className="font-semibold">When:</span>{' '}
                          {new Date(activeEvent.timestamp).toLocaleString()}
                        </p>
                        <p>
                          <span className="font-semibold">Tokens:</span>{' '}
                          {activeEvent.input_tokens ?? 0} in / {activeEvent.output_tokens ?? 0} out
                        </p>
                        <pre className="max-h-72 overflow-auto whitespace-pre-wrap rounded-md border border-border/70 bg-muted/20 p-2 leading-relaxed">
                          {activeEvent.content}
                        </pre>
                      </div>
                    ) : (
                      <p className="mt-2 text-xs text-muted-foreground">
                        Select or play events to inspect details.
                      </p>
                    )}
                  </div>
                </div>
              </CardContent>
            </Card>
          </TabsContent>
        </Tabs>
      </div>
    </div>
  )
}

export default App
