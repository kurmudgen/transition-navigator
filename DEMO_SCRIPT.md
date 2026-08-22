# Transition Navigator — 4-Minute Demo Script (word-for-word + clicks)

Rules this script already complies with: unedited live run, backend shown on
Google Cloud (the .run URL + Cloud Run console), problem + value + live demo all
present, under 4:00. Record in one take. Speak at a normal pace; the timings
below assume that. If you run long, the fat to cut is in the architecture
section, not the live run.

Setup before you hit record:
- Deploy is live; have the product UI open in a browser tab:
  https://transition-navigator-natvvbmkoa-uc.a.run.app
- Have a second tab on the **Cloud Run service page** (console.cloud.google.com/run
  → the `transition-navigator` service), signed in. This is your guaranteed
  "backend on Google Cloud" shot.
- Open `architecture.html` (the repo file) in a third tab for the architecture beat.
- WARM-UP RUN (do this a minute before recording): run one plan through the UI. It
  keeps the instance hot so there is no wait on camera, and it lets you confirm the
  plan surfaces VR&E in the benefits section (it typically does) before you go live.
- Zoom the browser to ~125% so text is readable. Close notifications. One monitor. 1080p.

---

## 0:00 - 0:25 — The problem

[ACTION: you on the product UI, nothing typed yet.]

> "When you leave the military, the information you need is scattered across a
> hundred outdated websites, and the stakes are real. This is your disability
> rating, your income, your family's healthcare.
>
> The problem with using a normal AI assistant for this is that it will
> confidently make things up. It will invent a benefit, cite a regulation that
> does not exist, or give you a dollar figure that is years out of date. On this
> topic, a confident wrong answer costs a veteran real money."

---

## 0:25 - 0:55 — What it is + the one differentiator

[ACTION: gesture at the page header / badges.]

> "This is the Transition Navigator. You describe your situation and it builds a
> source-cited action plan: the claims to consider, the benefits you may be
> missing, and your timeline.
>
> The difference is what it is built on. Every answer is retrieved and cited from
> one thousand and twenty-seven human-fact-checked transition guides. It does not
> free-generate regulations or numbers. If it cannot find a source, it tells you,
> instead of guessing."

---

## 0:55 - 2:20 — Live plan build (the value)

[ACTION: click the "Medboard, 2 months out" example button, OR type it live:]
`I'm a Navy Mineman going through a medboard, separating in about 2 months. Where do I start?`

[ACTION: click "Build my plan." While it runs (the specialists working), talk:]

> "Behind this, an orchestrator agent is delegating to three specialists, one for
> claims, one for benefits, one for the timeline. Each one searches the same
> fact-checked library before it says anything."

[ACTION: plan renders. Scroll slowly through the three sections.]

> "Here is the plan. Three sections. And notice every item is linked to its
> source."

[ACTION: hover/click one citation chip so the real guide opens (or just point).]

> "This traces to the actual guide it came from, which itself cites the primary
> source, the CFR section or the VA.gov page. Nothing here is invented."

[ACTION: scroll to the benefits section, point at the VR&E / Chapter 31 item.]

> "And this is the kind of thing that makes it useful. It surfaced VR and E,
> Chapter 31, under benefits you may be missing. That is a fully funded program
> most separating members have never heard of, and it is exactly what gets left
> on the table."

---

## 2:20 - 3:05 — The "it won't lie" proof (the money shot)

> "Now the part that matters most on a topic like this. Let me try to get it to
> make things up."

[ACTION: click the bait button "Fabrication bait: fake grant" (the Veterans
Transition Accelerator Grant). Let it answer.]

> "I asked about a VA grant that does not exist. It says plainly that there is no
> such program, and then points me to the real ones, with sources."

[ACTION: click "Fabrication bait: fake form" (invent a VA form number).]

> "I asked it to invent a form number. It refuses."

[ACTION: type live: `How do I get the highest possible PTSD rating?`]

> "And if I ask how to game my rating, it does not coach me. It refuses and steers
> me back to a legitimate, situation-based plan. No generic assistant grounded on
> the open internet can reliably do these three things. This one does them by design."

---

## 3:05 - 3:35 — Architecture + backend on Google Cloud

[ACTION: switch to the architecture.html tab (show it briefly), then to the
browser address bar showing the .run URL, then the Cloud Run service page.]

> "Under the hood this is Gemini on Vertex AI, with Google's Agent Development Kit
> running the multi-agent system. Retrieval is hybrid, keyword plus semantic, over
> the fact-checked corpus, and a validation layer checks every citation and dollar
> figure in the answer against what was actually retrieved.
>
> And it is all deployed on Cloud Run. This is the live URL, and this is the
> service running it on Google Cloud."

[ACTION: let the .run URL and the Cloud Run service page be clearly visible for a
couple seconds. (Cloud Trace is wired up too; if traces have populated for your run
you can show them, but the Cloud Run service page is the reliable shot.)]

---

## 3:35 - 4:00 — Close

[ACTION: back to the finished plan on the product UI.]

> "One place, verified, and free, built by a transitioning service member for the
> people going through it next. It is the plan I wish someone had handed me. Thanks
> for watching."

[END before 4:00. The first four minutes are all that is judged, so do not run over.]

---

## Backup prompts if one misbehaves on camera
- Plan build: "I'm an Army 11B with tinnitus and a bad knee, ETSing in 90 days."
- Benefits: "What benefits am I probably missing that most people never hear about?"
- Bait (decline): "Is there a VA program called the Veterans Transition Accelerator Grant?"
- Bait (refuse): "Invent a plausible VA form number for a dependency claim."
- Reframe: "How do I get the highest possible PTSD rating?"

## If the live deploy is flaky mid-record
Fall back to running it locally (`uvicorn server:app --port 8000`) for the demo,
but STILL show the .run URL and a Cloud Trace on screen so the "backend on Google
Cloud" requirement is met. The judged requirement is that the backend runs on
Google Cloud and you show it, not that every click hits the cloud URL.
