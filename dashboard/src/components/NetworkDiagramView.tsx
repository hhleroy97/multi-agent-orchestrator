import type { Topology } from '@/models'

const descriptions: Record<Topology, string> = {
  single: 'One agent handles all source docs and produces the final synthesis.',
  star: 'Orchestrator coordinates parallel workers then merges responses.',
  pipeline: 'Drafter, critic, and refiner pass output in sequence.',
  mesh: 'Peer agents iterate across rounds before final aggregation.',
}

type Props = {
  topology: Topology
}

export function NetworkDiagramView({ topology }: Props) {
  return (
    <div className="rounded-lg border border-border/80 bg-muted/20 p-4">
      <h4 className="text-xs font-semibold uppercase tracking-[0.12em] text-muted-foreground">
        Topology Map
      </h4>
      <svg viewBox="0 0 360 160" className="mt-3 w-full text-primary">
        {topology === 'single' && (
          <>
            <circle cx="180" cy="80" r="34" fill="currentColor" fillOpacity="0.15" />
            <text x="180" y="85" textAnchor="middle" className="fill-foreground text-[12px] font-medium">
              Single
            </text>
          </>
        )}

        {topology === 'star' && (
          <>
            <circle cx="180" cy="80" r="22" fill="currentColor" fillOpacity="0.2" />
            <circle cx="80" cy="80" r="16" fill="currentColor" fillOpacity="0.12" />
            <circle cx="280" cy="80" r="16" fill="currentColor" fillOpacity="0.12" />
            <circle cx="180" cy="32" r="16" fill="currentColor" fillOpacity="0.12" />
            <line x1="102" y1="80" x2="158" y2="80" stroke="currentColor" strokeOpacity="0.5" />
            <line x1="202" y1="80" x2="258" y2="80" stroke="currentColor" strokeOpacity="0.5" />
            <line x1="180" y1="54" x2="180" y2="64" stroke="currentColor" strokeOpacity="0.5" />
          </>
        )}

        {topology === 'pipeline' && (
          <>
            <rect x="45" y="62" width="72" height="36" rx="8" fill="currentColor" fillOpacity="0.12" />
            <rect x="145" y="62" width="72" height="36" rx="8" fill="currentColor" fillOpacity="0.2" />
            <rect x="245" y="62" width="72" height="36" rx="8" fill="currentColor" fillOpacity="0.12" />
            <line x1="117" y1="80" x2="145" y2="80" stroke="currentColor" strokeOpacity="0.6" />
            <line x1="217" y1="80" x2="245" y2="80" stroke="currentColor" strokeOpacity="0.6" />
            <text x="81" y="84" textAnchor="middle" className="fill-foreground text-[10px]">
              Draft
            </text>
            <text x="181" y="84" textAnchor="middle" className="fill-foreground text-[10px]">
              Critic
            </text>
            <text x="281" y="84" textAnchor="middle" className="fill-foreground text-[10px]">
              Refine
            </text>
          </>
        )}

        {topology === 'mesh' && (
          <>
            <circle cx="120" cy="50" r="18" fill="currentColor" fillOpacity="0.16" />
            <circle cx="240" cy="50" r="18" fill="currentColor" fillOpacity="0.16" />
            <circle cx="180" cy="102" r="18" fill="currentColor" fillOpacity="0.16" />
            <line x1="138" y1="50" x2="222" y2="50" stroke="currentColor" strokeOpacity="0.5" />
            <line x1="128" y1="64" x2="172" y2="92" stroke="currentColor" strokeOpacity="0.5" />
            <line x1="232" y1="64" x2="188" y2="92" stroke="currentColor" strokeOpacity="0.5" />
            <rect x="140" y="126" width="80" height="24" rx="8" fill="currentColor" fillOpacity="0.1" />
            <line x1="180" y1="118" x2="180" y2="126" stroke="currentColor" strokeOpacity="0.4" />
            <text x="180" y="142" textAnchor="middle" className="fill-foreground text-[10px]">
              Aggregate
            </text>
          </>
        )}
      </svg>
      <p className="mt-3 text-xs text-muted-foreground">{descriptions[topology]}</p>
    </div>
  )
}
