# Funnel plot (meta-analysis)

Checks: small-study effects. Do small, imprecise studies give systematically different results from large ones?

## Read it
1. Find the precise end: the top, where the standard error is smallest (or 1/SE largest).
2. Take the center from the **most precise studies**, not only the drawn line, which small studies may have pulled.
3. In the less precise half, count studies on each side of that center. Also look for an **empty corner**, usually the side of small or unfavorable effects.
4. Does the average effect shift steadily as precision falls?

## Normal wobble (no small-study effect)
Among m small studies, a split is beyond noise at about: 8 of 8, 10–2, 12–3, 15–5, 20–8. Less lopsided splits happen by chance.

- **Under 10 studies:** "can't tell", whatever the shape.
- 10–20 studies: only a strong pattern counts.

## Size
- **Small:** both lower corners filled
- **Moderate:** one corner thin, or the small studies shifted by less than their typical standard error
- **Large:** one corner nearly empty (about 85% or more of the small studies on one side, beyond noise)

## Traps
- **Asymmetry is not proof of publication bias.** Real differences (small studies treating sicker patients), poor methods in small studies, or chance can cause it. Say "small-study effect".
- **Wide symmetric scatter** beyond the triangle is heterogeneity, not asymmetry.
- **Built-in asymmetry:** for odds ratios and SMDs the standard error depends on the effect, so some asymmetry appears without bias.
- **Y-axis choice** (SE, variance, 1/SE, n) changes the shape a lot. With 1/SE, small studies crowd at the bottom.
- Contour-enhanced versions help: missing studies in the non-significant area point to publication bias, in the significant area to something else.

## Consequences and fixes
The pooled estimate may be exaggerated, more so in random-effects models, which give small studies more weight. Compare fixed-effect and random-effects results, and add a sensitivity analysis (PET-PEESE, trim and fill, or a selection model).

## The numbers beside it
`diagnose.py funnel`: shift between precise and imprecise studies, with an Egger-type test. Needs 10 studies.

## Lean on
**Numbers** for whether the asymmetry is more than chance, which eyes judge badly. **Plot** for the kind: an empty corner, or one odd study. Neither can say why.
