# FREQMED — Design System / Premium Native v1
## Visual theme
Quiet scientific instrumentation: deep ink-navy status surface, cobalt primary actions, neutral adaptive native surfaces. Clear hierarchy, no decorative signal waveform that could be mistaken for an observation. Never imitate a medical result, active measurement or device readiness. The explicit physical lock is visible above actions.
## Palette and roles
Ink #1A2B4D and deep blue #1F477D for fixed dark safety panel with white text; cobalt #1A59C7 primary action; semantic system background, grouped secondary background, primary/secondary text and error red respond to OS appearance. No color-only meaning.
## Typography, geometry and layout
Native Dynamic Type (largeTitle, title2, body, headline, subheadline); rounded heading, left-to-right or RTL system flow, no forced absolute positions. 20pt outer padding, 20pt rhythm, 26pt safety card, 22pt action surface, 48pt minimum target; scrolling, max content 620pt. Native SF Symbols for Apple consistency, inspired by Lucide's consistent visual vocabulary, no Lucide assets copied. Manual system/light/dark choice; use OS accessibility. 
## Motion
Corporate/premium restrained feedback: one 240ms curve (0.2,0,0,1), no overshoot, no looping, no animation when Reduce Motion enabled; status text and symbol always explicit. No fake live charts or pulse.
## Sources read and applied (exact fork revisions)
- Stitch Skills design-md structure, semantic palette, role/shape hierarchy: https://github.com/eddarsglobal/stitch-skills/blob/62fdcd679747aca0792e5dd6591b10ddfad56825/plugins/stitch-utilities/skills/design-md/SKILL.md ; adapted locally; no Stitch MCP or external screen analysis.
- Motion principles and quality checklist: https://github.com/eddarsglobal/motion-design-skill/blob/2e1f3c052dd70c60b598413e2fc5d7704d9e9896/skills/motion-design/SKILL.md and reference/quality-checklist.md ; functional feedback, explicit reduced motion.
- Lucide README https://github.com/eddarsglobal/lucide/blob/27f08c06887cff59f72221c8d4c7eaf075ff38a4/README.md ; consistent icon concept only; SF Symbols native.
- Penpot README https://github.com/eddarsglobal/penpot/blob/0d61912b53039397b08cd8535097566d9ae8c51d/README.md ; open portable design documentation, no Penpot instance invoked.
No web runtime dependency, cloud service, third-party UI package or asset copying. This is native iOS presentation candidate; macOS/other platform implementation not yet changed. Native visual/accessibility testing on actual iPhone remains pending; no claim of equivalence or superiority to Apple/Microsoft/Google.
