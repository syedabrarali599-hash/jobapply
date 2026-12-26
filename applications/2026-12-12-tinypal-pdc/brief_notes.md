# TinyPal Kids paywall: working notes for Abrar

Brief from Cherish Mundhra, 2026-12-15. Submit by about **Dec 18-20** (3-5 days).
She said the focus is **product thinking**: how you approach it, the decisions, and why. UI matters, but less.
These are notes to think with, not the submission. The design and write-up must be yours.

## 1. What they asked

- Design **one screen**: the paywall that opens when a parent taps **More** on "Jiyu's bedtime partner".
- Optional: ideas for how to introduce TinyPal Kids to new parents (you may rethink the flow).

## 2. What TinyPal Kids is (from the attachments)

- An add-on to the TinyPal parent app, for the child.
- **Debates:** short, playful reflections on the parent's concern, hosted by **Tinu** (purple fish with glasses,
  underwater world). Example concern "being respectful": *Shout It Out vs Stay Calm*, *Interrupt vs Wait Your Turn*.
  Two kid characters on podiums, the topic arrives as a message in a bottle.
- **Bedtime stories** in the same session, built around the concern and the child's own life.
- The onboarding asks the child's name, gender and birth date (then 3 more steps we couldn't see).

## 3. Where the screen sits (the moment matters most)

The screen before it is a **plan builder at checkout**:
- Headline "Calmer bedtimes for Jiyu, in 5 small wins."
- Plan already chosen: **TinyPal Family Annual, $1.54/wk ($79.99/yr)**.
- "Jiyu's team, who else should help?": Tinu for Jiyu (in plan) · Tinu on WhatsApp +$0.77/wk ·
  A child specialist +$9.23/wk · **Jiyu's bedtime partner +$1.35/wk ($69.99/yr)** with More > and Get.
- Bottom: Today $79.99, "Continue with Annual · $79.99".

So the parent has **already decided to pay**. They tapped More out of curiosity. That changes the job:

> The screen isn't there to convince someone to pay for the first time. It answers "is this worth
> adding for Jiyu?" in a few seconds, **without putting the main $79.99 purchase at risk**.

Points worth saying in the write-up:
- The add-on almost **doubles the bill** ($79.99 to $149.98 a year). That's a big ask at the last step.
  The screen has to earn it, and has to make "Not now" painless.
- The parent is buying, but the **child** is the user. The parent will worry about screen time, safety and
  whether it fits the child's age, and wonder "will my kid actually use this?".
- The parent already told the app the concern. Reuse it: speak about Jiyu and that concern, not features.

## 4. Questions to think through (good material for the write-up)

1. What does the parent need to believe to add it? (It will help with *my* concern · Jiyu will enjoy it ·
   it's safe and calm before sleep · it's fair value and easy to cancel.)
2. What's the fastest proof? **Showing a sample made for Jiyu** beats any list of features.
3. What could go wrong? The parent leaves checkout, or feels tricked by the price later.
4. What does the child do, and when? (Parent hands over the phone at bedtime? About how many minutes? Audio or screen?)

## 5. A direction (yours to change)

**Format: a bottom sheet over the plan builder**, not a new page. It keeps the checkout in view and "back"
is one swipe. The main purchase is never more than one tap away.

From top to bottom:
1. **Headline in the parent's words:** "Bedtimes where Jiyu learns to stay calm". Fill in the concern from
   onboarding; fall back to "Bedtime stories made for Jiyu".
2. **A preview made for Jiyu (the hero):** a small card with Tinu: "Tonight: *Jiyu and the Wave That
   Waited Its Turn*" and a ▶ "Hear 30 seconds" button. This is the "show, don't tell" moment.
3. **What a night looks like** (3 small steps, about 10 min): a 2-min debate with Tinu → a 6-min story
   about Jiyu → lights down. It answers "what does my kid actually do".
4. **Reassurance, one line each:** made with child specialists · no ads, no open chat · the screen dims
   for sleep (audio-first) · you see what Jiyu learned.
5. **Honest price:** "+$1.35/wk, billed with your plan ($69.99/yr) · turn off anytime". Show the new total
   right there: "Today: $79.99 → $149.98".
6. **Buttons:** primary "Add to Jiyu's plan · +$1.35/wk"; secondary "Not now" (back to checkout, nothing changes).

Ideas to put forward as **hypotheses to test** (not decisions):
- "First 3 nights free", then the add-on bills. It lowers the risk of a near-doubled bill at the last step.
- Monthly add-on instead of annual-only, since the parent hasn't seen Jiyu use it yet.

## 6. How you'd measure it

- Add-on attach rate from this sheet.
- **Guardrail:** checkout completion must not drop (protect the $79.99 sale).
- Sample play rate on the sheet, and how it relates to adding.
- Nights used in week 1, and add-on cancels in the first 2 weeks (did we oversell?).

## 7. Optional part: introducing TinyPal Kids to new parents

- Right now it's hidden as one of four add-ons in the last step, where the parent is thinking about money.
  But its value is something you have to **experience**, which doesn't fit that moment.
- Option A: during onboarding, right after the concern step, "Want to hear what Tinu would tell Jiyu
  tonight?" plays a 30-second personalised sample. The parent feels it before seeing a price.
- Option B: skip it at checkout, then offer it on night 3-5 inside the app, once the parent trusts TinyPal:
  "Jiyu's first bedtime story is ready", free tonight.
- Option C: a "Family + Kids" plan tier instead of a separate add-on (simpler choice, one price).
- Pick one and say why; mention the others briefly.

## 8. What to send

- **One screen** (Figma, or better for this role: a small clickable HTML prototype, since the job is
  Design + Code and mentions Claude Design), plus the plan-builder screen with your sheet open over it.
- **A short write-up (1 page or a Loom of about 3 min):** the problem as you understood it, who the user is,
  3-4 key decisions with the reason for each, the trade-offs, what you'd test and measure, and the optional idea.
- Say what you assumed (e.g. "I assumed the parent plays it on their phone at bedtime") and ask what you
  don't know. Early-stage founders like that.
- Be open that you used AI tools (they asked for it in the JD); say what you used them for.

## Open questions for Cherish (only if needed)

- Is the add-on only annual, or can it be monthly/trial?
- Does the child use the parent's phone, or a separate device or profile?
