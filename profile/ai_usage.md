# How Abrar uses AI in design work

Facts Abrar provided on 2026-12-09. Use them for any form or interview question about AI tools,
together with `profile/resume.yaml`. Pick the 1–2 examples that fit the role best. Don't add numbers
or claims that aren't written here. Tools: **Claude (including Claude Code with MCP connections), ChatGPT, Figma AI**.

Core stance: *AI helps me explore possibilities and work faster, but I keep control of the decisions and the final output.*

How he works with AI (Abrar, 2026-12-31): he designs in Figma, then uses Claude Code to turn the designs into working code. His MCP
skill is knowing which tool a job needs, connecting it to Claude Code through MCP and making it part of his process, which lifts the quality of
the output (confirmed examples: Figma, and an Ultramock server for product videos). He also builds quick automations and small tools that
speed up his own work (confirmed example: Adopt, his Figma plugin; ask him for others before naming any). He decides what
stays, what goes and what ships. Proof: BookMyCA (live), Baseline, Barkath (his own budget app), and his own portfolio, https://syed-abrar.vercel.app.

## Claude

### Baseline: an agentic design system
- A design system he built with Claude that goes past tokens and a Figma library: it builds working
  front ends end to end from its own tokens, components and patterns.
- He sets the rules (tokens, components, patterns); Claude assembles real, working screens from them.
- Tested before a mid-November demo by running a complete dashboard project through it.
- Grew out of **Adopt**, his earlier Figma plugin. Adopt showed that teams want components that
  follow their own tokens automatically; Baseline builds the whole front end from the system.
- Line: "I built Baseline so the design system doesn't just document decisions, it does the
  building. Claude produces working UI from our tokens and components, so what gets built always
  matches the system."

### Encore Travel: design, documentation, debugging, delivery
- **Design documentation from Figma:** gave Claude four Figma screens (Traveller dashboard, Trip
  detail, Payment methods, and one more). Claude pulled the design context through the Figma
  connection and wrote one `design.md` (typography, icons, spacing, grid, accessibility notes) that
  developers could build from. More Figma sessions were merged into it later.
- **Traveler Risk Dashboard:** dark and light themes, three-level collapsible hierarchy.
- **Invoice redesigns:** three directions. V1 in forest green; V2/V3 in black and gold, editorial style.
- **Events page** built in HTML.
- **Lottie animation bug (best problem-solving story):** in `Chat_Animation.json` the user's chat
  bubble appeared empty on mobile. Working from the client's video, Claude found that the bubble
  and its text both started on frame 192, so mobile renderers skipped the text. He moved the text
  fade-in 8 frames later (192 → 200), kept its duration, and made a before/after comparison page
  for the client.
- Line: "On Encore, I turned Figma files into a design.md developers could build from directly.
  When a Lottie animation broke on mobile, I used Claude to trace it to the exact frame and fixed
  it without redoing the animation."

### Barkath: his own budget app, built with Claude Code (personal project, not Enspirit)
- He set the direction and designed the Home cards in Figma; Claude Code wrote the code (web app and Android app).
- Best story for "how do you work with AI?": the first version came out fast and did too much, so he scrapped it 37 minutes after the
  first commit and had it rebuilt around one number. AI made building quick; deciding what to remove was his job.
- AI inside the product: the coach only suggests, and nothing changes until he taps Apply. The app does the calculations and gives the AI
  finished numbers, because AI can get maths wrong.
- Line: "I built my own budget app with Claude Code. The first version did too much, so I threw it away after 37 minutes and started
  again with one question: how much can I spend this week?"
- Limits and what never to share: see Barkath in `projects.md`.

### Tenet: design-governance web app (UX and information architecture)
- Product line: "Generative tools create. Tenet governs." His role in the app is Approver.
- **Information architecture:** gave Claude the live pages (Home, Rulebook, Knowledge, Personas,
  Review, Account, "Run a review") and had it map the product's full structure from what exists.
- **Strategy:** explored showing governance results as structured decisions with a confidence
  level instead of long text answers. That led to a reusable high/medium/low confidence UI pattern.
- Featured in the products section of both versions of the company website redesign.
- Line: "For Tenet, I used Claude to map the full information architecture from the live product,
  then explored showing governance results as decisions with a confidence level, so reviewers know
  when to trust them and when to check."

### Marketing videos (lighter evidence; use only if relevant)
- Canva: when Claude's connector couldn't reach raw uploaded clips, Claude explained the limit and
  gave download steps.
- Product mockup video in Ultramock, controlled through a community MCP server set up in Claude
  Code (create project, set screen image, device tilt, background, depth of field).
- emPath GBTA booth: a matching PowerPoint with a slide for the recorded "Watch the demo" walkthrough.
- BlackBox Ignite Labs pitch deck opening with a 30-second intro film.

## ChatGPT: a design-thinking partner, not a generator of finished designs
- **Landeed Vault:** he defined the visual language for a custom icon system; ChatGPT generated
  more icons following those guidelines, which he reviewed and refined for consistency.
- **Empath:** explored alternative layouts for the event details page, especially presenting event
  dates and booking deadlines more clearly.
- **PlaySports+:** evaluated the animation storyboard and explored visual directions for
  communicating the product's capabilities.
- Also: breaking down complex requirements, exploring UX flows, refining microcopy, and
  challenging his own design decisions.
