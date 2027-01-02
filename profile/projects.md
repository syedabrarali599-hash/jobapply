# Abrar's projects: what each one can be used for

Added 2026-12-10 from Abrar's project notes (drafted with ChatGPT, so lower trust than
`resume.yaml`). **When this file and `resume.yaml` / `ai_usage.md` disagree, those win.**
Use this file for form answers, cover letters and interview prep, not to add resume bullets:
anything here that isn't already in `resume.yaml` needs Abrar's OK before it goes on a resume.

Rules that come with it:
- Say what *Abrar* did, not what the team or product did.
- Keep metrics exactly as written, with their context. The only quantified outcome is Nike's
  6+ min -> ~2 min. No other project has a metric: never invent one.
- "Limited detail" projects: name them, don't describe responsibilities beyond what's here.
- Don't call concepts or assignments shipped features.

## Strongly documented (already on the resume)

**Nike Equipment Builder** (athlete customization flow + admin platform)
- Admin side manages leagues (NFL, NCAA, MLB), glove types, colors, materials, new releases.
- Mobile-first, step-by-step athlete flow with live gear preview; reusable Figma components for handoff.
- Sessions with real athletes: ~2 min vs 6+ min for the legacy flow. Call it observed completion
  time in sessions with real athletes, not a formal study; no participant counts or business impact.

**BMI Royalties Dashboard**
- Restructured dense earnings and track-level data into overview metrics and detail views.
- Qualitative outcome only (clearer hierarchy).

**BMI Tonic + MUI design system**
- Tonic is BMI's design system. **Abrar helped build Tonic (he did about half of it; he did not create it alone or originate it)** and he created the Tonic + MUI hybrid himself (confirmed 2026-12-11). He led the Tonic design-system work and created the Tonic + MUI hybrid entirely himself (confirmed 2026-12-11). Safe to say: "Design Systems Lead" as his role on this project (not a company job title), "led Tonic and built about half of it", "created the Tonic + MUI hybrid on my own". Not "created Tonic" alone or from scratch. The hybrid: Tonic
  colors -> semantic tokens -> MUI palette and naming, in Figma Variables, light and dark themes,
  applied to the royalty dashboard. Bridged the brand and the MUI codebase without replacing either.

**Encore** (corporate travel: organizer/admin + employee booking). **Now OK to show publicly: Abrar said the client is fine with it (2026-12-25)**, replacing the 2026-12-11 "never on the portfolio" rule. Case study lives in the portfolio site (~/Desktop/Portfolio, Next.js, repo syed-abrar-portfolio).
- Team and role (Abrar, 2026-12-25): 2025. A redesign: an older app existed. Team of 3; he led it: ran all the client calls
  and owned the designs. One teammate was the researcher who wrote the tickets and managed the documents; the other helped
  complete the work. His job: understand the complex flows described in tickets, explore several solutions for each
  problem, and keep talking with the client in regular meetings until they landed on a better one. Small team = a real
  challenge. No user testing on Encore: never claim it.
- Multi-role workflows, event and booking management, dashboards, booking flows for both roles.
- AI stories for Encore are in `ai_usage.md`.
- Confirmed 2026-12-25: he designed the **iOS app (live on the App Store)** and the desktop dashboard. It is his
  shipped mobile app; say so whenever a posting asks for one. Wrote the design spec for developers; traced and
  fixed a Lottie animation that showed empty on mobile (a platform-specific fix). App Store link: not added yet.
- Matches: travel and booking, consumer mobile apps, jobs asking for a shipped iOS/mobile app, multi-role products.

**Tepigo** (Android food delivery app, also called "Go"). **Enspirit work: Abrar is designing it at Enspirit now.**
Corrected by Abrar 2026-12-25: never call it a personal or own project. Still in progress, not live: always say "in
progress" / "hasn't launched yet". Screens not confirmed yet, so keep the claim to "designing the Android app".
- Matches: food delivery, e-commerce, consumer apps, jobs asking for Android experience.

**Enspirit website and brand**
- Redesign, brand direction, UI/UX, built solo in Framer with Framer CMS; project-first case
  studies so new work can be added without redesigning pages. No traffic/lead metrics.

## Told by Abrar himself (voice note, 2026-12-12): safe to describe, not resume bullets without his OK

These come straight from Abrar, so they are as trustworthy as `resume.yaml`. No metrics on any of them:
never invent one. Never mention an NDA in any application text (Abrar, 2026-12-12). **All five were Enspirit client or
internal work, not freelance** (confirmed 2026-12-12): say "at Enspirit" / "for a client at Enspirit".

**Seeneemaa** (he says "Cinema"): a platform for the film industry
- It connects casting teams (casting directors, production recruiters) with people who want to work
  in films: actors, musicians, models and other performers.
- He owned it end to end, on his own: client calls twice a week, research, the admin side, the user side,
  the branding and the website.
- The client already had rough screens. He reworked them: cleaner user flows, fewer clicks, and a better
  information architecture.
- Look and feel: dark mode by default (light mode too), a yellow/gold accent after starting with red, and
  a spotlight theme across the UI to give it a movie feel. The website is very visual.
- A new industry for him; he picked it up quickly.
- Screens can be shown (not on the portfolio site yet). No public link.
- Matches: media and entertainment, marketplaces, branding, visual-heavy UI, websites, client-facing work.

**Empath / emPath**: branding for a corporate travel booking platform (a separate product and client
from Encore; never mix the two)
- He did the whole branding.
- No competitor had a glassy look, so he went with a glass style to stand out.
- Colors taken from a Picasso painting for a natural feel. Friendly and fresh, but still corporate,
  with soft gradients.
- Also parts of the portal UI, like the event-details page (making event dates and booking deadlines
  clearer; see ai_usage.md), and the GBTA booth deck.
- Don't say he designed the whole Empath app: branding plus parts of the portal.
- Matches: branding, travel and booking, B2B products that want to feel friendly.

**Baseline**: an AI-driven (agentic) design system
- The idea: a designer or PM types a prompt, and an AI agent builds the screens in the team's own design
  style, not its own.
- He built the Figma component library, the matching coded components (with Claude), patterns made
  from those components, and documentation the agent reads: what each component is for, and how to use
  it and how not to.
- He researched how agentic design systems work before writing the docs.
- The idea came from Enspirit's head of design; he built the whole thing. Say "built", not "came up with".
- It's done and in use at Enspirit on an internal project. Small changes no longer need a designer every
  time, so work moves faster. No numbers.
- Grew out of his earlier Figma plugin, Adopt.
- Matches: design systems, AI products, teams that want to design faster.

**BookMyCA** (Enspirit client): a platform for CA, GST, registration and other legal work for
businesses; main competitor IndiaFilings. Website: https://www.bookmyca.com/
- He designed the whole website in Figma and built it with Claude.
- Branding and logo: the letter "B" (for BookMyCA, not a bee) drawn as a friendly mascot with eyes in
  the middle; the shape also reads as a calendar. The check mark in the bottom of the B works as a smile,
  as "done", and as a CA's tick. The eyes blink in some places.
- Rich, corporate, slightly serious style. He drew custom illustrations and animated them in light HTML
  with Claude, so the site stays fast.
- He set up an icon system: brand rules saved in a ChatGPT project, so new icons match the brand instead
  of coming from public icon libraries.
- (Replaces the old note "ownership was limited": Abrar corrected it on 2026-12-12.)
- Matches: fintech, legal and B2B services, logos and branding, illustration, websites.

**Sportster**: a sports booking app; he designed the whole website (not the app): bold fonts, strong
visuals, app screens shown through the page.
Matches: sports and consumer apps, websites.

## Personal project (not Enspirit): Barkath

**Barkath**: a budget app for India that answers one question, "how much can I spend this week?" Added 2027-01-02 from Abrar's
fact-checked source file, the app's code and its commit history. Abrar chose the name 2027-01-02 (Hindi/Urdu "barkath": the blessing
that makes money last and go further; always spelled with the h: **Barkath**, his choice; never "Barkat" or "Itna"); the live app still says "Money" until the rename on its beta is released. Case study: `case-studies/barkath/` (LinkedIn carousel + post text).
- **His own personal project, built for his own money. Never say "at Enspirit" or "for a client" about it.** One user: him.
- Role: he decided what it does, designed the Home cards in Figma and chose what stayed and what went. Built with Claude Code.
  Say "designed it and built it with Claude Code", never that he wrote the code by hand.
- Problem: a bank balance doesn't say how much is safe to spend (bills, two banks, month runs salary to salary).
- Story: version one had separate funds, bill and salary planners, charts and a chat. It was too confusing, so 37 minutes after the
  first commit he rebuilt it from zero around one number, "Left this week", with 16 bars that turn orange as the money is spent.
- Money is split into Balance, Savings and Buffer. Savings goals are split into 3 steps; only the current one has a progress bar.
- Setback: Google Pay declined many payments started from his app. New flow: pick the category, pay in Google Pay as usual, and the
  Android app logs the real amount from the bank SMS.
- **AI coach inside the app (Google Gemini)**: a chat in English, Hindi or Hinglish that sees his balance, bills and spending and tells him
  how much he can spend and how to make the most of his salary, plus one tip a day and a monthly review. Abrar wants this mentioned (2027-01-02).
  It only suggests, as cards; nothing changes until he taps Apply, and there is Undo. The app does the maths and gives the AI finished numbers.
- Web app (works offline) + Android app (own phone, not on the Play Store). Light and dark modes.
- Hook Abrar chose (2027-01-02): "I designed and built my own app in under 18 hours. Just me, Figma and Claude Code." Always name Claude Code
  with it. It means first saved version to a working Android app, on the clock; savings goals and polish came after.
- Safe numbers, from the commit history: rebuilt after 37 minutes; an Android app that logs bank SMS in under 18 hours; about 3 days
  from first commit to the current version. Nothing else.
- Never claim: users, downloads, ratings, money saved, user research or testing, SMS accuracy across banks, "nothing leaves your phone"
  (the AI coach sends budget data to Google if used; the SMS text is never sent).
- Never share the app link or its repository, his real amounts or his bank names.
- Icons are from thiings.co (non-commercial licence): credit them wherever the screens are posted.
- Matches: fintech, payments, banking, personal finance, consumer mobile apps, Android, AI products, startups, jobs asking for
  side projects, designers who build, or 0-to-1 work.

**Wording rule:** keep it simple. Plain sentences with a few design terms (user flows, information
architecture, design system...), never a wall of jargon. And a term only goes in if he really did it:
Seeneemaa's research was looking into the industry and the existing screens, not user interviews.

## Confirmed skills and limits (Abrar, 2026-12-25)
- Job title is **UI/UX Designer** (not Jr.), confirmed 2026-12-25. The old Framer About page said "Jr.": wrong.
- Uses Figma variants; reviews builds with developers before release.
- Has NOT done user interviews: never claim them (usability testing yes, Nike).
- Rive and HTML/CSS: not claimed.

## Other projects (limited detail: name them, keep claims small)

| Project | What it was | Safe to say |
|---|---|---|
| BMI Licensee Portal | BMI licensing portal, separate from the dashboard | He has project exposure to it; no detailed responsibilities yet |
| Safe Decisions | Usability testing | Usability-testing exposure; no method, participants or findings |
| Landeed Vault | Product-design assignment | Reframed a document locker into proactive property monitoring ("Watch -> Notice -> Act"); removed date selection from the core flow; chatbot as support, not the USP; custom icon system |
| IIDM | Customer portal | Copy for registration and login, including OTP messaging |
| PlaySports+ | Animation/storyboard | Reviewed the storyboard and visual presentation, explored how template UI cards sit around explanatory text |
| Discovr AI | Product-design assignment (AI-native B2B creator advertising) | Campaign creation, creator selection, negotiation, campaign overview, an AI-assisted step; hi-fi Figma screens, clickable prototype, design rationale. Employer/client status unconfirmed: use only when relevant |

## Other company products (don't claim)
AURA (testing automation), Deem, Starship: Enspirit products. Don't attribute design work on them
to Abrar. Tenet: his UX/IA work is in `ai_usage.md`; use only that.

## Points that disagree with other files (other files win)
- Baseline: the notes say not to claim it generates code; Abrar's own account (`ai_usage.md` and the
  2026-12-12 voice note above) says agents build working screens from it. Use his account.
- Gender: notes said "not specified"; Abrar confirmed Male.
- College: confirmed 2026-12-10: **B.Tech in Mechanical Engineering, MLR Institute of Technology and
  Management (MLRITM)**, Dundigal, Hyderabad. Not B.E., and not "MLR Institute of Technology".

## Tools seen across the work
Figma, FigJam, Miro, Framer, MUI, Claude, Photoshop, Illustrator, Lottie, Spline (all on the resume),
plus Adobe XD, Unicorn Studio and After Effects (not on the resume; name them only when a form asks
about tools he has used, and only on projects where they were actually used).

**Titles:** his job titles were never "Jr."; use the titles in resume.yaml (confirmed 2026-12-11).
