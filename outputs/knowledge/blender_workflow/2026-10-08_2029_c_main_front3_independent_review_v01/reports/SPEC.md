# C independent B43 front-three review — scope

- Role/authorization: C read-only review assigned by P24 `reports/C_FRONT3_REVIEW_TASK.md`; no model, target, Blender, render or B43 frozen-file writes.
- Frozen input: B43 `data/fixed_handoff.json` SHA-256 `d2491a38d9019ecd4ea28d266700f2456d6139600d8e79991e0292179885336c`; P checked 49 local and 365 input hashes. C will independently verify the bindings it uses.
- Candidate: B38 `.blend` SHA-256 `fdd7299bd0f6db63ad80cac0d4c8c87657a7bac2b3738cc4145fdc84b9eac41a`, read only; B42 actual local-Euler sampled pose data and C1948 method/protection conclusion remain scoped to 117 poses.
- Approved basis: P24 contract SHA-256 `e5edf675ac13066cb7215392366d6ae22b0dadbdefd47942d4756f15df3178d2`; entrance erratum SHA-256 `bf8067c519e6eae9488ec9a97bd8a19852a7762bd5289613c739ee62ce694053`. The entrance size is outside this front-three review.
- Check independently: exact full highest-source/foot/base projected domains and boundaries, no physical source penetration, thickness and solid stack; 13 yaw/73 actual area comparisons with original component 1% rule; 117 actual poses x 22 owned meshes against the complete frozen 1857 external meshes/96573 triangles with conservative broad-phase and exact contact/intersection checks.
- Verdicts: separate source/seat, area-only interfaces, and sampled exterior surface checks. Record method gaps separately from demonstrated geometric conflicts.
- Unverified: continuous real-Euler motion, interior finite contact and complementary slots, solid containment, frame source extent, open hull sweep, entrance/path, visual design and user acceptance. No promotion of candidate or model budget use.
- Runtime cap for independent numerical commands: 300 seconds each, 1200 seconds aggregate, one worker and 3 GiB; propose bounded supplement before any Blender extraction.
