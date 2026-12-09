# nk-research-2 results (2026-12-04, qwen3.5-100k, webtool MCP)
Quotes spot-checked against the fetched pages in "DSH OUTPUT nk-research-2.txt".

## Q1 - wgpu (wgpu-py)
- Latest: v0.33.0, released 06-11-2026 (CHANGELOG: https://github.com/pygfx/wgpu-py/blob/main/CHANGELOG.md)
- Python: "Python 3.11 or higher is required. Pypy is supported." (https://wgpu-py.readthedocs.io/en/stable/start.html)
- Windows/AMD: runs on Vulkan, Metal or DX12, backend picked automatically; "On Windows 10+, things should just work." (https://wgpu-py.readthedocs.io/en/stable/backends.html)

## Q2 - features
- WGSL compute: YES. utils.compute_with_buffers takes "The shader as a string of WGSL code" (https://wgpu-py.readthedocs.io/en/stable/utils.html)
- shader-f16: YES, listed as a requestable device feature (utils page).
- Storage buffers > 1 GB: NOT FOUND in docs. (Claude note, not from the run: this is a per-GPU "limit"
  - WebGPU defaults are small (128 MiB per binding), larger must be requested up to what the adapter reports.
  Plan: check adapter.limits on the host GPU in the first host test; design buffers to be split into chunks anyway.)

## Still open
- Q3 Flow-Lenia: blocked (arXiv SSL bug in webtool). Retry via Wikipedia/GitHub or after the webtool fix.
