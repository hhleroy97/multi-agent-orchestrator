# Dashboard

Power BI-style analytics frontend for benchmark topology runs, built with React, Tailwind, and Shadcn-style UI components.

## Features

- KPI scorecards for quality, latency, and token consumption.
- Interactive trend charts for run quality and latency.
- Topology throughput chart (tokens by network type).
- Cost-quality Pareto frontier chart (quality vs cost per 1k tokens).
- Efficiency metrics table (`quality / 1k tokens`, `quality / second`).
- Run Jobs panel to launch benchmark runs from the UI.
- Per-topology parameter knobs (workers, rounds, and max token budgets).
- Results matrix with topology filtering.
- Topology explorer cards with network diagrams.
- Topology explorer playback for run interactions and final output snapshots.
- Git-style execution graph view (agent lanes, event nodes, merge to final output).
- Auto-refresh every 5 seconds from `/api/results` (with fallback sample data when API is unavailable).
- Trace polling from `/api/traces` for realtime/playback event streams.

## Stack

- Vite + React + TypeScript
- Tailwind CSS
- Shadcn-style component primitives in `src/components/ui`
- Recharts
- Vitest + Testing Library

## Run

```bash
cd dashboard
npm install
npm run dev
```

## Test

```bash
cd dashboard
npm test
```

## Build

```bash
cd dashboard
npm run build
```
# React + TypeScript + Vite

This template provides a minimal setup to get React working in Vite with HMR and some ESLint rules.

Currently, two official plugins are available:

- [@vitejs/plugin-react](https://github.com/vitejs/vite-plugin-react/blob/main/packages/plugin-react) uses [Oxc](https://oxc.rs)
- [@vitejs/plugin-react-swc](https://github.com/vitejs/vite-plugin-react/blob/main/packages/plugin-react-swc) uses [SWC](https://swc.rs/)

## React Compiler

The React Compiler is not enabled on this template because of its impact on dev & build performances. To add it, see [this documentation](https://react.dev/learn/react-compiler/installation).

## Expanding the ESLint configuration

If you are developing a production application, we recommend updating the configuration to enable type-aware lint rules:

```js
export default defineConfig([
  globalIgnores(['dist']),
  {
    files: ['**/*.{ts,tsx}'],
    extends: [
      // Other configs...

      // Remove tseslint.configs.recommended and replace with this
      tseslint.configs.recommendedTypeChecked,
      // Alternatively, use this for stricter rules
      tseslint.configs.strictTypeChecked,
      // Optionally, add this for stylistic rules
      tseslint.configs.stylisticTypeChecked,

      // Other configs...
    ],
    languageOptions: {
      parserOptions: {
        project: ['./tsconfig.node.json', './tsconfig.app.json'],
        tsconfigRootDir: import.meta.dirname,
      },
      // other options...
    },
  },
])
```

You can also install [eslint-plugin-react-x](https://github.com/Rel1cx/eslint-react/tree/main/packages/plugins/eslint-plugin-react-x) and [eslint-plugin-react-dom](https://github.com/Rel1cx/eslint-react/tree/main/packages/plugins/eslint-plugin-react-dom) for React-specific lint rules:

```js
// eslint.config.js
import reactX from 'eslint-plugin-react-x'
import reactDom from 'eslint-plugin-react-dom'

export default defineConfig([
  globalIgnores(['dist']),
  {
    files: ['**/*.{ts,tsx}'],
    extends: [
      // Other configs...
      // Enable lint rules for React
      reactX.configs['recommended-typescript'],
      // Enable lint rules for React DOM
      reactDom.configs.recommended,
    ],
    languageOptions: {
      parserOptions: {
        project: ['./tsconfig.node.json', './tsconfig.app.json'],
        tsconfigRootDir: import.meta.dirname,
      },
      // other options...
    },
  },
])
```
