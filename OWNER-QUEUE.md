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
