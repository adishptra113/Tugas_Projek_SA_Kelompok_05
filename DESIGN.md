# DESIGN.md - Knapsack Planner (Kelompok 05)

## Design Read
Reading this as: Multi-screen 0/1 Knapsack Budget Planner & Algorithm Workbench for students and Algorithm Strategy reviewers (Kelompok 05), in an oceanic-blue and paper-white planner style inspired by the user reference layout, dial ENERGY 2 / RHYTHM 2 / MOTION 1.

## Dials
- ENERGY: 2 (Balanced: confident oceanic-blue summary header per primary screen, calm workspace below)
- RHYTHM: 2 (Consistent card grammar with distinct per-screen structure: hero + quick actions on Beranda, filterable list + detail modal on Daftar Item, algorithm matrix + DP table + greedy failure lab on Lab Algoritma, dual stat boxes + interactive SVG charts + benchmark PNG gallery on Rekap & Benchmark, settings + team + docs reader on Profil & Laporan)
- MOTION: 1 (Hover, focus, and modal transitions only, strictly obeying prefers-reduced-motion: reduce; zero endless loops)

## Color Palette (max 3 cores + 1 accent, WCAG AA verified)
### Light Mode (Default)
- Core 1 (Canvas & Surfaces): `#F4F7FB` canvas, `#FFFFFF` cards, `#E2E8F0` hairlines
- Core 2 (Oceanic Blue Brand): `#0369A1` primary hero & buttons (white text contrast ~5.9:1), `#0284C7` active accent border/focus ring, `#E0F2FE` soft sky surface (dark ink `#0C4A6E` contrast ~9.8:1)
- Core 3 (Ink): `#0F172A` headings & primary numerals, `#334155` body text, `#475569` secondary labels (contrast ~7.5:1 on white)
- Accent & Semantic States: `#15803D` / `#DCFCE7` (Optimal / Terpilih), `#B45309` / `#FEF3C7` (Suboptimal / Peringatan), `#B91C1C` / `#FEE2E2` (DNF / Error / Hapus)

### Dark Mode (Toggleable, Verified)
- Canvas: `#0B1220`, Card: `#111C30`, Border: `#24324A`
- Oceanic Blue Hero: `#075985` to `#0C4A6E` (white text > 7:1)
- Sky Tint Surface: `#172A45` with `#BAE6FD` ink
- Ink: `#F1F5F9` primary, `#CBD5E1` body, `#94A3B8` muted (contrast > 5.5:1 on `#111C30`)

## Typography & Radius Hierarchy
- Font stack: system-ui, -apple-system, "Segoe UI", Roboto, sans-serif (zero render-blocking third-party font fetches)
- Tabular numerals (`font-variant-numeric: tabular-nums`) on all monetary amounts, costs, values, nodes, and timings
- Fluid heading scale using `clamp()` across mobile, tablet, and desktop
- Border radius hierarchy: `20px` hero panel, `14px` cards, `10px` buttons and inputs, `8px` status chips (no uniform pill shape on all elements)

## Responsive Layout States (3 Tiers)
1. Mobile (`< 640px`): Single-column reflow, compact sticky bottom navigation bar (`64px` height with reserved body bottom padding), 44x44px minimum touch targets with >= 8px spacing, 2x2 quick action tiles
2. Tablet (`640px - 1023px`): 2-column summary & card grids, top segmented navigation bar, 4-column quick action tiles
3. Desktop (`>= 1024px`): Designed collapsible left navigation rail (`aria-expanded`, icon + label, clear active bar + weight) paired with a wide `max-width: 1120px` workspace
