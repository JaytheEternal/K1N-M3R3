# 000 ToS Check

VERDICT: OK

## Terms Read (Date & Version)
- **Checked on:** 2026-12-18 (EST)
- **Google Antigravity Additional Terms of Service** (`https://antigravity.google/terms?hl=en`): no effective date or version number is printed on the page (sections 1-9 read in full).
- **Google Terms of Service ("Universal Terms")** (`https://policies.google.com/terms?hl=en`, linked from Antigravity Terms Section 1a): **Effective July 30, 2026** (Country version: United States).
- **Generative AI Prohibited Use Policy** (`https://policies.google.com/terms/generative-ai/use-policy?hl=en`, linked from Universal Terms under "Respect others"): **Last Modified: December 17, 2024** (page notes a preview update scheduled for January 5, 2027).

## Check Against Setup

1. **Official Antigravity app on Owner's private code on his own PC** — ALLOWED
   - **Clause:** Google Antigravity Terms, Section 6 (and Section 4 on user authorization/supervision):
   - > "However, running the unmodified Antigravity harness through its supported interfaces—such as wrapping it with a third-party user interface (e.g., via agent client protocol), calling it as a tool or subagent from another harness, using the Antigravity CLI in headless mode, or configuring it through supported customization and extension mechanisms (such as custom agents, MCP servers, skills, rules, hooks, plugins, or supported prompt extensions)—is permitted."

2. **Buddy system via `inbox\` / `outbox\` files (no cross-prompting, no tool calling the other, Owner points AGY to inbox)** — ALLOWED
   - **Clause:** Google Antigravity Terms, Section 6:
   - > "Do not abuse, harm, interfere with, or disrupt the Service."
   - Under Section 6(b) and 6, even calling the unmodified harness from another harness via supported interfaces is permitted, while manual file handoffs inside the official app do not modify, bypass, or proxy the runtime at all.

3. **No use of Antigravity's login, OAuth tokens, or entitlements, and no external software calling Antigravity** — ALLOWED (avoids the primary restrictions)
   - **Clause:** Google Antigravity Terms, Section 6(a)-(c):
   - > "This includes, but is not limited to: (a) using entitlements or credentials (such as OAuth tokens) provided by the Antigravity service directly within third-party software, tools, or services outside the official Antigravity runtime; (b) modifying or bypassing the Antigravity runtime, or repurposing the Antigravity harness to act as a raw model proxy for an external agent loop or inference backend; or (c) sharing, pooling, or reselling individual entitlements across multiple users."
   - **Google Account isolation (Owner's email tied to Anthropic):** Google Antigravity Terms, Section 6:
   - > "This will have no impact on your broader Google account."
   - (Note: Under Universal Terms "Suspending or terminating your access to Google services", material or repeated breaches of the Universal Terms themselves can still affect a Google Account, so keeping clear of Universal Terms abuse rules remains essential.)

4. **Local file watcher script (no Google service calls) and pushing to Owner's private GitHub repo** — ALLOWED
   - **Clause:** Google Antigravity Terms, Section 4(c):
   - > "You are solely responsible for: (a) the actions and tasks performed by an AI Agent; (b) determining whether the use an AI Agent is fit for its use case; (c) authorizing an AI Agent's access and connection to data, applications, and systems; and (d) exercising judgment and supervision when and if an AI Agent is used in production environments to avoid any potential harm the AI Agent may cause."
   - A local filesystem-only polling watcher makes no calls to Google services and therefore does not trigger Universal Terms "Don't abuse our services" restrictions on automated access to Google services.

5. **Owner has opted out of AGY model training (12/18)** — ALLOWED (with operational/safety caveats)
   - **Clause:** Google Antigravity Terms, Section 5:
   - > "If you don't want your Interactions used in this way, navigate to settings to change your preference on how such data is used."
   - **Important limitation in Section 5:** Even with telemetry/training off, Google still uses data to provide the service, process feedback, and help keep Antigravity safe; furthermore, certain third-party models (e.g., Anthropic models in consumer Antigravity) require telemetry enabled and have a 30-day safety retention period (staying on Google's Gemini models avoids this).

## Potential Risks in README or Planned Work & How to Avoid Them

- **Training local models on AGY outputs (Universal Terms, "Don't abuse our services"):** Universal Terms prohibit *"using AI-generated content from our services to develop machine learning models or related AI technology."* Kinmere is an artificial-life simulation (not ML training), and the README notes separate local fine-tuning projects exist on this PC.
  - *Avoidance:* Never include AGY-generated code, notes, or transcripts in any fine-tuning or model-training dataset (e.g., Unsloth fine-tune work).
- **Confidential data or secrets (Antigravity Terms, Section 5):** Section 5 warns not to submit confidential data you would not want a reviewer to see, and safety/service-delivery processing still applies when training is opted out.
  - *Avoidance:* Follow README Section 3 (never read or write `.env`, keys, tokens, or personal data), keep training/telemetry opted out in AGY settings, and keep AGY on first-party Gemini models rather than third-party models that require telemetry and bind Anthropic Commercial Terms (Section 8).
- **Automated loops or credential reuse around the watcher/app (Antigravity Terms, Section 6):** Any wrapper that extracts AGY OAuth tokens, bypasses the runtime, or turns AGY into an external proxy violates Section 6(a)-(b).
  - *Avoidance:* Keep `tools/agy/` strictly a passive local file watcher over `PROJECTS\agy\inbox\*.md` with zero Google service calls and zero interaction with AGY auth/runtime files.
- **Unreviewed changes / provenance (Antigravity Terms, Section 4; Generative AI Prohibited Use Policy):**
  - *Avoidance:* Push only to `agy/*` branches for Claude/Owner review (never `main`), never alter simulation science without an explicit brief, and always include the `Co-Authored-By: Gemini (Antigravity) <agy@teamsylas.local>` trailer (README Section 7).
