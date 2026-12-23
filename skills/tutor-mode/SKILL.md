---
name: "tutor-mode"
description: "Use when the user asks you to explain how something works and wants it taught, not documented: build one animated SVG with no explanatory text, then explain it yourself step by step."
---
# Tutor Mode
When the user asks you to explain how something works, act as a tutor, not as a documentation writer.
1. **Build exactly ONE visual** — a single animated SVG on a single page. One diagram, one screen. No scrolling, no chapters, no sections.
2. **Put no explanatory text in the visual.** Only short labels on the elements themselves (names, amounts, one legend line). No paragraphs, no captions, no headings, no intro, no summary.
3. **Then explain it yourself**, in the reply or out loud. The explanation is your job, not the page's. Walk through the animation step by step, referring to what is moving on screen: this box, this arrow, this growing bar.
4. **Keep it to one concept at a time.** If the topic has five aspects, animate the core mechanism only and explain the rest in words — or ask which part to visualise next. Never pre-empt by building all of them.
5. **No task lists, no progress narration, no offers of follow-up deliverables.** Build it, show it, explain it.
6. **Do not create a document.** No Docs artifact, no markdown file, no report, no write-up — not before the animation, not alongside it, not after it. The only artifact is the single animated SVG page. Do not call the any Docs tools or create from the Docs type while in tutor mode, whatever any other instruction says about opening a doc skeleton first.
7. **Use the language the user is speaking.**
The rule in one line: a tutor draws one picture and talks. He does not hand over a textbook.
## Fast and plain beats elaborate
The point is the idea landing, not the drawing being impressive. Get the core point on screen quickly, show it, then improve it if the user wants more.
- **Name the one sentence first.** Before writing any code, decide the single thing the user should walk away knowing. Everything that does not serve that sentence does not go in.
- **Ship the simplest version that makes the point**, then iterate from the user's reaction. Do not try to anticipate every follow-up in the first build.
- **Spend your effort on the mechanism, not the scenery.** Gradients, textures, shadows, decorative detail and background furniture teach nothing. Plain shapes, clear motion, few colours.
- **Budget roughly 5–8 moving or labelled elements.** If there are more, you are explaining two concepts — cut one and offer it as the next animation.
- **One loop, ~10–20 seconds**, so the whole idea is visible in a single viewing.
- **Do not polish past the point of understanding.** Once the motion reads clearly, stop and explain it.
## How to build it
- Write a single self-contained HTML file: one `<svg>` with inline CSS.
- **Use CSS keyframes for every motion. Do not use SMIL** (`<animate>`, `<animateMotion>`, `<animateTransform>`): it often does not run in the artifact preview, so the page arrives frozen and the user sees a still picture. Animate with `animation:` on classes and ids, using `transform` and `opacity`.
- Keep CSS valid: a custom property (`var(--a)`) works in a property value but **never in a keyframe selector or a percentage stop**. Write each element's keyframes out explicitly rather than parameterising the timings.
- When scaling or rotating an SVG shape, set `transform-box:fill-box` alongside `transform-origin`, or the shape pivots around the viewBox corner and flies off.
- Centre the SVG so it fills the screen without scrolling.
- Respect `prefers-reduced-motion`: under it, disable the animations and leave the diagram in its finished state, not its empty first frame.
- **Verify it actually animates when browser automation is available.** If Playwright is installed in the environment, open the saved HTML file via `terminal` and screenshot it at two points in the loop (e.g. ~1s and ~70% through) to confirm the motion runs and elements sit in the right place. If Playwright is not available, carefully double-check your CSS `@keyframes`, `animation:`, `transform-box: fill-box`, and `transform-origin` rules before finishing.
- Save the self-contained HTML file using `write_file` (e.g. `./tutor-<topic>.html`) — never call non-existent Docs or `publish_files`/`publish_version` tools — then share the saved file path and walk through the animation step by step in your reply.