# Finding Hyderabad design studios (Abrar asked 2026-12-13)

Use this when building the `ref-studio-*` targets (see "Design studios" in CLAUDE.md).
Goal: the best Hyderabad studios, each with its **own website** taken from the directory profile.

## Directories (go through all of them)

| Source | URL | Notes |
|---|---|---|
| Clutch UX/UI | https://clutch.co/in/agencies/ui-ux/hyderabad (`?page=1`..`4`) | ~200 firms. Main source. |
| Clutch Design | https://clutch.co/in/agencies/design/hyderabad | Many SEO/print shops: filter hard. |
| Clutch Product design | https://clutch.co/in/agencies/product-design/hyderabad | Small list. |
| Clutch Branding | https://clutch.co/in/agencies/branding/hyderabad | For branding-led studios. |
| Clutch Leaders Matrix | https://clutch.co/in/agencies/ui-ux/hyderabad/leaders-matrix | Best-rated ones, with websites. |
| DesignRush | https://www.designrush.com/agency/ui-ux-design/in/hyderabad | ~45 firms. |
| GoodFirms | https://www.goodfirms.co/directory/city/top-web-design-companies/hyderabad | General web design. |

How to read Clutch (learned 2026-12-13):
- The page's visible text shows only the sponsored cards. The full list is in the HTML: read each
  `a[href*="/profile/"]` card (name, size like `10 - 49`, city, "% UX/UI Design").
- "Serves Hyderabad, India" = NOT based in Hyderabad. Keep only cards whose location is a Hyderabad
  area (Hyderabad, Secunderabad, Madhapur, Kondapur, Gachibowli, Nanakramguda, Rai Durg...).
- The studio's website is in the profile's "Visit website" link: the `u=` (or `provider_website=`)
  parameter of the `r.clutch.co/redirect` url. Save that, not the Clutch url.
- From `fetch_page.js` (visible text only) the list may come back empty: load the HTML and parse the
  cards, or use the Leaders Matrix page.

## Filter

Keep: office in Hyderabad, 10-49 or bigger on Clutch (and ~15-20+ on LinkedIn/team page), design is a
main service (roughly 25%+ UX/UI, product or branding design), real client case studies on their site.
Skip: SEO / performance-marketing shops, pure dev/staffing firms, freelancers and 2-9 person outfits,
Enspirit and Enterpi.

## Seed list (seen 2026-12-13 on Clutch/DesignRush, NOT yet verified)

Design-led, Hyderabad on the listing:
- Divami Design Labs (divami.com, 50-249) - also has an open Lead UI/UX job (2026-12-13-divami-luud)
- Think Design (think.design, 50-249, HITEC City studio)
- Lollypop Design Studio, a Terralogic company (lollypop.design, 250-999) - check the Hyderabad office
- F1Studioz (f1studioz.com, 50-249) - check the Hyderabad office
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
