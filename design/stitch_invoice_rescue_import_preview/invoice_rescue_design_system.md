---
name: "Invoice Rescue"
description: "Clean, calm, and professional accounting design system for safely importing and reviewing messy invoice CSV files."
---

## Overview

Invoice Rescue is a calm, trustworthy desktop accounting utility built for small business administrators in Pakistan who need to inspect, clean, and import messy invoice CSV files without risking bad ledger data. The visual language is restrained and high-clarity: crisp white surfaces, light grey structural borders, dark navy typography, and a single deep green primary action color.

**Mandatory Constraints (Do's and Don'ts):**
- **No gradients:** Use flat, solid surface colors only.
- **No stock photos or decorative charts:** Keep the interface strictly focused on tabular data, status summaries, and clear actions.
- **Always pair status color with a text label:** Never rely on color alone to communicate row status (`Valid`, `Duplicate`, `Warning`, `Conflict`, `Rejected`).
- **Right-align all currency amounts** with `tabular-nums` so Pakistani Rupee (`Rs`) figures scan cleanly down columns.

## Colors

The palette pairs a pure white working canvas with dark navy ink (`#0F172A`) for maximum legibility and a single deep accounting green (`#166534`) reserved for primary confirmation actions. Five distinct semantic status pairs communicate row validation states, each paired with a high-contrast text label.

- **Primary (`#166534`):** Deep forest green used exclusively for primary action buttons (such as importing valid rows) and active navigation indicators.
- **Surfaces & Borders:** Pure white (`#FFFFFF`) main canvas and cards, subtle cool-grey (`#F8FAFC`) sidebar and table headers, and crisp light grey (`#E2E8F0`) 1px borders.
- **Status Colors:** Green (`valid`), neutral grey (`duplicate`), amber (`warning`), orange (`conflict`), and red (`rejected`), each with a soft tinted container and high-contrast foreground text.

```yaml
colors:
  primary: "#166534"
  on-primary: "#FFFFFF"
  primary-container: "#DCFCE7"
  on-primary-container: "#14532D"
  secondary: "#475569"
  on-secondary: "#FFFFFF"
  secondary-container: "#F1F5F9"
  on-secondary-container: "#1E293B"
  background: "#FFFFFF"
  on-background: "#0F172A"
  surface: "#FFFFFF"
  on-surface: "#0F172A"
  surface-container-low: "#F8FAFC"
  surface-container: "#F1F5F9"
  surface-container-high: "#E2E8F0"
  on-surface-variant: "#475569"
  outline: "#CBD5E1"
  outline-variant: "#E2E8F0"
  valid: "#15803D"
  on-valid: "#FFFFFF"
  valid-container: "#DCFCE7"
  on-valid-container: "#14532D"
  duplicate: "#475569"
  on-duplicate: "#FFFFFF"
  duplicate-container: "#F1F5F9"
  on-duplicate-container: "#334155"
  warning: "#B45309"
  on-warning: "#FFFFFF"
  warning-container: "#FEF3C7"
  on-warning-container: "#78350F"
  conflict: "#C2410C"
  on-conflict: "#FFFFFF"
  conflict-container: "#FFEDD5"
  on-conflict-container: "#7C2D12"
  rejected: "#B91C1C"
  on-rejected: "#FFFFFF"
  rejected-container: "#FEE2E2"
  on-rejected-container: "#7F1D1D"
```

## Typography

All interface copy, headings, and table cells use **IBM Plex Sans** for its crisp, legible numerals and calm technical character. **IBM Plex Mono** is reserved for raw filenames, CSV row identifiers, and invoice numbers when monospace alignment aids scanning.

```yaml
typography:
  headline-lg:
    fontFamily: "IBM Plex Sans"
    fontSize: 24px
    fontWeight: 600
    lineHeight: 32px
    letterSpacing: -0.25px
  headline-md:
    fontFamily: "IBM Plex Sans"
    fontSize: 18px
    fontWeight: 600
    lineHeight: 26px
    letterSpacing: -0.15px
  title-md:
    fontFamily: "IBM Plex Sans"
    fontSize: 15px
    fontWeight: 600
    lineHeight: 22px
    letterSpacing: 0px
  body-md:
    fontFamily: "IBM Plex Sans"
    fontSize: 14px
    fontWeight: 400
    lineHeight: 20px
    letterSpacing: 0px
  body-sm:
    fontFamily: "IBM Plex Sans"
    fontSize: 13px
    fontWeight: 400
    lineHeight: 18px
    letterSpacing: 0px
  label-lg:
    fontFamily: "IBM Plex Sans"
    fontSize: 14px
    fontWeight: 500
    lineHeight: 20px
    letterSpacing: 0px
  label-md:
    fontFamily: "IBM Plex Sans"
    fontSize: 12px
    fontWeight: 600
    lineHeight: 16px
    letterSpacing: 0.2px
  label-sm:
    fontFamily: "IBM Plex Sans"
    fontSize: 12px
    fontWeight: 500
    lineHeight: 16px
    letterSpacing: 0.25px
  mono-sm:
    fontFamily: "IBM Plex Mono"
    fontSize: 12px
    fontWeight: 500
    lineHeight: 18px
    letterSpacing: 0px
```

## Layout & Spacing

Desktop-first application shell with a persistent 240px left navigation sidebar (`Dashboard`, `Import`, `Conflicts`, `Needs Review`, `Invoices`, `History`, and `Log out` anchored at the bottom) and a fluid white main workspace constrained to a comfortable reading width (`max-w-5xl`). Tables use compact vertical density (`8px`–`10px` cell padding) to fit audit lists cleanly without excessive scrolling.

```yaml
spacing:
  xs: 4px
  sm: 8px
  md: 12px
  lg: 16px
  xl: 24px
  2xl: 32px
  sidebar-width: 240px
```

## Elevation & Depth

Flat, border-driven hierarchy with **no drop shadows**, **no gradients**, and **no backdrop blurs**. Structural separation relies on 1px solid `outline-variant` (`#E2E8F0`) borders and subtle tonal contrast between `#FFFFFF` cards and `#F8FAFC` secondary surfaces.

## Shapes

Restrained, utilitarian corner radii that feel crisp and dependable.

```yaml
rounded:
  sm: 4px
  DEFAULT: 6px
  md: 8px
  lg: 12px
  full: 9999px
```

## Motion & Micro-interaction

Fast, understated transitions (`100ms`–`150ms`) on hover, focus, and collapsible table toggles. Nothing loops or animates purely for decoration.

```yaml
motion:
  state-change:
    duration: 100ms
    delay: 0ms
    timingFunction: ease-out
  collapse-toggle:
    duration: 150ms
    delay: 0ms
    timingFunction: cubic-bezier(0.2, 0, 0, 1)
```

## Voice & Content Strategy

- **Tone:** Calm, direct, and reassuring. Tell the admin exactly what is wrong with a row and what will happen before any data is saved.
- **Capitalisation:** Sentence case for headings, notices, reasons, and button labels (`Check before importing`, `Import 13 valid rows`).
- **Numbers & Currency:** Format Pakistani Rupees as `Rs 2,000` (right-aligned in tables with `tabular-nums`). Dates follow `DD/MM/YYYY` as commonly used in Pakistan.
- **Status Labels:** Always pair status color with an explicit text label (`Valid`, `Duplicate`, `Warning`, `Conflict`, `Rejected`).

## Components

Component implementations live as individual HTML sticker sheet files in
`components/`. Each file contains the canonical, styled HTML components with
`<!-- COMPONENT: name -->` comment markers. Read each file before use.

- **Alert** → `@components/alert.html` — `alert-info`
- **Badge** → `@components/badge.html` — `badge-numeric`, `badge-dot`
- **Button** → `@components/button.html` — `button-primary`, `button-icon`, `button-with-icon`
- **Card** → `@components/card.html` — `card-elevated`, `card-action`, `card-interactive`, `card-interactive-2`
- **Table** → `@components/table.html` — `table-standard`, `table-interactive`, `table-selectable`
