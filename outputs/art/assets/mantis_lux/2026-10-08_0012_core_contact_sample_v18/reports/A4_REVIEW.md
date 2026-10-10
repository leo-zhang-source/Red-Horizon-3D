# a4 final author visual review: not accepted

All six images in `renders/preview/a4/` were actually viewed. They were rendered from candidate SHA44cdea121e1513a8f996003796221b91357bc4a8217681fe622a25edf7307dfb using the same original lights/world, Cycles CPU24 samples, 1200x900 and a3 camera positions. The source blend remained unchanged after rendering. Details and per-view times are in data/render_metrics_a4.json.

| View | Design requirement and actual observation | Result |
|---|---|---|
| core_top | Low wide segmented circle and eight straps retained. Only +Y two-sector/one-strap sample changes. Central red dome and external bright disk remain the unmodified rejected optics. | Scope retained; no optical acceptance |
| core_low_sample_front | Broad brace visibly crosses pressure ring and red band; dark backing makes the local band support readable. Lower toe sits nearer the base. Base side still shows conspicuous narrow triangular streaks. | Partial improvement; visual failure retained |
| sample_side | Outer strap slopes down closer to the actual sloping foundation, with red band still exposed. A long free span remains explicitly declared. Foundation side shading remains uneven; adjacent legacy straps are unchanged reference-only. | Local load relation improved, not overall acceptance |
| outer_foot | Compared with a3, the high narrow pedestal has been reduced to a lower broad sloped shoe beneath the same bronze toe footprint. The black sector seam remains intentional. The neighboring base surfaces have severe thin facet streaks, so this is not an acceptable finished surface. | Foot height improved; surface quality failed |
| inner_landing | Broad strap wraps down onto the basin; pressure/inner landings remain legible with dark inset and red light visible. No added basin or central lens work. | Local connection readable; technical result separate |
| section_x6 | Near-plane at worldX6 exposes the structural profile and red aperture without saving model changes. The black unfilled clipped regions are expected diagnostic clipping; not a closed-cut mesh or material judgment. | Diagnostic evidence only |

The independent author geometry checker remains failed on two carrier meshes. Numerical passing contacts and the lowered foot do not close that failure, the base facet issue, C acceptance, full-ring emission or the original optical rejection. P/C must review the fixed package; the author stops model writes after the third correction. See METHOD_REVIEW.md for the exact failures and next-method proposal.
