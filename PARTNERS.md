# PARTNERS - Claude Science + the Cloud Council (Kinmere only). THE ONE PLACE for these rules (Owner 12/14).
Memory, COMPACT-SUMMARY, TOOLS.md and HANDOFF-DEEP keep POINTERS here. A new rule = one line here, same turn.
Built 12/14 from memory (claude-science-chat-only, research-council, council-report-once), COMPACT sec 2, TOOLS.md,
HANDOFF-DEEP (#science THIRD PARTNER, CS consult 15) and reviews/inbox/README.md. Superseded routes dropped.

## 1. Rules for EVERY outside voice (CS consult 15 + Owner 12/14)
- ADVICE ONLY: the Owner decides. Disagreements go to him in ONE side-by-side table; a 2-1 split is information, look
  hardest at a lone dissent.
- BLIND: send the question + data/design, NOT our answer or the Owner's preference; ask it to argue AGAINST the current
  plan first; our own view only in round 2 if it disagrees. Context (the roadmap) is not an answer and may be sent.
- State the facts a seat would otherwise get wrong (12/14 lessons: writing is mandatory; bonds are our kin route).
- ~1-page, self-contained packets. Its numbers/facts = unverified claims until Claude checks them.
- WHEN: phase gates only = pre-registrations ("how could this fool us?"), "what are we missing?", surprising results
  ("what else explains them?"), big design forks. NOT code review, maths or routine steps (local team + Claude do those).
- Raw answers saved one file per voice, next to any synthesis. Owner decisions -> one HANDOFF-DEEP #science line.

## 2. Claude Science (CS) = standing research partner (Owner 12/13 4:29 AM)
- Use it OFTEN for specs and design, and always while the Owner is away (Owner: "crucial"). WHY (Owner 12/14): when we
  design together we think like engineers; CS thinks like a scientist and keeps us on the question and how best to
  answer it (12/14 example: it caught that my level-row twin fix measured where a creature sits, not how it responds). The only partner that
  costs Claude-plan usage; consults on effort High.
- WHERE (since 12/15 5:55 PM): the NEW chat https://claude.ai/chat/<ID> (Science mode +
  Research mode, Opus High; the Owner set it up), in the BUILT-IN browser pane (seed tab). The old chat 'Kinmere founders
  consult' (<ID>) is DEAD: bound to a deleted computer entry. Selector must show '<HOST-PC>, Connected' (not
  'Desktop' or 'Cloud computer'), or it cannot see D:. A chat stays bound to the computer entry it started on; if that
  entry is deleted, start a new chat (pointer to inbox/README.md + the consult) - CS keeps no memory anyway.
- ASK: write reviews/inbox/NN-topic.md (CS-facing protocol = reviews/inbox/README.md): first line 'Since your last
  answer:' (CS keeps no memory between chats); data paths + neutral questions, our view marked as ours.
- SEND: Claude itself types 'Check the Kinmere inbox: <path>' in that chat (also when the Owner is AFK). Other CS chats
  only with the Owner's scope.
- WAIT: `python -B tools/watch_file.py --consult NN` in the background (watches both checkouts, moves the answer into
  this worktree); never poll the chat page. Answer = reviews/NN-<topic>_answer_claude_science.md. Then move the inbox
  item from OPEN to DONE in the README with a one-line summary.

## 3. Cloud Council = GPT-council + Gemini + DeepSeek (+ CS by inbox) (Owner reinstated 12/14)
- WHEN: CS + GPT-council at decision points; Gemini + DeepSeek too at the biggest forks (chemistry design, brain v2).
  Claude-council (Sonnet) is NOT a voting seat (same family as Claude-Project).
- BROWSER: CLAUDE IN CHROME, in Claude's own tabs (Chrome is Claude's; open it and any tab any time). Sign-in hiccup:
  click Sign in, 1Password fills (Claude never sees or types details), press the site's Sign in. Master password or
  2FA code = the Owner. Computer use on the Claude app's own window is refused by design: never ask again.
- CHATS: GPT-council = 'Workflow Feasibility Review (53)' https://chatgpt.com/c/<ID>
  (ChatGPT 'think' on); Gemini + DeepSeek council chats (DeepSeek 'DeepThink' on). The outside chats are free.
- PACKET: the blind question + attachments EVERY time (Owner 12/14 4:46 AM): the council docket made by
  `python -B tools/council_docket.py <out>` (ONE docket: keep KINMERE-DOCKET.md current first; never maintain a second)
  + specs/IDEA-bonds-eating.md. Upload with Claude in Chrome file_upload. ChatGPT is the one seat with upload limits.
- RETRIEVAL: each site's own Download button (standing OK; .md answers) -> `python -B tools/watch_file.py
  "<HOME>/Downloads/*.md" --new-only --stable 5 --move-to reviews/council/<NN-topic>`.
  (tools/council_relay.py works but the sites block it: kept, not used.)
- SYNTHESIS: GPT-council (paste the other seats' answers, ask for a downloadable .md). If OpenAI limits stop it,
  Claude-Project synthesizes (the Owner trusts no other member with it).
- REPORT ONCE: silent during the meeting (no per-seat reports); ONE combined report at the end = every seat side by
  side + the synthesis + what it changes (Owner 12/14 ~5:05 AM: "I like to read it all at once").
- RECORDS: reviews/council/NN-topic/ = raw answer per seat + synthesis.

## 4. AGY = Google Antigravity (Gemini) coding partner (Owner 12/18, set up by the Projects AGY thread)
- CODE, not advice: takes briefs we write, like the local team; candidate to take over coding jobs from it.
- RULES: PROJECTS/agy/README.md (AGY reads it), FOR-CLAUDE.md (brief format, saving its usage, terms check). MAILBOX (12/26): ../Kinmere-agy/mail/{inbox,outbox}, untracked; write briefs there.
- WHERE: its own worktree ../Kinmere-agy, branches agy/*; never our checkout, never main. It commits but never
  pushes (public repo); its commits show up in the shared .git, we review, merge and push.
- GPU: one job at a time; it books GPU-BOOKING.md and runs PROJECTS/agy/gpu-free.ps1 (FREE/BUSY) first.
- WATCH (our side): `python -B tools/watch_file.py "../Kinmere-agy/mail/outbox/*.done.md" --new-only --timeout 14400`
  in the background (also *.blocked.md); never poll. One review per change still applies to its work.
