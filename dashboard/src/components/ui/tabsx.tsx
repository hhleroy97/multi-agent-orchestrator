import {
  createContext,
  useContext,
  useMemo,
  useState,
  type HTMLAttributes,
  type ReactNode,
} from 'react'

import { cn } from '@/lib/utils'

type TabsContextValue = {
  value: string
  setValue: (value: string) => void
}

const TabsContext = createContext<TabsContextValue | null>(null)

type TabsProps = {
  defaultValue: string
  children: ReactNode
  className?: string
}

function Tabs({ defaultValue, children, className }: TabsProps) {
  const [value, setValue] = useState(defaultValue)
  const contextValue = useMemo(() => ({ value, setValue }), [value])

  return (
    <TabsContext.Provider value={contextValue}>
      <div className={cn('w-full', className)}>{children}</div>
    </TabsContext.Provider>
  )
}

function useTabs() {
  const context = useContext(TabsContext)
  if (!context) {
    throw new Error('Tabs components must be used within <Tabs>.')
  }
  return context
}

function TabsList({ className, ...props }: HTMLAttributes<HTMLDivElement>) {
  return (
    <div
      className={cn(
        'inline-flex h-10 items-center gap-1 rounded-lg border border-border bg-muted/50 p-1',
        className,
      )}
      {...props}
    />
  )
}

type TabsTriggerProps = HTMLAttributes<HTMLButtonElement> & {
  value: string
}

function TabsTrigger({ className, value, children, ...props }: TabsTriggerProps) {
  const { value: activeValue, setValue } = useTabs()
  return (
    <button
      type="button"
      role="tab"
      aria-selected={activeValue === value}
      className={cn(
        'rounded-md px-3 py-1.5 text-xs font-semibold uppercase tracking-[0.08em] transition-colors',
        activeValue === value
          ? 'bg-background text-foreground shadow-sm'
          : 'text-muted-foreground hover:text-foreground',
        className,
      )}
      onClick={() => setValue(value)}
      {...props}
    >
      {children}
    </button>
  )
}

type TabsContentProps = HTMLAttributes<HTMLDivElement> & {
  value: string
}

function TabsContent({ className, value, ...props }: TabsContentProps) {
  const { value: activeValue } = useTabs()
  if (activeValue !== value) {
    return null
  }
  return <div className={cn('mt-4', className)} {...props} />
}

export { Tabs, TabsContent, TabsList, TabsTrigger }
