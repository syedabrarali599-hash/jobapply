# Finding Hyderabad design studios (Abrar asked 2026-12-12, sources added 2026-12-13)

Use this when building the `ref-studio-*` targets (see "Design studios" in docs/runbook/outreach.md). Everything in
CLAUDE.md and docs/runbook/outreach.md still apply (filters, research, emails, limits). This page only says WHERE to find studios.
Goal: as many good Hyderabad studios as possible, each with its **own website**, so the 3-a-day studio
emails never run dry.

## 1. Web search (as before)

"UI UX design studio Hyderabad", "product design agency Hyderabad", "branding and digital agency
Hyderabad". Then by area (where studios sit): "UI UX design agency Madhapur", "... HITEC City",
"... Gachibowli", "... Jubilee Hills", "... Banjara Hills", "... Kondapur", "branding studio Secunderabad".

## 2. Clutch (main list)

| List | URL |
|---|---|
| UX/UI | https://clutch.co/in/agencies/ui-ux/hyderabad (`?page=1`..`4`) |
| Design | https://clutch.co/in/agencies/design/hyderabad |
| Digital design | https://clutch.co/in/agencies/digital-design/hyderabad |
| Product design | https://clutch.co/in/agencies/product-design/hyderabad |
| Branding | https://clutch.co/in/agencies/branding/hyderabad |
| Web design | https://clutch.co/in/agencies/web-designers/hyderabad |
| Leaders Matrix | https://clutch.co/in/agencies/ui-ux/hyderabad/leaders-matrix |

How to read Clutch (learned 2026-12-13):
- The page's visible text shows only the 2-3 sponsored cards. The full list is in the HTML: read each
  `a[href*="/profile/"]` card (name, size like `10 - 49`, city, "% UX/UI Design").
- "Serves Hyderabad, India" = NOT based in Hyderabad: drop it. Keep cards whose location is a Hyderabad
  area (Hyderabad, Secunderabad, Madhapur, Kondapur, Gachibowli, Nanakramguda, Rai Durg, Kothaguda...).
- The studio's website is the profile's "Visit website" link: the `u=` (or `provider_website=`)
  parameter of the `r.clutch.co/redirect` url. Save that, not the Clutch url.
- If `fetch_page.js` gets an empty list or a block page, fetch the HTML and parse the cards, or use the
  Leaders Matrix page. If Clutch blocks the cloud entirely, say so in the commit message and use the rest.
- On each kept studio's Clutch profile, look at "similar providers" for more Hyderabad studios.

## 3. Other directories

- DesignRush: https://www.designrush.com/agency/ui-ux-design/in/hyderabad (also `/branding/in/hyderabad`,
  `/website-design-development/in/hyderabad`)
- GoodFirms: https://www.goodfirms.co/directory/city/top-web-design-companies/hyderabad and its UI/UX
  category for Hyderabad
- The Manifest (themanifest.com), Sortlist (sortlist.com), TechBehemoths (techbehemoths.com): web search
  "<site> UX design Hyderabad" and use their Hyderabad list pages.

## 4. Portfolio sites (studios show their work here)

- Dribbble and Behance: web search `site:dribbble.com Hyderabad studio`, `site:behance.net Hyderabad
  design studio`, `site:behance.net Hyderabad branding agency`. Team/agency pages only, not freelancers.
- Awwwards / CSS Design Awards: web search "awwwards agency Hyderabad", "cssdesignawards Hyderabad".

## 5. Studios that are hiring

- Any employer in `data/jobs.csv` (any status, incl. night-run rows from Naukri/Instahyre/Wellfound/
  Cutshort) that is a design studio or digital agency: add it as a studio target too (its open role
  makes it a stronger target). E.g. Designlensux Studio (seen 2026-12-12).
- Web search `"design studio" Hyderabad careers UI UX designer` and `"we're hiring" UI UX designer studio
  Hyderabad`.

## 6. Design awards and community

Web search for Hyderabad winners/speakers/sponsors: "Kyoorius Design Awards Hyderabad", "India Digital
Awards agency Hyderabad", "Hyderabad Design Week studio", "UXPA / IxDA Hyderabad sponsors". Keep only
studios that pass the filter.

## 7. LinkedIn (night run, Abrar's browser)

The night run's Part E (even nights) also searches LinkedIn Companies for Hyderabad design studios and
adds new ones as `target` rows with "unverified" in the notes. The morning run checks them like any
other target (site, size, Hyderabad office) and drops the ones that fail.

## Filter (same as docs/runbook/outreach.md)

Keep: office in Hyderabad, roughly 15-20+ people (Clutch 10-49 or bigger, then LinkedIn/team page),
design is a main service (roughly 25%+ UX/UI, product or branding design), real client case studies on
their site, likely budget 6 LPA+. Skip: SEO / performance-marketing shops, pure dev/staffing firms,
freelancers and 2-9 person outfits, studios that clearly share clients or founders with Enspirit,
Enspirit and Enterpi.

## Pace

- First run: do sources 1-3 fully (one big sweep), then the seed list below.
- After that, each morning: one or two of sources 3-6 in turn (not all every day), plus section 5 and
  the night run's LinkedIn finds. Re-sweep Clutch once a month.
- Every found studio gets a row, even past ~30: extra ones wait as `target` with "backlog" in the notes
  and move up as others get emailed or closed. The 3-studio-emails-a-day cap stays.

## Seed list (seen 2026-12-13 on Clutch/DesignRush, NOT yet verified)

Design-led, Hyderabad on the listing:
- Divami Design Labs (divami.com, 50-249). Also has an open Lead UI/UX job (2026-12-13-divami-luud).
- Think Design (think.design, 50-249, HITEC City studio)
- Lollypop Design Studio, a Terralogic company (lollypop.design, 250-999). Check the Hyderabad office.
- F1Studioz (f1studioz.com, 50-249). Check the Hyderabad office.
- Prabal Design (prabal.design, 10-49, Secunderabad, 90% UX)
- 8views (8views.com, 50-249)
- Studio Pinak (studiopinak.com, 10-49)
- Happening Design Studio (happening.design)
- Index Studio (10-49, 70% UX), Ideeo (10-49, 50% UX), Artise Design Studio (10-49), PIXL (10-49)
- Fountane (product studio, DesignRush), Ripple Design, Thoughtful Design, Box Day Out Design
- Zemoso Technologies (250-999, product studio), TechnoIdentity (250-999), Avice, Zeto Studio
- Livo Design, Wild Flower Digital (branding/digital, 10-49)

Too small (2-9) on Clutch, skip unless the site shows otherwise: xDesignWorks, Upslide, DevForce,
Mintuitive, Caffeine UX.
