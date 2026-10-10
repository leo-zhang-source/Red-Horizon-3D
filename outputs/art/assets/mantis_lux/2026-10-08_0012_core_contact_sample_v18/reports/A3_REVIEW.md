# a3 fixed failure review

B_CORE, P01_CORE_CONTACT_SAMPLE; local method correction 2 of 3. No accepted checkpoint and no whole-ring propagation.

Actual reopened candidate SHA: b4b473cdc57e095215036993e393cd2d931fd327f5364a2f587c30ccee2115b0. Build/check/render are logs14/15/16. All six a3 images were actually viewed.

## Actual geometry

Base sectors, brace/inset, outer shoes and backing now have zero nonmanifold edges and zero degenerate triangles. The two carrier supports still fail with 16 and 6 nonmanifold edges. Several failing coordinates differ by about 2mm at the coincident sector boundary: (38.645,80.594,238.625)/(38.645,80.596,238.625), (26.609,82.134,238.823)/(26.611,82.134,238.823).

The downward-face test has 7602 samples, 44 missed source rays and a maximum 1.13385m gap. This is a true failed result, not merely ray precision. Carrier topology leaves incorrectly oriented top fragments classified as bottom faces; the top at z239 lies up to 1.13m above its source base. The other missed rays lie near coincident carrier/base sector edges and outer-shoe/base radial edges. This diagnosis must be retested after geometry correction; no test threshold is changed.

Non-target preservation, original materials/worlds, root, radius, footprint, emitter geometry, no brace crossings, three brace bearing patches (120 points) and backing interfaces (120 points) pass. Local emission remains unresolved: 36 of 150 diagnostic rays obstructed. It is not a functional acceptance.

## Actual six-image review

- core_top: only the authorized +Y sample changes; neighboring sectors, seven braces and optical center remain reference-only.
- core_low_sample_front: the dark backing supports the visible red band; the sample preserves the low wide global outline.
- sample_side: clear shoulder and inner landing, but thin facet/shading streaks remain on the base side.
- outer_foot: the purple shoe spreads into the base, yet the bronze outer toe still reads too high above it. C's narrow elevated pedestal concern is not fully resolved.
- inner_landing: the load path into pressure ring and basin is more readable; no full optical approval implied.
- section_x6: camera clipping is diagnostic only; black unfilled cuts are not surface/material evidence.

## Last proposed local correction

Keep the proven base and original acceptance thresholds. Inset each carrier by 0.01 radians from coincident base sector boundaries. Trim shoes within r192.8 to avoid their exact coincidence with the polygonized r193 source boundary. Lower the same-footprint outer brace seat progressively from z232.005 at localY185 to z224.305 at192, and match the broad shoe upper surface. This retains top height, original footprint, red band and protected objects. Submit immutable script for P registration before execution. This is the last correction in this method; if it fails, preserve the candidate and stop for P's method review.
