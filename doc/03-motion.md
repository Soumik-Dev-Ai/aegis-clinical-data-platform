# Visual system and autonomous motion

[Documentation index](README.md) · [Page behavior](02-experience.md)

## Landing reference

![Light landing concept with a four-layer ruby glass asterisk beside the research introduction](assets/landing.png)

The hero uses the line “From clinical records to cohort counts.” Emphasize the last phrase in burgundy italic. Keep Get started and How it works fully usable while the scene loads. The four layers represent patients, conditions, medications and observations. They form one eight-arm asterisk. The illustration is decorative and never encodes a patient, a count or a scan outcome.

### Autonomous motion is the default

**On an ordinary first visit the sculpture moves by itself, even if no mouse, keyboard or touch event occurs.** It should appear gently suspended in space. Use changing directions and speeds across several axes, with restrained lateral and vertical drift. A fixed turntable rotation, repetitive bounce or cursor-only response fails this requirement.

- Choose a bounded random target orientation, drift position and angular speed at irregular intervals. Interpolate continuously from current pose and velocity. Never sample a fresh random pose on every frame. Use elapsed time and damped easing to avoid jitter, snaps and abrupt reversals.
- Proposed tuning for visual review: choose a new target every 3–7 seconds, allow tilt of approximately 15° around a readable three-quarter view, vary spin in either direction and keep the center within about 3% of the stage dimensions. Clamp the entire projected shape, including expanded layers, inside its safe area.
- Simulate a polished glass edge, refraction, directional highlights and a soft varying contact shadow. Keep the editorial text steady. Movement stays within the art region and cannot overlap the headline, CTA, controls or feature links.
- When a visitor drags or uses arrows, give them direct control in any direction. On release, ease out the gesture and blend back to independent drift from the resulting pose. Avoid snapping to a starting angle. A prior explicit pause persists.
- Choose a repeatable seed for visual tests. The production variation does not use clinical data, identity, browser fingerprinting or device sensors.

| State or action | Behavior |
|---|---|
| Initial, motion allowed | Show the reserved poster immediately, then transition to a drifting 3D object without waiting for interaction. |
| Hover | Optional slight response to position. Drift remains autonomous. |
| Drag / touch / arrow keys | Change orientation. Do not trap normal vertical page scrolling on mobile. |
| Pause | Stop continuous motion, preserve the pose and allow deliberate manual positioning. Persist the user's pause preference. |
| Play | Resume from the current pose. Do not introduce a first-frame jump. |
| Separate layers | Smoothly spread four glass plates. Repeat to reassemble. Preserve play or pause state. |
| Reset / Home key with model focused | Restore the composed frame and layer spacing. Respect explicit motion preference. |
| Tab hidden or stage off screen | Suspend rendering. On return reset the frame clock, preserve the user's prior play state. |
| Reduced motion | Default to still, no hover drift or automated transitions. Allow deliberate inspection and an explicit play choice. |
| Graphics unavailable, interrupted or too slow | Preserve the artwork as a lightweight still. Remove unusable controls. Navigation always works. |

Provide labelled Play/Pause, Separate/Reassemble and Reset controls, an accessible description of drag and key behavior, and a visible focus indicator. Do not announce frame updates. [W3C guidance on pausing automatic motion](https://www.w3.org/WAI/WCAG22/Understanding/pause-stop-hide.html).

## Feature Home reference

![Home with six navigation links and five three-dimensional feature cards](assets/home.png)

Use a two-wide plus three-across arrangement on desktop. Reflow to two or one column without changing reading order. Every card has a stable text layer and a shallow material edge. A restrained response to pointer movement or keyboard focus gives depth. Tap follows the destination directly.

| Card | Graphic | Interaction | Content |
|---|---|---|---|
| Datasets | Glass database disks | Slight separation | Import four CSVs and manage versions |
| Quality | Clear shield and ruby check | Tilt and highlight | Missing fields, duplicates, rejections |
| Research | Lens | Subtle angle change | Diagnosis, medication, threshold and timing |
| Runs | Stopwatch | Brief hand sweep | Processing progress and stage history |
| Reports | Stacked document and bars | Pages rise slightly | Results, methods and verification |

Avoid five permanent animation loops. Prefer optimized static renders with transient transforms for simple depth. If full 3D is necessary, share resources and render only visible active surfaces. Never require hovering to discover a feature.

## Themes and research references

| Token | Light | Dark |
|---|---|---|
| Canvas | Warm ivory | Cool carbon black |
| Surface | Porcelain white | Graphite |
| Text | Warm near-black | Silver-white |
| Primary action | Deep burgundy | Royal blue |
| Model | Translucent ruby | Sapphire glass |
| Supporting chart values | Stone and muted clay | Neutral steel grays |

Use editorial serif headings and readable sans-serif controls, with Instrument Serif and DM Sans as proposed local fonts. Use tabular numerals for aligned counts. Keep status text and icons meaningful without color. The dark scheme follows the revised carbon/blue reference. The pink-brown version was discarded.

![Light research mockup showing the open typeahead list](assets/research-light.png)

![Dark research mockup showing the carbon and blue palette](assets/research-dark.png)

These two older research images establish typography, palette and form behavior only. Use the six-link Home header everywhere inside the application. All pictured counts, badges and medication suggestions are illustrative. “Verified” requires a real check. No fictional data is seeded.

## Performance contract

Load navigation and real text first. Defer the 3D engine, limit device pixel ratio and material complexity, reuse geometry, avoid React state updates per frame and release GPU resources when leaving a page. Reserve media dimensions. Scale effects down before reducing input responsiveness. Assess frame pacing on physical mobile hardware, cold loading and recovery from context loss. See [performance criteria](14-verification.md).
