# OrderPilot AI — Design System

## 1. Brand & Aesthetic Principles
- **Linear** for keyboard-first speed (`Ctrl+K`, `Alt+↑/↓`, issue jumping) and crisp 1px borders.
- **Stripe** for clear `₹` (`en-IN`) monetary presentation and explicit partial/incomplete total indicators.
- **Shopify** for operational order triage, statuses, and fulfilment readiness.
- **Notion** for clean workspace organization and collapsible sidebar hierarchy.
- **WhatsApp Web** for natural message & screenshot paste workflows.

## 2. Color Tokens (Light & Dark Themes)

| Token | Light Mode | Dark Mode | Usage |
| --- | --- | --- | --- |
| `--bg-app` | `#F8FAFC` | `#0B1120` | Page canvas |
| `--bg-surface` | `#FFFFFF` | `#111827` | Cards, panels, tables |
| `--bg-sidebar` | `#0F172A` | `#070B14` | Primary navigation rail |
| `--text-primary` | `#111827` | `#F8FAFC` | Headings, primary data |
| `--text-secondary` | `#64748B` | `#94A3B8` | Labels, metadata |
| `--border` | `#E2E8F0` | `#1E293B` | Hairline borders |
| `--primary` | `#2563EB` | `#3B82F6` | Primary actions, active nav |
| `--success` | `#16A34A` | `#22C55E` | Matched, Approved |
| `--warning` | `#D97706` | `#F59E0B` | Needs Review, Missing Qty/Unit |
| `--error` | `#DC2626` | `#EF4444` | Conflicts, Rejected, Failed |

## 3. Typography, Spacing & Motion
- **Font:** `Inter` (`font-variant-numeric: tabular-nums` on all prices, quantities, and order IDs).
- **Radii:** `10px`–`12px` (`rounded-xl`) on cards and inputs; `8px` (`rounded-lg`) on buttons and badges.
- **Motion:** Subtle 150ms transitions; `@media (prefers-reduced-motion: reduce)` disables all transitions and animations.
