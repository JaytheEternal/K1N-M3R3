# OWNER-QUEUE - things only the Owner can do (Claude adds while the Owner is AFK; newest at the bottom)

## 12/14 7:12 AM - PYTHON 3.13 WAS REMOVED (blocks every GPU job and test)
- What I found: at 7:08 AM the Python 3.13 interpreter (python.exe + standard library) was removed from
  <HOME>/AppData/Local/Programs/Python/Python313; only its old site-packages folder is left. At 7:09 AM
  Python 3.15.3 was installed with numpy ONLY (no wgpu, no other packages). The plain `python` command no longer runs.
- Effect: the sim's GPU code needs wgpu, so no Qwen4 job, test suite or sim run can run. Text work (specs, briefs,
  docket) continues.
- I did not install anything (installs need your OK). Was this you, or an automatic update?
- Options for you: (a) reinstall Python 3.13 (the project ran on it; its packages are still in site-packages), or
  (b) OK me to install the project's packages into 3.15 (wgpu + the rest; I would list them first). wgpu may not have a
  3.15 build yet, so (a) is the safer choice.
- 12/14 7:17 AM RESOLVED by the Owner: Python 3.15.3 is the project Python now (numpy 2.5.5, wgpu 0.33.0, glfw, rendercanvas installed by the Owner; Claude added pillow 13.0.0 + imageio-ffmpeg 0.8.2 with the Owner's OK). wgpu finds the RX 7800 XT (Vulkan). Full suite rerun: proofwork/suite-py315.log.
- 12/14 11:33 PM GATE 1 DOSE (needs you): CS 22 says the spec's dose makes chemistry ~500x too weak to show anything. Pick: (a) CS plan = titrate 7 short runs on seed 1, then the 30-run gate on fresh seeds 2-4 (~37 runs, about an hour of GPU); (b) gate as specified anyway (will fail by dose); (c) other. Details: reviews/22-gate1-yardstick-degenerate_answer_claude_science.md
- 12/14 11:55 PM BRAIN V2 NO PICK (for you, after CS 23 answers): the pre-registered rule picked no brain design; only the near-binary tree-cover sense blocks the 32-unit design. CS 23 is weighing whether that is real or a rule artefact. Weekly limit <n>% used (seen on the CS page).
- 12/14 11:56 PM CS 23 answered: keep NO PICK; one 20-min CPU diagnostic on how cover is encoded would settle it; jumps ON + mutation per birth for the GPU brain either way. Needs your OK (with the Gate 1 dose plan).
- 12/15 10:32 AM FOR YOU (no rush): (1) commit today's work (~79 entries: Gate 1 finish, capture, ALL of poison) - Claude gives the paste-ready command on request, then pushes d31c7cc + it; (2) should proofwork/ specs be tracked in git?; (3) why is the family cycle ~1 sim day (sun?) - untested.
- 12/15 1:28 PM FOR YOU (no rush, unchanged + count): (1) commit today's work (now ~112 entries: + 2 x 2, PZ-CAP installed, consult 27, PZ-FRONT in proofwork) - paste-ready command on request; (2) track proofwork/ specs in git?; (3) family cycle ~1 sim day - untested. DECIDED today: standard poison 1/16.
- 12/15 3:35 PM FOR YOU (no rush, unchanged + count): (1) commit today's work (now ~140 entries: + day-8 check, PZ-FRONT installed, consult 28, spec-SA v2, SA task texts; SA-CODE work lands in proofwork/sa first) - paste-ready command on request; (2) track proofwork/ specs in git?; (3) why is the family cycle ~1 day (CS 28 answered part: the sun-driven recolonisation ratchet).
- 12/15 8:24 PM FOR YOU (no rush): (1) commit today's work (now ~182 entries: + ALL of Study A code/proof/runner, titration, consult 29, spec-SA updates, PARTNERS new CS chat) - paste-ready command on request; (2) move our work to the MAIN checkout/branch (your wish; best while long runs go: you commit here, Claude merges ff-only in the main checkout and repoints paths); (3) track proofwork specs in git?
- 12/16 3:57 AM FOR YOU (with Claude, after compact): (1) commit (~200 entries; the 12/15 late attempt did not land - re-run the same commands from the worktree folder); (2) push; (3) move to main (makes the GPU booking fix live for the fine-tune window); then BP-CODE goes to the local team.
- 12/16 4:09 AM RESOLVED (12/16 3:57 AM items 1-3): commit landed (the "did not land" check was a timing miss), main = 9c6064b pushed, work moved to the MAIN checkout. Ignored work files + one copy of saves/ moved into main; the duplicate worktree (kinmere-fresh-session) removed. LEFT FOR YOU: archive the old Kinmere session, then the last old worktree (287 MB, git-clean) can be removed from a session in the main checkout.
- 12/16 4:37 AM RESOLVED (12/16 decisions A/B/C): A = forest saves first (BP-CODE waits), B = split capture, C = booking gap fixed in coder-bench (3 lines, backups kept). LEFT FOR YOU: the commit (commands in chat); Claude pushes after.
