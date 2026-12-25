#!/usr/bin/env python3
"""Build Abrar's portfolio (static site in portfolio/, served by Vercel with Root Directory = portfolio).

  python3 scripts/build_portfolio.py

All copy lives here so every page shares one header, footer and style. Facts must come from
profile/resume.yaml and profile/projects.md (no invented results, quotes or metrics).

Encore shots: drop PNG/JPG files into portfolio/assets/encore/ using the names in ENCORE_SHOTS
(e.g. booking-1.png). Rebuild, and each placeholder is replaced by the real screen.
Other case-study images are still served from the old Framer site (framerusercontent.com).
"""
from pathlib import Path
import html

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "portfolio"
ENC = OUT / "assets" / "encore"
FR = "https://framerusercontent.com/images/"
EMAIL = "syedabrarali599@gmail.com"
APP_STORE_URL = ""  # Encore App Store link: paste it here when Abrar shares it.
YEAR = 2026


def fr(img, w=1600):
    return f"{FR}{img}?scale-down-to={w}"


# ---------- shared bits ----------

def page(title, desc, body, current="", path=""):
    nav = [("Home", "/"), ("Work", "/work"), ("About", "/about"), ("Contact", "/contact")]
    cur = ' aria-current="page"'
    links = "".join(f'<a href="{u}"{cur if current == n else ""}>{n.upper()}</a>' for n, u in nav)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(desc)}">
<meta property="og:title" content="{html.escape(title)}">
<meta property="og:description" content="{html.escape(desc)}">
<meta property="og:type" content="website">
<meta name="theme-color" content="#242b26">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Bayon&family=IBM+Plex+Mono:wght@400;500&family=Inter:wght@400;500;600&family=Pinyon+Script&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/assets/site.css">
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<div class="wrap">
<header class="topbar"><a href="/">ABRAR</a><span class="rule" aria-hidden="true"></span><span>© {YEAR}</span></header>
<main id="main">
{body}
</main>
{cta()}
<footer class="foot">
<div><a href="mailto:{EMAIL}">Email</a><a href="https://www.linkedin.com/in/syedabrar23/">LinkedIn</a><a href="https://dribbble.com/designerabrar">Dribbble</a><a href="https://x.com/abrarDdesigner">X</a></div>
<div>© {YEAR} Syed Abrar Ali · Hyderabad, India</div>
</footer>
</div>
<nav class="nav" aria-label="Main">{links}</nav>
</body>
</html>
"""


def cta():
    return f"""<section class="cta" aria-labelledby="cta-h">
<p class="status"><span class="dot" aria-hidden="true"></span>Open to UI/UX roles in Hyderabad</p>
<h2 id="cta-h" class="display" style="margin-top:22px">Let's work <span class="script">together</span></h2>
<div class="btns"><a class="btn solid" href="mailto:{EMAIL}">{EMAIL}</a><a class="btn" href="https://www.linkedin.com/in/syedabrar23/">LinkedIn</a></div>
</section>"""


def tags(items):
    return '<div class="tags">' + "".join(f"<span>{t}</span>" for t in items) + "</div>"


def shot(name, label, kind="phone"):
    """A screen slot: the real file if it exists in assets/encore/, else a labelled placeholder."""
    for ext in ("png", "jpg", "jpeg", "webp"):
        f = ENC / f"{name}.{ext}"
        if f.exists():
            return f'<div class="{kind}"><img src="/assets/encore/{f.name}" alt="Encore: {html.escape(label)}" loading="lazy"></div>'
    return f'<div class="{kind} ph" role="img" aria-label="Encore: {html.escape(label)} (screen coming soon)"><b>Encore</b>{html.escape(label)}<span>Screen coming soon</span></div>'


def encore_thumb():
    for ext in ("png", "jpg", "jpeg", "webp"):
        f = ENC / f"cover.{ext}"
        if f.exists():
            return f'<img src="/assets/encore/{f.name}" alt="Encore iOS app screens" loading="lazy">'
    return f"""<div class="encore-cover" style="height:100%;aspect-ratio:auto;border:0;border-radius:0">{shot('cover-1','Home','phone')}{shot('cover-2','Booking','phone')}{shot('cover-3','Trip details','phone')}</div>"""


# ---------- projects (order = order on the site) ----------

PROJECTS = [
    dict(slug="encore", name="Encore iOS App", new=True, wide=True,
         blurb="A corporate travel booking app, live on the App Store. Employees book their own trips; organizers manage events and book for a whole group.",
         tags=["UI/UX", "iOS APP", "TRAVEL BOOKING", "SHIPPED"]),
    dict(slug="nike", name="Nike Equipment Builder", img="vhkldQSN9nrW7Dx5FlsJQ0bJmUk.png",
         blurb="A mobile-first tool where athletes customize their gear, plus the admin platform behind it.",
         tags=["UI/UX", "MOBILE-FIRST WEB", "USABILITY TESTING"]),
    dict(slug="bmi-royalties-dashboard", name="Royalties Dashboard (BMI)", img="THDlXTHtswpGdGWQ3l9CFoHlmuQ.png",
         blurb="A royalty dashboard that helps artists understand performance, earnings and track details without drowning in data.",
         tags=["UI/UX", "DASHBOARD"]),
    dict(slug="mui-tonic-design-system", name="MUI + Tonic Design System", img="PB1Jem5SQZLMaIt29cbnExdJc.png",
         blurb="A design system that connects BMI's own Tonic system with the MUI components their developers were already using.",
         tags=["DESIGN SYSTEM", "FIGMA VARIABLES / TOKENS"]),
    dict(slug="enspirit-website", name="Enspirit Website / Branding", img="z401K08yqP5suQst9XtEol3GHno.png",
         blurb="The Enspirit website, designed and built on my own in Framer, including the branding and CMS.",
         tags=["UI/UX", "BRANDING", "FRAMER"]),
]


def grid(projects):
    out = []
    for p in projects:
        thumb = encore_thumb() if p["slug"] == "encore" else f'<img src="{fr(p["img"], 1024)}" alt="{html.escape(p["name"])} preview" loading="lazy">'
        new = '<span class="new">NEW</span>' if p.get("new") else ""
        out.append(f"""<a class="card{' wide' if p.get('wide') else ''}" href="/case-studies/{p['slug']}">
<div class="thumb">{thumb}</div>
<h3>{p['name']}{new}</h3>
<p>{p['blurb']}</p>
{tags(p['tags'])}
</a>""")
    return '<div class="grid">' + "\n".join(out) + "</div>"


def work_section(h="h2"):
    return f"""<section class="work" aria-labelledby="work-h">
<div class="work-head"><h2 id="work-h" class="section">Selected <span class="script">work</span></h2>
<p>Mobile apps, web products and design systems. Each one starts with a messy flow and ends with something people can get through without help.</p></div>
{grid(PROJECTS)}
</section>"""


SERVICES = [
    ("01", "FIGMA", "Mobile app design", "iOS and Android apps, from user flows and wireframes to prototypes and final UI. I start with the phone and work up from there."),
    ("02", "FIGMA · MUI", "Web products & dashboards", "Responsive web apps, admin tools and dashboards that make complex data and multi-step flows easy to follow."),
    ("03", "FIGMA VARIABLES", "Design systems", "Working inside an existing system, adding the components it is missing, and setting up tokens and light/dark themes developers can use."),
    ("04", "FRAMER · CLAUDE", "Websites & branding", "Brand identity and marketing websites, designed and built in Framer, with a CMS so new work can be added without redesigning pages."),
]
TOOLS = ["FIGMA", "FIGJAM", "FRAMER", "CLAUDE", "CHATGPT", "FIGMA AI", "LOTTIE", "MIRO", "SPLINE", "PHOTOSHOP", "ILLUSTRATOR", "AFTER EFFECTS"]
LOGOS = ["nHNT9QEYmeilPderYBqcHXXIJ24", "2en4JsUu4gDifmkBJ4DhZNME5eA", "GvMSXk9WAdfqBqqr6s9bMxCV04s", "mUC2QSsigqWQ9TmJFDNFZNE1jj0",
         "ZacUMvqBX1g9VfovfPnSE3qtiI", "2nuvh71CyadOWe9URtIgYsJWGM", "jceDLsVc2BnYG6TJlLOVWAa8zY", "QmLxMlv87Yu4Gra1LRUGrdLitE"]


def services_section():
    s = "".join(f'<div class="service"><span class="label">[ {n} ] • {t}</span><h3>{h}</h3><p>{p}</p></div>' for n, t, h, p in SERVICES)
    return f"""<section class="band" aria-labelledby="svc-h">
<h2 id="svc-h" class="section">What I <span class="script">do</span></h2>
<div class="services">{s}</div>
<p class="label" style="margin-top:40px">TOOLS I USE</p>
<div class="tools">{''.join(f'<span>{t}</span>' for t in TOOLS)}</div>
</section>"""


def logos_section():
    imgs = "".join(f'<img src="{fr(l + ".png", 512)}" alt="" loading="lazy">' for l in LOGOS)
    return f"""<section class="band" aria-labelledby="logo-h">
<h2 id="logo-h" class="section">Brands I've <span class="script">worked with</span></h2>
<p style="color:var(--ink-2);max-width:620px;margin:20px 0 0">Client work at Enspirit, for global brands like Nike and BMI (Broadcast Music, Inc.) and for younger startups.</p>
<div class="logos">{imgs}</div>
</section>"""


# ---------- pages ----------

def home():
    body = f"""<section class="hero">
<h1 class="display">Designing <span class="script">my</span> <br>own reality</h1>
<p class="status"><span class="dot" aria-hidden="true"></span><span>UI/UX designer at <a href="https://enspirit.co/">Enspirit</a> · Hyderabad</span></p>
</section>
<section class="intro" aria-labelledby="intro-h">
<p id="intro-h" class="label">[ Quick intro ]</p>
<p class="big">I design <em>mobile apps</em>, <em>web products</em> and <em>design systems</em> that people can actually use.</p>
<div class="cols">
<p>I'm Abrar, a UI/UX designer in Hyderabad with 3 years at Enspirit. I designed a corporate travel booking app that is now live on the App Store, a gear customizer for Nike athletes, and dashboards and a design system for BMI. I like taking a flow that feels complicated and making it feel obvious.</p>
<div class="btns" style="justify-content:flex-end"><a class="btn solid" href="/case-studies/encore">See the Encore app</a><a class="btn" href="/about">About me</a></div>
</div>
</section>
{work_section()}
{services_section()}
{logos_section()}"""
    return page("Syed Abrar Ali · UI/UX Designer, Hyderabad",
                "UI/UX designer in Hyderabad. Mobile apps (iOS, Android), responsive web, dashboards and design systems. Work for Nike, BMI and Encore.",
                body, "Home")


def work():
    body = f"""<section class="hero" style="padding-bottom:0">
<h1 class="display" style="font-size:clamp(70px,12vw,180px)">Where ideas <span class="script">became</span><br>products</h1>
<div class="btns" style="margin-top:26px"><a class="btn" href="https://dribbble.com/designerabrar">Follow on Dribbble</a></div>
</section>
{work_section()}"""
    return page("Work · Syed Abrar Ali", "Case studies: Encore iOS app, Nike Equipment Builder, BMI Royalties Dashboard, MUI + Tonic design system, Enspirit website.", body, "Work")


def about():
    body = f"""<section class="cs-hero" style="padding-top:60px">
<div>
<p class="label">[ About ]</p>
<h1 class="display" style="font-size:clamp(54px,7vw,104px);margin-top:14px">Most products don't fail because they look bad. They fail because they're <span class="script">confusing</span>.</h1>
</div>
<div class="lead">
<img src="{fr('ey8MqqvFKnmwnbrh6ckL2SFKk.png', 1024)}" alt="Syed Abrar Ali" style="border-radius:20px;border:1px solid var(--line);max-width:420px;width:100%;margin-bottom:26px">
<p>Hi, I'm Abrar, a UI/UX designer in Hyderabad. I care about making products simple, clear and actually usable.</p>
<p>I try to reduce friction, simplify flows and make every step feel intentional. I question what's needed, remove what isn't, and help people move forward without having to think too much.</p>
<p>I've worked on travel booking, sports, music royalties and agency websites, and I work closely with developers so the design turns into a real, working product, not just polished screens. I follow WCAG accessibility standards on every project.</p>
</div>
</section>
<section class="band" aria-labelledby="exp-h">
<h2 id="exp-h" class="section">Career <span class="script">experience</span></h2>
<div class="services" style="grid-template-columns:1fr">
<div class="service"><span class="label">NOV 2023 - NOW · HYDERABAD</span><h3>UI/UX Designer · Enspirit (formerly Enterpi)</h3>
<p>I design customer-facing apps, websites, admin tools and dashboards for clients like Nike and BMI, from user flows and wireframes to final UI, specs and build review. I run client calls, present designs and rework them based on feedback.</p></div>
<div class="service"><span class="label">2020 - 2023 · HYDERABAD</span><h3>B.Tech, Mechanical Engineering · MLRITM</h3>
<p>MLR Institute of Technology and Management.</p></div>
</div>
</section>
{services_section()}
{logos_section()}"""
    return page("About · Syed Abrar Ali", "Syed Abrar Ali, UI/UX designer in Hyderabad with 3 years at Enspirit.", body, "About")


def contact():
    body = f"""<section class="hero">
<p class="label">[ Contact ]</p>
<h1 class="display" style="font-size:clamp(64px,11vw,170px);margin-top:14px">One message <span class="script">away</span></h1>
<p style="color:var(--ink-2);max-width:620px;font-size:19px;margin:26px 0 30px">The quickest way to reach me is email. I usually reply the same day.</p>
<div class="btns"><a class="btn solid" href="mailto:{EMAIL}">{EMAIL}</a><a class="btn" href="https://www.linkedin.com/in/syedabrar23/">LinkedIn</a><a class="btn" href="https://dribbble.com/designerabrar">Dribbble</a></div>
</section>"""
    return page("Contact · Syed Abrar Ali", "Get in touch with Syed Abrar Ali, UI/UX designer in Hyderabad.", body, "Contact")


# ---------- case studies ----------

def case(slug, title, role, name_html, year, lead, facts, cover, sections, media=""):
    f = "".join(f"<div><dt>{k}</dt><dd>{v}</dd></div>" for k, v in facts)
    toc = "".join(f'<a href="#{s[0]}">{s[1]}</a>' for s in sections)
    secs = "".join(f'<section class="cs-section" id="{sid}"><span class="num">{i + 1:02d}</span><h2>{h}</h2>{c}</section>'
                   for i, (sid, h, c) in enumerate(sections))
    idx = [p["slug"] for p in PROJECTS].index(slug)
    nxt = PROJECTS[(idx + 1) % len(PROJECTS)]
    body = f"""<section class="cs-hero">
<div><p class="label">Role - {role}</p><h1 class="display">{name_html}</h1><div class="year">{year}</div></div>
<div class="lead">{lead}</div>
</section>
<dl class="facts">{f}</dl>
{cover}
<div class="cs-body"><nav class="toc" aria-label="On this page">{toc}</nav><div>{secs}</div></div>
{media}
<a class="next" href="/case-studies/{nxt['slug']}"><span><span class="label">NEXT PROJECT</span><b>{nxt['name']}</b></span><span class="btn">View →</span></a>"""
    return page(f"{title} · Case study · Syed Abrar Ali", html.unescape(lead.split("</p>")[0].replace("<p>", ""))[:155], body, "Work")


def ul(items):
    return "<ul>" + "".join(f"<li>{i}</li>" for i in items) + "</ul>"


def encore():
    store = (f'<a class="btn solid" href="{APP_STORE_URL}">View on the App Store</a>' if APP_STORE_URL else "")
    lead = f"""<p>Encore is a corporate travel booking product. Some people use it to book their own trips. Others manage events and book travel for a whole group.</p>
<p>In 2025 we redesigned the iOS app, which is now live on the App Store, along with the desktop dashboard that goes with it. I led the design on a team of three. This case is about the mobile app.</p>
<div class="btns">{store}<a class="btn" href="#process">How I worked</a></div>"""
    facts = [("Role", "Lead UI/UX Designer"), ("Team", "3 people"), ("Platform", "iOS app + desktop dashboard"), ("Status", "Live on the App Store")]
    cover = f'<div class="encore-cover">{shot("cover-1", "Home screen")}{shot("cover-2", "Booking flow")}{shot("cover-3", "Trip details")}</div>'
    sections = [
        ("problem", "The problem", """<p>Encore already had an app, but booking business travel is not a simple flow. There are a lot of steps, and there are two very different kinds of people using it.</p>
<p>An employee booking their own trip wants to get it done quickly. An organizer running an event has to book for many people at once and keep track of all of it. Both of them are doing it on a phone.</p>
<p class="quote">One booking flow had to work for the person booking one trip and the person booking for a whole group.</p>"""),
        ("team", "A team of three", """<p>We were a small team, and that was one of the real challenges of this project. There was a lot to design and only three of us to do it.</p>
<div class="team">
<div class="me"><b>Me · Lead designer</b><span>Ran all the client calls, worked through the flows and owned the designs, from first options to final screens.</span></div>
<div><b>Researcher</b><span>Wrote the tickets that described each flow and kept all the project documents in order.</span></div>
<div><b>Teammate</b><span>My other helping hand, who worked with me to get everything finished on time.</span></div>
</div>
<p>Leading the team mostly meant two things: understanding every flow well enough to explain it back to the client, and making sure the three of us were always working on the right thing.</p>"""),
        ("process", "How I worked", """<p>Each part of the app started as a ticket that described a flow, often a complicated one with several roles and rules. My job was to understand it fully and come up with a solution for each problem in it.</p>
<div class="steps">
<div><b>Understand</b><span>Read the ticket, map the flow and the people in it, and list the problems.</span></div>
<div><b>Explore</b><span>Design more than one solution for each problem instead of betting on the first idea.</span></div>
<div><b>Talk it through</b><span>Walk the client through the options in regular calls and hear what really matters.</span></div>
<div><b>Refine</b><span>Combine the best parts, polish the screens and prepare them for developers.</span></div>
</div>
<p>The ongoing conversations with the client were the most useful part. Showing two or three options side by side made it much easier for them to tell me what they actually needed, and we usually landed on something better than any single first idea.</p>"""),
        ("screens", "The app", f"""<p>The key screens of the redesigned iOS app.</p>
<figure class="shots"><div class="phones">{shot('booking-1', 'Booking: step 1')}{shot('booking-2', 'Booking: step 2')}{shot('booking-3', 'Booking: confirm')}</div>
<figcaption>Booking a trip.</figcaption></figure>
<figure class="shots"><div class="phones">{shot('trips-1', 'My trips')}{shot('trips-2', 'Trip details')}{shot('trips-3', 'Payment methods')}</div>
<figcaption>Trips, trip details and payment methods.</figcaption></figure>
<figure class="shots"><div class="phones two">{shot('organizer-1', 'Organizer: event')}{shot('organizer-2', 'Organizer: book for a group')}</div>
<figcaption>The organizer side: managing an event and booking for a group.</figcaption></figure>"""),
        ("dashboard", "The desktop side", f"""<p>The same product has a desktop dashboard, which I designed too. It covers things like traveller risk, shown with a three-level hierarchy you can collapse, in both light and dark themes. I also designed invoices in three different directions for the client to choose from.</p>
<figure class="shots">{shot('dashboard', 'Desktop dashboard', 'desk')}</figure>"""),
        ("handoff", "Handoff and build", """<p>With a small team, clear handoff mattered a lot. I put together a design spec that the developers built from directly: typography, icons, spacing, grid and accessibility notes. I used Claude with the Figma connection to pull this from the screens, then checked and added to it as the design grew.</p>
<p>Before release I went through the builds with the developers, so what shipped matched what we designed.</p>"""),
        ("bug", "A small bug, fixed properly", """<p>Near the end, the client sent a video: in the chat animation, the user's message bubble showed up empty on mobile.</p>
<p>I traced it inside the Lottie file. The bubble and its text both started on the exact same frame, and mobile players were skipping the text. I moved the text's fade-in a few frames later, kept its timing the same, and sent the client a before and after comparison. Fixed without redoing the animation.</p>
<p class="quote">Platform differences like this are easy to miss and easy to fix, once you know where to look.</p>"""),
        ("result", "What shipped", ul([
            "The redesigned Encore iOS app is <strong>live on the App Store</strong>.",
            "One booking flow that works for employees booking their own trips and for organizers booking for a group.",
            "A matching desktop dashboard for the same product.",
            "A design spec the developers built from, and builds checked before release.",
            "Accessibility (WCAG) considered across the app and the dashboard.",
        ]) + "<p>The biggest thing I took from Encore: on a small team, exploring options early and talking to the client often saves far more time than it costs.</p>"),
    ]
    return case("encore", "Encore iOS App", "Lead UI/UX Designer", "Encore<br>iOS App", "2025", lead, facts, cover, sections)


def nike():
    lead = """<p>Nike Equipment Builder is a web tool athletes across the NFL, NCAA and MLB use to customize their gear before each season.</p>
<p>This case is about the Athlete View: a mobile-first flow where players pick, personalize and submit their equipment quickly and confidently. I also designed the admin platform behind it.</p>"""
    facts = [("Role", "UI/UX Designer"), ("Client", "Nike (at Enspirit)"), ("Platform", "Mobile-first web + admin"), ("Tested", "With real athletes")]
    cover = f'<div class="cover"><img src="{fr("vhkldQSN9nrW7Dx5FlsJQ0bJmUk.png", 2048)}" alt="Nike Equipment Builder screens on phones"></div>'
    sections = [
        ("problem", "The problem", """<p>The old tool felt clunky and outdated, and it was hard to use on a phone. Too much information was crammed into one place, there was no live preview of the gear, and it didn't feel like Nike. Finishing it took athletes more than 6 minutes.</p>"""),
        ("solution", "The approach", """<p>We started from one question: how do we make this as quick and easy as possible?</p>""" + ul([
            "A step-by-step flow with one action per screen",
            "A live preview of the gear as players change colors, sizes or logos",
            "A mobile-first layout with large visuals and clear buttons",
            "Clean UI that matches Nike's energy without getting in the way",
        ])),
        ("execution", "Execution", """<p>Everything was designed in Figma. The flow goes from player verification to gear selection, customization and a final review. The layout is responsive and the components are modular and reusable, so handoff to developers was quick.</p>
<p>On the admin side, the team manages leagues (NFL, NCAA, MLB), glove types, colors, materials and new releases, which decides what athletes can pick.</p>"""),
        ("result", "Result", """<p>We tested the new flow in sessions with real athletes.</p>""" + ul([
            "Athletes finished in <strong>about 2 minutes</strong>, down from more than 6 with the old flow",
            "A mobile-first flow that works across screen sizes",
            "Reusable Figma components that made developer handoff smooth",
            "An interface that feels like Nike: fast, clear and confident",
        ])),
    ]
    media = '<div class="media">' + "".join(f'<img src="{fr(i, 2048)}" alt="Nike Equipment Builder screens" loading="lazy">' for i in ["AKeSImT6uMhZsQ7736aYToNCNeQ.png", "KfqGJMloWGeod8QvqZkWAbc.png", "yNvnLoQW8dpeY91LiqSqQABMTs.png"]) + "</div>"
    return case("nike", "Nike Equipment Builder", "UI/UX Designer", "Nike Equipment<br>Builder", "2024", lead, facts, cover, sections, media)


def enspirit():
    lead = """<p>I redesigned and built the Enspirit website to better show what the studio does and the quality of its client work.</p>
<p>I did all of it on my own: the design, the branding direction, the CMS setup and the full build in Framer.</p>"""
    facts = [("Role", "UI/UX Designer, Framer developer"), ("Team", "Solo"), ("Platform", "Responsive website"), ("Built with", "Framer + Framer CMS")]
    cover = f'<div class="cover"><img src="{fr("NXMQnVguKUWvgJOgMxNSOBYpO4.png", 2048)}" alt="Enspirit website home page"></div>'
    sections = [
        ("problem", "The problem", """<p>The old website didn't reflect the quality of work Enspirit delivered. The messaging was vague, projects weren't presented in a clear structure, and the site felt disconnected from what the studio could actually do.</p>
<p>The hard part was making it simple without dumbing it down, and building it so new projects could be added easily.</p>"""),
        ("solution", "The approach", ul([
            "Clear service descriptions instead of generic agency language",
            "Project-first case studies with a consistent structure",
            "Strong visual hierarchy to guide people through the content",
            "A CMS so new work can be added without redesigning pages",
        ])),
        ("execution", "Execution", """<p>I designed and built the site at the same time, which kept the design realistic.</p>""" + ul([
            "Modular layouts and reusable components",
            "A small design system for spacing, typography and sections",
            "CMS collections for case studies and project pages",
            "Responsive layouts across all breakpoints",
            "Subtle interactions that support the flow without distracting",
        ])),
        ("result", "What changed", ul([
            "Services and expertise are explained clearly",
            "Case studies follow one structure and scale as work grows",
            "One visual language across every page",
            "New content can be added without design rework",
        ])),
    ]
    media = '<div class="media"><video src="https://framerusercontent.com/assets/DWkIoI9nsbCLVQUUBqniVOQ3gSc.mp4" autoplay muted loop playsinline aria-label="Scrolling through the Enspirit website"></video>' + "".join(
        f'<img src="{fr(i, 2048)}" alt="Enspirit website pages" loading="lazy">' for i in ["mcuLXDFk5HdlQzHuF3vtryAKZ4.png", "MOF4dUlDga1WGYWEsK8LJQJRPs.png", "iv0Xqryh64Xz9pRVQ7nTPEZzeJ8.png"]) + "</div>"
    return case("enspirit-website", "Enspirit Website", "UI/UX Designer, Framer Developer", "Enspirit<br>Website", "2025", lead, facts, cover, sections, media)


def bmi():
    lead = """<p>I redesigned BMI's Royalties Dashboard to help artists and stakeholders understand music performance, earnings and track-level details without feeling overwhelmed by data.</p>
<p>The focus was clarity: dense information that is easy to scan, with a little of the feeling of music in it.</p>"""
    facts = [("Role", "UX and Visual Designer"), ("Client", "BMI (at Enspirit)"), ("Platform", "Web dashboard"), ("System", "MUI + Tonic")]
    cover = f'<div class="cover"><img src="{fr("XMW5xsTWzxnffCweNxI8Re6d08.png", 2048)}" alt="BMI Royalties Dashboard overview"></div>'
    sections = [
        ("problem", "The problem", """<p>The old dashboard had all the right information, but it was heavy and flat. It was hard to see how things were going at a glance or move between tracks.</p>""" + ul([
            "Dense layouts that made insights hard to scan",
            "Little visual hierarchy across the dashboards",
            "Song pages that felt purely functional, not musical",
            "No clear line between overview numbers and deep-dive details",
        ]) + "<p>The challenge was to simplify it without removing depth.</p>"),
        ("solution", "The approach", ul([
            "A clear hierarchy that separates overview metrics from detailed views",
            "A modular layout that reduces how much you have to take in at once",
            "Visual cues that guide people through earnings, trends and song data",
            "A bit of emotion in the UI to fit the music context",
        ])),
        ("execution", "Execution", """<h3>UX</h3>""" + ul([
            "Clear sections for metrics, charts and tables",
            "The same layout patterns across dashboard pages",
            "Fewer unnecessary clicks between levels",
            "Song-level navigation built for quick comparison",
        ]) + """<h3>Visuals</h3>""" + ul([
            "A gradient on the song details page that changes with the song",
            "Color and contrast that highlight the key numbers",
            "Clean typography and spacing that keep dense data readable",
        ])),
        ("result", "What changed", ul([
            "Overview and detail views are clearly separated",
            "Moving from overall performance to a single song takes fewer steps",
            "The dashboard looks and feels like it belongs to music",
            "Dense data stays readable, without losing depth",
        ])),
    ]
    media = '<div class="media"><video src="https://framerusercontent.com/assets/0P76PojgMgnO2Gw4TmzTsiExWg.mp4" autoplay muted loop playsinline aria-label="Using the BMI Royalties Dashboard"></video>' + "".join(
        f'<img src="{fr(i, 2048)}" alt="BMI Royalties Dashboard screens" loading="lazy">' for i in ["Xv2WnMv8q72onUwzJsczHMo6hlA.png", "LGSUKORuv6mDwR8LfnWc5PSEI.png", "7qTb9pPWuz6g7lR7sQKeLCECtY.png"]) + "</div>"
    return case("bmi-royalties-dashboard", "Royalties Dashboard (BMI)", "UX and Visual Designer", "Royalties<br>Dashboard", "2025", lead, facts, cover, sections, media)


def tonic():
    lead = """<p>BMI had its own design system, Tonic. Its developers, on a tight timeline, were already building dashboards with MUI (Material UI).</p>
<p>I created MUI + Tonic: a system that lets developers keep using MUI while the interfaces follow Tonic's look and design principles.</p>"""
    facts = [("Role", "Design Systems Lead, UI/UX"), ("Client", "BMI (at Enspirit)"), ("Tools", "Figma Variables, tokens"), ("Themes", "Light + dark")]
    cover = f'<div class="cover"><img src="{fr("dnG80e6fQuYqkh68dBUYsL25o.png", 2048)}" alt="MUI + Tonic design system"></div>'
    sections = [
        ("problem", "The problem", """<p>Tonic, which I built together with a designer on the client's side, defined BMI's visual language, color logic and design principles. But the developers had already started with MUI's component library, and rebuilding all of Tonic in code wasn't possible in the time we had.</p>""" + ul([
            "Design followed Tonic",
            "Development followed MUI",
            "Both had to work together without friction",
        ])),
        ("solution", "The approach", """<p>Instead of forcing one system over the other, I translated between them.</p>""" + ul([
            "Tonic stayed the source of truth for the look and the brand",
            "MUI stayed the structure and naming developers knew",
            "A new layer connected the two",
        ])),
        ("execution", "Execution", """<h3>Tokens and color</h3><p>Color was the hardest part.</p>""" + ul([
            "Pulled every color out of Tonic",
            "Turned them into semantic color tokens",
            "Mapped those tokens to MUI's palette and naming",
            "Made them work in both light and dark themes",
            "Avoided hard-coded values so the system can grow",
        ]) + """<p>Developers were still using MUI tokens. The UI still looked like Tonic.</p><h3>Components and library</h3>""" + ul([
            "Shared color, spacing and typography tokens",
            "Libraries that follow MUI's component structure",
            "Components that look like Tonic",
            "MUI naming, so developers didn't have to translate",
        ]) + """<h3>Checked in real products</h3><p>I tested the system on the live dashboards to make sure the tokens held up on data-heavy screens and the components worked across layouts, and adjusted it based on what I saw.</p>"""),
        ("result", "Result", ul([
            "Developers kept working with familiar MUI conventions",
            "Tonic's brand stayed intact across the dashboards",
            "No need to rebuild Tonic in the codebase",
            "A system that can be used on future products too",
        ])),
    ]
    media = '<div class="media">' + "".join(f'<img src="{fr(i, 2048)}" alt="MUI + Tonic design system pages" loading="lazy">' for i in ["3ezbOugX4A7zVCapLo3ec9WKf1w.png", "ofAOpSu07wbtPcf1acuWewNa2w.png", "itaX3ywPZ8E0ce1kuEWaRkk9iM.png"]) + "</div>"
    return case("mui-tonic-design-system", "MUI + Tonic Design System", "Design Systems Lead · UI/UX Designer", "MUI + Tonic<br>Design System", "2025", lead, facts, cover, sections, media)


def main():
    pages = {
        "index.html": home(), "work.html": work(), "about.html": about(), "contact.html": contact(),
        "case-studies/encore.html": encore(), "case-studies/nike.html": nike(),
        "case-studies/enspirit-website.html": enspirit(), "case-studies/bmi-royalties-dashboard.html": bmi(),
        "case-studies/mui-tonic-design-system.html": tonic(),
    }
    for rel, text in pages.items():
        f = OUT / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(text)
    ENC.mkdir(parents=True, exist_ok=True)
    missing = [n for n in ENCORE_SHOTS if not any((ENC / f"{n}.{e}").exists() for e in ("png", "jpg", "jpeg", "webp"))]
    print(f"wrote {len(pages)} pages to portfolio/; Encore shots still missing: {len(missing)} ({', '.join(missing)})")


ENCORE_SHOTS = ["cover-1", "cover-2", "cover-3", "booking-1", "booking-2", "booking-3", "trips-1", "trips-2", "trips-3",
                "organizer-1", "organizer-2", "dashboard"]

if __name__ == "__main__":
    main()
