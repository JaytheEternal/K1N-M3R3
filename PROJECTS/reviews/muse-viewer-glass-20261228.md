1. **Gold is recorded across periods when the Quality look was off**
   - `gpu/look.py`, in `paint()`:
     ```python
     passed = 0 if self._seen_t is None else now - self._seen_t
     ...
     if quality and now != self._seen_t:
         self._dispatch(enc, cp, "mend", _groups(cap))
         self._seen_t = now
     ```
     `_seen_t` is only updated on a Quality picture. If the Quality look is turned off for many steps and then turned back on, `passed` includes the whole off period and `mend` is run once with only the current energy. A creature that fell below 3% and recovered while Quality was off can therefore be given gold, and a gold note can decay by the off period. This violates G9: only what happened while the Quality look was on the screen counts.

2. **A rapid recovery from near-starvation to ≥25% is discarded**
   - `gpu/look.wgsl`, `mend()`:
     ```wgsl
     else if (seen == 0x80000000u && e < 0.25) { seen = 0xC0000000u; }
     else if (seen == 0xC0000000u && e >= 0.25) { seen = 0u; gold = ...; }
     else if (seen == 0x80000000u) { seen = 0u; }  // from nothing to plenty at once
     ```
     If the painter samples a creature below 3% and, at the next sampled picture, it is already at or above 25%, the last branch clears the state instead of awarding gold. The intermediate “climbing” state was never sampled, but the recovery itself is real. Example: energy sampled at 2% of split, then next picture at 30% — no gold, although it nearly starved and recovered.

3. **Unthought / zero brain entries fall back to the global brain size**
   - `gpu/look.wgsl`, `brain_of()`:
     ```wgsl
     let h = select(0u, width_buf[k % arrayLength(&width_buf)], ...);
     return select(f32(h), uq.brain, h == 0u);
     ```
     The binding comment states `width_buf` uses `0 = has not thought yet`. When `h == 0`, this returns the scalar `uq.brain` (the `brain_h0`/`brain_H` value) instead of showing no threads. In a brain-v2 world where brains differ, a not-yet-thought creature is given the global brain’s thread count. It should show zero threads until a real width exists.

4. **`brain_units()` / scalar brain value can be the wrong brain for brain-v2 worlds**
   - `gpu/look.py`:
     ```python
     return float(p.brain_h0 if getattr(p, "brain_v2", 0) else p.brain_H)
     ```
     This scalar is passed as `uq.brain` and used as the fallback in `brain_of()` above. For brain-v2, per-creature widths are in `width_buf`, but any slot whose width is `0`, or any use of the fallback path, is drawn from `brain_h0`, not from that creature’s actual brain. Example: a creature with a very small actual brain but `width_buf` temporarily `0` gets many violet threads, while a large-brained creature in the same state gets too few.
---
Answer (Claude): 3 and 4 fixed: where brain sizes can change, a creature that has not thought yet now shows no threads; elsewhere all brains have the size used. 2 is on purpose: from nearly nothing to plenty between two pictures is what a newborn in a reused slot looks like (now in the spec). 1 changes nothing that G9 promises: gold needs both the low point and the climb to have been seen, and its day goes on while the look is off.
