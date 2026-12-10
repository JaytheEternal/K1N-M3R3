# RELEASE IDEAS (forward thinking; read only when release work starts)
Started 12/9 10:00 PM. Owner: "we make better ideas working together". Nothing here is decided until the Owner says so.
Facts marked VERIFY are from memory, not checked yet; check them (cheaply) when the work starts.

## 1. The final product: K1N-M3R3.exe (Owner 12/9: wanted; late stage)
| Option | What it is | Good | Watch out |
|---|---|---|---|
| PyInstaller, one-FOLDER (recommended first try) | Bundles Python + our code + DLLs into a folder with K1N-M3R3.exe | Most common, simple, custom .ico icon | wgpu-py's native DLL + our .wgsl files must be bundled (VERIFY: wgpu-py ships a PyInstaller hook) |
| PyInstaller, one-FILE | Same, packed in one .exe | One file to send | Unpacks to temp at every start (slower); antivirus false alarms more common |
| Nuitka | Compiles Python to C | Faster start, fewer antivirus alarms | Needs a C compiler install (Owner OK first); slower builds |
| Briefcase (BeeWare) | Builds a proper Windows MSI | Real installer in one tool | Less common with wgpu (VERIFY) |
| Inno Setup (free) on top of any of the above | setup.exe: Start-menu entry, desktop icon, uninstaller, custom wizard images | Looks professional, our own branding | One more build step |
OWNER 12/9 10:04 PM: likes the Inno Setup installer idea.
Plan: (a) a small PACKAGING SMOKE TEST milestone well before release (does the exe find the GPU, shaders, fonts?),
(b) PyInstaller one-folder + Inno Setup installer, (c) Nuitka only if antivirus/start-up problems.
Unsigned exe -> Windows SmartScreen "unknown publisher" warning; a code-signing certificate costs money (decide later).
Custom look ("widget"): app icon + installer images are easy. A nicer window than tkinter (e.g. Dear PyGui or Qt) is
a separate, bigger decision -- only if tkinter limits us.
Docket note kept: own GPU driver profile per exe in Adrenalin/NVIDIA/Intel apps is easier for users.

## 2. Team identity on GitHub (Owner 12/9: "really great idea", do it at public release)
GitHub Organization (e.g. "Team-Sylas") owns the repos; run from the Owner's existing account (no second login,
more privacy: team name in front). Moving repos in = big step: do it when a project goes public. "Sylas" commits stay
anonymous (placeholder email) until then; Claude credited via the Co-Authored-By line.
