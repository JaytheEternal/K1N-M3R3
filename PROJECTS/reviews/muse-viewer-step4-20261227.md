1. **Lowlands worlds are not rescaled when `N` is changed and the panel is submitted without losing focus** — `gpu/viewer.py`, the `rescale` binding and `params_from_text`/`create`.

   The rescaling is only bound to focus loss:

   > `ents[0].bind("<FocusOut>", rescale)`

   and `params_from_text(..., kind="lowlands")` starts from the unscaled default and then copies the other entry texts verbatim:

   > `p = recipe.lowlands_params() if kind == "lowlands" else base_params(v, kind)`

   > `p = dataclasses.replace(p, N=int(N.replace(",", "")), n0=int(start.replace(",", "")), capacity=room, sun_total=float(sun.replace(",", "")), seed=int(seed.replace(",", "")))`

   Concrete case: open *New world*, choose *Lowlands with bonds* (planet 64: `n0=250`, `capacity=250000`, `sun=1500`), change only the `N` entry to `32`, and press Return. `create` runs without a `FocusOut`, so the created world is `N=32` with the old `n0`, `capacity` and `sun` — not the per-square scaling required by B5 (`lowlands_params(32)` would give `n0=62`, `capacity=62500`, `sun=375`). The menu self-test passes only because it calls `v.rescale()` explicitly before submitting.

   Smallest fix: call `rescale()` at the start of `create` (and/or bind it to `Return` on the `N` entry), before `params_from_text` reads the entries.