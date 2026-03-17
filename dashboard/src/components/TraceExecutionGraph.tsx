import type { RunTrace } from '@/models'

type Props = {
  run: RunTrace | null
  activeEventIndex: number
  onSelectEvent?: (index: number) => void
}

const laneWidth = 132
const leftPad = 96
const topPad = 42
const rowHeight = 48
const showDependencyConnectors = false
const agentPalette = [
  '#2563eb',
  '#16a34a',
  '#dc2626',
  '#ca8a04',
  '#7c3aed',
  '#0891b2',
  '#db2777',
]

type PositionedEvent = {
  id: string
  index: number
  seq: number
  agent: string
  stage: string
  x: number
  y: number
  isActive: boolean
  dependencies: number[]
  coagulationNote: string | null
}

export function TraceExecutionGraph({
  run,
  activeEventIndex,
  onSelectEvent,
}: Props) {
  if (!run || run.events.length === 0) {
    return (
      <div className="rounded-lg border border-border/80 bg-muted/30 p-4 text-xs text-muted-foreground">
        No trace events yet. Run a topology to populate the execution graph.
      </div>
    )
  }

  const presentAgents = Array.from(new Set(run.events.map((event) => event.agent)))
  const agents = getAgentOrder(run.topology, presentAgents)
  const laneIndex = new Map(agents.map((agent, index) => [agent, index]))
  const laneColor = new Map(
    agents.map((agent, index) => [agent, agentPalette[index % agentPalette.length]]),
  )

  const events: PositionedEvent[] = run.events.map((event, index) => ({
    id: `${event.seq}-${event.timestamp}`,
    index,
    seq: event.seq,
    agent: event.agent,
    stage: event.stage,
    x: leftPad + (laneIndex.get(event.agent) ?? 0) * laneWidth,
    y: topPad + index * rowHeight,
    isActive: index === activeEventIndex,
    dependencies: [],
    coagulationNote: null,
  }))

  events.forEach((event) => {
    const deps = resolveDependencies(events, run, event.index)
    event.dependencies = deps
    event.coagulationNote = buildCoagulationNote(events, event.index, deps)
  })

  const finalNode = {
    x: leftPad + ((agents.length - 1) * laneWidth) / 2,
    y: topPad + events.length * rowHeight + 36,
  }

  const width = leftPad + Math.max(agents.length - 1, 0) * laneWidth + 220
  const height = finalNode.y + 80

  return (
    <div className="overflow-auto rounded-lg border border-border/80 bg-background p-3">
      <div className="mb-3 flex flex-wrap items-center gap-2 text-[11px]">
        {agents.map((agent) => (
          <div
            key={agent}
            className="inline-flex items-center gap-2 rounded-full border border-border bg-muted/30 px-2 py-1"
          >
            <span
              className="inline-block h-2.5 w-2.5 rounded-full"
              style={{ backgroundColor: laneColor.get(agent) }}
            />
            <span className="uppercase tracking-[0.08em] text-muted-foreground">{agent}</span>
          </div>
        ))}
        <div className="inline-flex items-center gap-2 rounded-full border border-border bg-muted/30 px-2 py-1">
          <span className="inline-block h-[2px] w-4 bg-violet-600" />
          <span className="uppercase tracking-[0.08em] text-muted-foreground">coagulation edge</span>
        </div>
      </div>
      <svg width={width} height={height} className="min-w-full">
        <rect
          x={12}
          y={6}
          width={width - 24}
          height={height - 12}
          rx={16}
          fill="hsl(var(--muted) / 0.18)"
        />
        {agents.map((agent, index) => {
          const x = leftPad + index * laneWidth
          const color = laneColor.get(agent) ?? '#2563eb'
          return (
            <g key={agent}>
              <text
                x={x}
                y={18}
                textAnchor="middle"
                className="fill-muted-foreground text-[11px] uppercase tracking-[0.12em]"
              >
                {agent}
              </text>
              <line
                x1={x}
                y1={topPad - 12}
                x2={x}
                y2={finalNode.y - 14}
                stroke={color}
                strokeOpacity={0.35}
                strokeWidth={3}
                strokeLinecap="round"
              />
            </g>
          )
        })}

        {events.slice(0, -1).map((event, index) => {
          const next = events[index + 1]
          const stroke = laneColor.get(event.agent) ?? '#2563eb'
          return (
            <path
              key={`${event.id}-edge`}
              d={`M ${event.x} ${event.y} C ${event.x} ${(event.y + next.y) / 2}, ${next.x} ${(event.y + next.y) / 2}, ${next.x} ${next.y}`}
              fill="none"
              stroke={stroke}
              strokeWidth={event.isActive || next.isActive ? 3.2 : 2.3}
              strokeLinecap="round"
              opacity={event.agent === next.agent ? 0.8 : 0.95}
            />
          )
        })}

        {showDependencyConnectors
          ? events.flatMap((event) =>
              event.dependencies.map((depIndex) => {
                const source = events[depIndex]
                if (!source) {
                  return null
                }
                return (
                  <path
                    key={`${source.id}-${event.id}-dependency`}
                    d={`M ${source.x} ${source.y} C ${source.x + 30} ${source.y + 18}, ${event.x - 30} ${event.y - 18}, ${event.x} ${event.y}`}
                    fill="none"
                    stroke="#7c3aed"
                    strokeWidth={1.6}
                    strokeDasharray="2 5"
                    opacity={0.95}
                  />
                )
              }),
            )
          : null}

        {events.map((event) => (
          <g
            key={event.id}
            className="cursor-pointer"
            onClick={() => {
              if (onSelectEvent) {
                onSelectEvent(event.index)
              }
            }}
          >
            {event.isActive ? (
              <circle
                cx={event.x}
                cy={event.y}
                r={13}
                fill={laneColor.get(event.agent)}
                opacity={0.18}
              />
            ) : null}
            <circle
              cx={event.x}
              cy={event.y}
              r={event.isActive ? 8.5 : 7}
              fill={event.isActive ? laneColor.get(event.agent) : 'hsl(var(--card))'}
              stroke={laneColor.get(event.agent)}
              strokeWidth={event.isActive ? 2.8 : 2}
            />
            <text
              x={event.x + 12}
              y={event.y + 3}
              className={`text-[10px] ${event.isActive ? 'fill-foreground font-medium' : 'fill-muted-foreground'}`}
            >
              {event.seq}. {event.stage}
            </text>
            {event.coagulationNote ? (
              <text
                x={event.x + 12}
                y={event.y + 14}
                className="fill-accent-foreground text-[9px]"
              >
                {event.coagulationNote}
              </text>
            ) : null}
          </g>
        ))}

        {events.map((event) => (
          <line
            key={`${event.id}-merge`}
            x1={event.x}
            y1={event.y}
            x2={finalNode.x}
            y2={finalNode.y}
            stroke={laneColor.get(event.agent)}
            strokeWidth={1}
            opacity={0.28}
          />
        ))}

        <circle
          cx={finalNode.x}
          cy={finalNode.y}
          r={15}
          fill="#0f172a"
          stroke="#f59e0b"
          strokeWidth={2.8}
        />
        <text
          x={finalNode.x}
          y={finalNode.y + 3}
          textAnchor="middle"
          className="fill-white text-[9px] font-semibold"
        >
          OUT
        </text>
        <text
          x={finalNode.x}
          y={finalNode.y + 24}
          textAnchor="middle"
          className="fill-amber-700 text-[10px]"
        >
          Final output merge
        </text>
      </svg>
    </div>
  )
}

function getAgentOrder(topology: RunTrace['topology'], presentAgents: string[]) {
  const preset: Record<RunTrace['topology'], string[]> = {
    single: ['single_agent', 'judge'],
    star: ['orchestrator', 'worker_1', 'worker_2', 'worker_3', 'judge'],
    pipeline: ['drafter', 'critic', 'refiner', 'judge'],
    mesh: ['agent_1', 'agent_2', 'agent_3', 'aggregator', 'judge'],
  }
  const ordered = preset[topology].filter((agent) => presentAgents.includes(agent))
  const remaining = presentAgents.filter((agent) => !ordered.includes(agent))
  return [...ordered, ...remaining]
}

function resolveDependencies(
  events: PositionedEvent[],
  run: RunTrace,
  targetIndex: number,
): number[] {
  const target = events[targetIndex]
  if (!target) {
    return []
  }
  const byStage = (stage: string, agentPrefix?: string) =>
    events.filter(
      (event) =>
        event.stage === stage &&
        (agentPrefix ? event.agent.startsWith(agentPrefix) : true) &&
        event.index < targetIndex,
    )

  if (run.topology === 'star') {
    if (target.stage === 'worker_task' && target.agent.startsWith('worker_')) {
      const plan = events.find(
        (event) =>
          event.stage === 'plan' &&
          event.agent === 'orchestrator' &&
          event.index < targetIndex,
      )
      return plan ? [plan.index] : []
    }
    if (target.stage === 'final_synthesis' && target.agent === 'orchestrator') {
      return byStage('worker_task', 'worker_').map((event) => event.index)
    }
  }

  if (run.topology === 'pipeline') {
    if (target.agent === 'critic' && target.stage === 'critique') {
      const draft = events.find(
        (event) => event.agent === 'drafter' && event.stage === 'draft' && event.index < targetIndex,
      )
      return draft ? [draft.index] : []
    }
    if (target.agent === 'refiner' && target.stage === 'final_synthesis') {
      const draft = events.find(
        (event) => event.agent === 'drafter' && event.stage === 'draft' && event.index < targetIndex,
      )
      const critique = events.find(
        (event) => event.agent === 'critic' && event.stage === 'critique' && event.index < targetIndex,
      )
      return [draft?.index, critique?.index].filter((value): value is number => value !== undefined)
    }
  }

  if (run.topology === 'mesh') {
    if (target.stage === 'round_2' && target.agent.startsWith('agent_')) {
      return byStage('round_1', 'agent_').map((event) => event.index)
    }
    if (target.stage === 'final_synthesis' && target.agent === 'aggregator') {
      return byStage('round_2', 'agent_').map((event) => event.index)
    }
  }

  if (target.agent === 'judge' && target.stage === 'final_score') {
    const finalSynth = [...events]
      .reverse()
      .find(
        (event) =>
          event.stage === 'final_synthesis' &&
          event.index < targetIndex,
      )
    return finalSynth ? [finalSynth.index] : []
  }

  return []
}

function buildCoagulationNote(
  events: PositionedEvent[],
  targetIndex: number,
  dependencyIndexes: number[],
): string | null {
  if (dependencyIndexes.length === 0) {
    return null
  }
  const names = dependencyIndexes
    .map((index) => events[index]?.agent)
    .filter((agent): agent is string => Boolean(agent))
  const uniqueNames = Array.from(new Set(names))
  const includesPriorState = uniqueNames.includes(events[targetIndex].agent)

  if (uniqueNames.length > 1 && includesPriorState) {
    return `coagulated: peers + prior state`
  }
  if (uniqueNames.length > 1) {
    return `coagulated: ${uniqueNames.length} agents`
  }
  if (includesPriorState) {
    return 'coagulated: prior state'
  }
  return 'coagulated input'
}
