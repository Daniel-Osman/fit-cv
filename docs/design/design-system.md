---
name: "fit-cv — The Editorial Compiler"
description: "Dual-surface editorial and terminal design system contrasting Swiss archival print with surgical compiler precision."
---

## Overview

`fit-cv` is a deterministic truth engine that compiles career evidence into a museum-grade Typst document. Its visual identity lives in the deliberate tension between **Swiss Archival Print** (warm rag-paper tones, authoritative editorial typography, hairline margins) and **Surgical Terminal Precision** (deep obsidian surfaces, tabular monospace alignment, cryptographic-style `fact_id` badges, and crisp diff lines).

Opening `fit-cv` feels like stepping into an architectural drafting studio where a Swiss typographer and a compiler engineer built a tool together: calm, incorruptible, tactile, and razor-sharp.

## Colors

The system operates across two primary surface modes—**Editorial Daylight (Paper)** for storytelling, manifesto, and the A4 PDF artifact, and **Obsidian Engine (Dark)** for CLI, diff review, and validation gates—paired with four strictly functional semantic status states. Every semantic color must always appear alongside an explicit icon and uppercase label (`PASS`, `PARTIAL`, `UNKNOWN`, `UNMET`).

```yaml
colors:
  light:
    primary: "#141413"
    on-primary: "#F6F4EF"
    surface: "#F6F4EF"
    on-surface: "#141413"
    surface-sheet: "#FFFFFF"
    surface-muted: "#ECE9E0"
    on-surface-secondary: "#57554E"
    hairline: "#DBD7CD"
    status-pass: "#0F764A"
    status-pass-fill: "#E7F5EE"
    status-partial: "#B45309"
    status-partial-fill: "#FEF3C7"
    status-unmet: "#B91C1C"
    status-unmet-fill: "#FEE2E2"
    status-unknown: "#52525B"
    status-unknown-fill: "#F4F4F5"
  dark:
    primary: "#F4F3EE"
    on-primary: "#0C0D0F"
    surface: "#0C0D0F"
    on-surface: "#F4F3EE"
    surface-panel: "#14161A"
    surface-raised: "#1D2026"
    on-surface-muted: "#8B909A"
    hairline: "#272B33"
    status-pass: "#34D399"
    status-pass-fill: "#0D2920"
    status-partial: "#FBBF24"
    status-partial-fill: "#2C210B"
    status-unmet: "#F87171"
    status-unmet-fill: "#2E1214"
    status-unknown: "#9CA3AF"
    status-unknown-fill: "#1F2228"
```

## Typography

A 3-voice typographic hierarchy balances engineered neutrality with editorial authority and tabular compiler precision:

1. **Primary UI & Display Sans (`Geist`)**: Clean, disciplined, engineered neutrality for UI controls, headlines, and body copy.
2. **Editorial Manifesto Accent (`Newsreader`)**: Italic and regular serif used sparingly for emphasis words inside hero statements and philosophical quotes (e.g., *"Compiled from evidence, **never invented.**"*).
3. **Evidence & Terminal Monospace (`Geist Mono`)**: Mandatory `tabular-nums` enabled for all scores, diffs, timestamps, costs, and evidence IDs (`fact_001`, `E003`, `76/100`).

```yaml
typography:
  display-hero:
    fontFamily: "Geist"
    fontSize: 64px
    fontWeight: 600
    lineHeight: 68px
    letterSpacing: -2.24px
  display-hero-mobile:
    fontFamily: "Geist"
    fontSize: 32px
    fontWeight: 600
    lineHeight: 38px
    letterSpacing: -0.96px
  display-section:
    fontFamily: "Geist"
    fontSize: 44px
    fontWeight: 500
    lineHeight: 48px
    letterSpacing: -1.32px
  display-section-mobile:
    fontFamily: "Geist"
    fontSize: 28px
    fontWeight: 500
    lineHeight: 34px
    letterSpacing: -0.56px
  editorial-accent:
    fontFamily: "Newsreader"
    fontSize: 64px
    fontWeight: 400
    lineHeight: 68px
    letterSpacing: -1.6px
  editorial-accent-mobile:
    fontFamily: "Newsreader"
    fontSize: 32px
    fontWeight: 400
    lineHeight: 38px
    letterSpacing: -0.64px
  heading-h2:
    fontFamily: "Geist"
    fontSize: 28px
    fontWeight: 500
    lineHeight: 34px
    letterSpacing: -0.56px
  heading-h3:
    fontFamily: "Geist"
    fontSize: 18px
    fontWeight: 600
    lineHeight: 24px
    letterSpacing: -0.18px
  body-large:
    fontFamily: "Geist"
    fontSize: 18px
    fontWeight: 400
    lineHeight: 28px
    letterSpacing: -0.09px
  body-base:
    fontFamily: "Geist"
    fontSize: 15px
    fontWeight: 400
    lineHeight: 24px
    letterSpacing: 0px
  mono-terminal:
    fontFamily: "Geist Mono"
    fontSize: 13px
    fontWeight: 400
    lineHeight: 22px
    letterSpacing: 0px
    fontFeature: "tnum"
  mono-micro-tag:
    fontFamily: "Geist Mono"
    fontSize: 11px
    fontWeight: 500
    lineHeight: 14px
    letterSpacing: 0.66px
    fontFeature: "tnum"
```

## Layout & Spacing

Desktop layouts anchor to a `1440px` frame with a `1248px` maximum content container, `12 columns`, `24px` column gutters, and `96px` side margins. Major narrative chapters breathe with `120px–160px` of vertical spacing so dense technical evidence never feels cramped. Sections are framed by continuous `1px` structural hairlines with `7px × 7px` drafting crosshairs (`+`) at key intersections.

```yaml
spacing:
  gutter-xs: 4px
  gutter-sm: 8px
  gutter-md: 16px
  gutter-lg: 24px
  gutter-xl: 32px
  section-sm: 64px
  section-md: 120px
  section-lg: 160px
  page-margin: 96px
  page-margin-mobile: 20px
```

## Elevation & Depth

The interface is **flat everywhere except for the rendered A4 Resume Artifact**. Hierarchy comes from dual-surface contrast (Editorial Daylight vs. Obsidian Engine), `1px` structural hairlines, and drafting crosshairs rather than drop shadows or glassmorphism.

Physical elevation (`0 30px 70px -15px rgba(20, 20, 19, 0.16), 0 0 0 1px rgba(20, 20, 19, 0.06)`) is reserved exclusively for the compiled A4 Typst PDF sheet so it reads like real archival paper resting on the drafting table.

## Shapes

Corner radii are disciplined and tight: `4px` (`sm`) for pills, evidence badges, and status tags; `8px` (`DEFAULT`) for terminal panels and interactive cards; `2px` (`xs`) for the physical A4 Typst resume sheet.

```yaml
rounded:
  xs: 2px
  sm: 4px
  DEFAULT: 8px
  full: 9999px
```

## Motion & Micro-interaction

Motion is crisp, mechanical, and immediate. State changes on buttons, segmented mode toggles, and evidence chip highlights resolve within `100ms` using `ease-out`. Nothing loops, bounces, or animates purely for decoration, and `prefers-reduced-motion` is respected across all transitions.

```yaml
motion:
  state-change:
    duration: 100ms
    delay: 0ms
    timingFunction: ease-out
  surface-enter:
    duration: 200ms
    delay: 0ms
    timingFunction: cubic-bezier(0.2, 0, 0, 1)
```

## Voice & Content Strategy

- **Tone:** Calm, authoritative, plain-spoken, and verifiable. Every claim is backed by an evidence ID (`fact_001`) or compiler rule (`E003`).
- **Capitalisation:** Sentence case for headings and descriptions; uppercase `Geist Mono` (`mono-micro-tag`) for status labels (`PASS`, `PARTIAL`, `UNKNOWN`, `UNMET`), section eyebrows, and compiler exit codes.
- **Formatting:** All scores (`76/100`), diffs (`-` / `+`), timestamps, and IDs render in `Geist Mono` with `tabular-nums`.

## Components

Component implementations live as individual HTML sticker sheet files in
`components/`. Each file contains the canonical, styled HTML components with
`<!-- COMPONENT: name -->` comment markers. Read each file before use.

- **Badge** → `@components/badge.html` — `badge-numeric`, `badge-dot`
- **Button** → `@components/button.html` — `button-primary`, `button-icon`, `button-with-icon`
- **Card** → `@components/card.html` — `card-elevated`, `card-action`, `card-interactive`, `card-interactive-2`
- **Typography** → `@components/typography.html` — `typography-display`, `typography-body`, `typography-label`

## Do's and Don'ts

- **DO** contrast warm paper light surfaces (`#F6F4EF`) with deep obsidian terminal modules (`#0C0D0F`).
- **DO** use `1px` structural hairlines and subtle `7px × 7px` corner drafting crosshairs (`+`).
- **DO** pair every semantic status color with an explicit icon and uppercase text label (`MATCHED`, `PARTIAL`, `UNKNOWN`, `UNMET`).
- **DO** reserve physical drop shadows exclusively for the A4 Typst PDF artifact.
- **DON'T** use purple, cyan, or neon "AI glow" gradients, aurora blobs, or sparkles.
- **DON'T** use heavy drop shadows, blurred glassmorphism (`backdrop-blur`), or bouncy 3D illustrations.
- **DON'T** use color-only status dots or arbitrary "AI confidence" progress bars.
- **DON'T** use cliché red/yellow/green macOS traffic lights in terminal headers; use clean monochrome technical indicators (`fit-cv apply job.txt`, mode badge, exit code `0`).
