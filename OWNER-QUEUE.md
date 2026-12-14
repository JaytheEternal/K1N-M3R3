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
