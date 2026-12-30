# Job-portal profile text (Naukri, Indeed, foundit, Instahyre, Wellfound, Cutshort, Shine)

Facts only from `profile/resume.yaml`. Not used on LinkedIn.
Privacy first: block **Enspirit** and **Enterpi** on every site (see memory `hide-from-enspirit`).

## Resume headline / profile title (rotate one per night for the freshness edit)

1. UI/UX Designer | Product Designer | Design Systems, Figma, Dashboards | 3 Yrs | Hyderabad
2. Product Designer | UI/UX Designer | Enterprise Dashboards, Design Systems, Figma | 3 Yrs
3. UI/UX & Product Designer | Figma, Design Tokens, Prototyping, B2B SaaS Dashboards | Hyderabad
4. UX/UI Designer | Product Design, Design Systems, Wireframing, Usability Testing | 3 Yrs

## Profile summary (long, up to ~1000 chars)

UI/UX and Product Designer with 3 years of experience designing enterprise dashboards, admin platforms and customer-facing products for clients including Nike and BMI (Broadcast Music, Inc.). I own end-to-end UX/UI: requirements gathering, user flows, information architecture, wireframes, prototypes, high-fidelity UI, usability testing and developer handoff. I build and scale design systems with design tokens, Figma Variables, component libraries and light/dark theming, including a hybrid MUI (Material UI) system for BMI's royalty analytics dashboard. On Nike Equipment Builder I redesigned a mobile-first customization flow that cut completion time from 6+ minutes to about 2 minutes in usability testing. Tools: Figma, FigJam, Framer, Miro, Photoshop, Illustrator, Lottie, Claude and Figma AI. Based in Hyderabad, can join in 15-20 days.

## Profile summary (short, ~300 chars)

UI/UX & Product Designer, 3 yrs. Enterprise dashboards, admin tools and design systems (design tokens, Figma Variables, MUI) for Nike and BMI. End-to-end: user flows, wireframes, prototypes, usability testing, developer handoff. Figma, Framer. Hyderabad.

## Job summary for the current role (Naukri employment "Job profile"; added 2026-12-17 at Abrar's request)

I design web apps, mobile-first flows, websites and enterprise dashboards for Enspirit's clients, from requirements and user flows to wireframes, prototypes, high-fidelity UI and developer handoff. I often design both sides of a product: the admin platform that controls what is available and the experience end users see. I build design systems with design tokens, Figma Variables and component libraries, and work with developers so components ship as designed. I also lead client calls, requirements gathering and design reviews. Key work: Nike Equipment Builder (athlete flow redesigned mobile-first, completion time cut from 6+ minutes to about 2 in usability testing, plus the admin platform), BMI royalty analytics dashboard with a hybrid Tonic + MUI design system (light and dark themes), Encore corporate travel platform (admin and employee booking), and the Enspirit website built in Framer. All my work follows WCAG accessibility standards. Tools: Figma, FigJam, Framer, Miro, Photoshop, Illustrator, Lottie, Claude, Figma AI.

## Key skills (most-searched first; use as many as the site allows)

UI/UX Design, Product Design, UX Design, UI Design, Figma, Design Systems, User Experience (UX), User Interface (UI), Wireframing, Prototyping, User Flows, Interaction Design, Visual Design, Dashboard Design, Information Architecture, Usability Testing, Design Tokens, Figma Variables, Component Libraries, Responsive Design, Mobile-First Design, Framer, FigJam, Miro, Adobe Photoshop, Adobe Illustrator, Lottie, MUI (Material UI), Developer Handoff, Requirements Gathering, Stakeholder Communication, Cross-functional Collaboration, AI-assisted Design (Claude, Figma AI)

## Basics

- Current: UI/UX Designer, Enspirit (formerly Enterpi), Hyderabad, Nov 2023 - present (3 yrs)
- Education: B.Tech (Bachelor of Technology) Mechanical Engineering, MLR Institute of Technology and Management (MLRITM), Dundigal, Hyderabad, 2020-2023 (B.Tech, not B.E.; MLRITM, not MLR Institute of Technology)
- Location: Hyderabad; preferred: Hyderabad only (onsite or hybrid; no remote, Abrar 2026-12-12). Where a site has a "remote" preference, turn it off.
- Current CTC 4.2 LPA; expected 7-10 LPA (one number 7-9, picked per job); notice 15-20 days
- Portfolio: https://syed-abrar.vercel.app · Dribbble: https://dribbble.com/designerabrar
- Resume to upload: `out/general/Syed_Abrar_Ali_Resume.pdf` (1 page, generic; rebuild with
  `python3 scripts/tailor.py out/general/tailoring.yaml` if the master resume changes)
- Profile photo: `out/photo/Profile_Picture.jpg` (1000px square, gitignored; source
  `~/Downloads/Images/Profile Picture.png`). On: Instahyre, foundit, Wellfound, Cutshort. Naukri keeps
  an older photo (its cropper wouldn't save); Indeed has none (its picker needs the Mac file dialog).
- Desired roles: Product Designer, UI/UX Designer, UX Designer, UI Designer, Design Systems Designer

## Privacy state (set 2026-12-10; the night run keeps it this way)

| Site | How Enspirit/Enterpi are kept out | Visibility |
|---|---|---|
| Naukri | Blocked companies: Enspirit Technology Services Hyderabad, EnterPi | "Immediately looking for a job" (hidden from blocked companies only) |
| foundit | Blocked: Enspirit Technology Services Pvt Ltd, Enterpi Software Solutions Pvt Ltd | Visible to other recruiters (mobile verified by Abrar 2026-12-10) |
| Instahyre | Blocked: EnterPi (Enspirit not in their list; re-checked 2026-12-12) | "Allow all except blocked" |
| Indeed | No block list | "Employers can't find you" (hidden) |
| Wellfound | Current company Enspirit: Wellfound never shows it that he's looking | "Open to offers" |
| Cutshort | No block list | "Open to hearing about interesting roles" (hidden from recruiters) |
| Shine | Block Recruiters list exists, but Enspirit/Enterpi aren't in Shine's company list (checked 2026-12-18), so they can't be blocked | Visible, "Actively Looking For Jobs" (account made 2026-12-18 via Google + mobile; 87%: summary 240-char cap, 15-skill cap, roles UI/UX + Product + UI Designer, Hyderabad, 4 LPA current, 8 LPA expected, 15 days, portfolio/Dribbble/LinkedIn links, resume + photo) |
| LinkedIn | Not touched | Not touched |

## Pending fixes (night run: do once, then delete the line)

- [ ] **Naukri portfolio link (Abrar asked 2026-12-31; do this first, next run, whatever the odd/even night):** on his Naukri profile change the
  portfolio / website link from syedabrar.framer.website to https://syed-abrar.vercel.app everywhere it appears (Accomplishments > Online profile / Work sample,
  summary, project links), save, reload and check it shows. Rebuild the general resume (`python3 scripts/tailor.py out/general/tailoring.yaml`, then
  render it), check it is 1 page with the new link, and replace the resume on Naukri with it. Report it in the morning summary.
- [ ] Same link change on Indeed, foundit, Instahyre, Wellfound, Cutshort and Shine, on their normal profile nights. LinkedIn and Dribbble: Abrar does those himself.

(none; 2026-12-12 night run: block lists re-checked on Naukri, foundit and Instahyre for "Enspirit", "Enspirit Technology Services", "EnterPi", "Enterpi Software Solutions": no other matching company names exist on those sites. Naukri notice already "15 Days or less", foundit notice already "15 days", "Immediately looking" kept on. Remote preferences removed on Instahyre, Wellfound and the foundit summary; Indeed was already on-site/hybrid only.)
