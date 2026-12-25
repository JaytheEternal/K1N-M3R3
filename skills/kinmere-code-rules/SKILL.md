---
name: kinmere-code-rules
description: Rules for writing or changing Kinmere simulation code (Python and WGSL in gpu/, the energy ledger, fields, creatures, brains, chemistry, tests). Use it whenever a task touches Kinmere, K1N-M3R3, a .wgsl shader, GlobeParams, GpuGlobe, energy, the ledger, overflow or a replay test.
---

# Kinmere code rules

Kinmere is a world of creatures on the graphics card. Three promises hold after EVERY step:

1. **Energy adds up exactly.** The step's `error` is 0. Not small: 0.
2. **Same start, same run.** Same seed and settings give the same bits, every time.
3. **Off means unchanged.** A new feature that is switched off gives byte-identical results to the code before it. With every GPU-only setting off, the GPU world equals the CPU world bit for bit.

The task text gives names, formulas and allowed files. If it cannot be done without breaking a promise, do not guess: reply `SPEC PROBLEM:` and one line.

## 1. Whole numbers only

- Energy is counted in quanta: 1 energy = 2**20 quanta, stored as `u32`. Positions and speeds: 1 square = 65536.
- No floats in anything a step computes. Floats are allowed once, at setup, to turn a setting into a whole number: `ar16 = round(absorb_r * 65536)`.
- A name ending in `16` is a number times 65536, so 65536 means 1.0. Shares stay at or below 65536; speeds, gains and noise sizes may be larger. A name ending in `_q` is in quanta.
- Multiply first, then shift, in 64 bits: `(u64(e) * u64(PP.wf16)) >> 16u`.
- Every shift or division drops a remainder. Keep the order of operations the task gives: another order gives other bits.

## 2. Energy that adds up

- Move energy, never copy it. What one place gains, another loses, using the SAME rounded number. Compute the amount once, then add it here and subtract it there.
- Never take more than there is: `pay = min(cost, e)`. The ledger counts `pay`, not `cost`.
- When creatures ask for more than a square holds, each gets `request * have / total_requests`, rounded down. The rest stays in the square.
- Energy that leaves the world needs its own total in the step's result AND in the `error` formula. A number that is already inside another total is report-only: do not subtract it twice.
- Never "fix" an error that is not 0 by adjusting a total. Find the place where energy was made or lost.

## 3. No overflow

- `u32` ends at 4294967295 and then wraps to 0 without a message, in WGSL and in numpy.
- Compute in `u64`, check, then store as `u32`. If the value does not fit, set the overflow flag. Do not clamp it silently: a clamp destroys energy.
- An overflow makes the whole run invalid, even if everything else looks right.
- Compare before you subtract unsigned numbers.
- In numpy, sum with `dtype=np.uint64`, then `int(...)`.

The pattern used in the shaders (`fld` holds `atomic<u32>`, `M64` is 4294967295 as `u64`):

```wgsl
let old = atomicAdd(&fld[c * PP.gg + cell], u32(wr));
if (u64(old) + wr > M64) {
    atomicOr(&T.overflow, 1lu);
}
```

## 4. The same run every time

- Random numbers come only from the hash of (slot, step key, stream). Never `random`, `np.random`, the clock, or a counter that depends on thread order.
- Each new use of randomness needs stream numbers nobody uses yet. `gauss(slot, s)` uses TWO streams, `s` and `s + 1`. Search the file for the numbers in use first.
- The result must not depend on which GPU thread runs first. Adding with atomics is safe. Using the old value from `atomicAdd` as a list position is not: use the prefix scan that births use.
- Lists of creatures go in slot order, lowest first. Ties: the first one wins.
- Never read a value that another thread changes in the same pass. Read the old copy, write a new one.

## 5. New features

- A new setting goes in `GlobeParams`, starts at 0 = off, and gets a check of its allowed range.
- New features live on the GPU only. The CPU world in `globe_cpu.py` is the frozen answer key: there, add only the setting, and add it to the check in `CpuGlobe.__init__` that refuses GPU-only settings.
- Uniform structs: the field order and size in WGSL and in the Python that fills them must match exactly. Change both in the same edit.
- Measuring is not changing: a new report column must leave the world bit-identical.

## 6. WGSL traps

| Trap | Do this |
|---|---|
| `u32` to `i64` | Go through `u64`: `i64(u64(x))` |
| 64-bit literals | `5li` for `i64`, `5lu` for `u64` |
| Shift amounts | Always `u32`: `x >> 16u` |
| `/` on negative numbers | WGSL cuts toward zero, Python `//` rounds down. In Python, divide the absolute value, then put the sign back |
| `%` on negative numbers | WGSL gives `-5 % 8 = -5`, Python gives 3. To wrap into 0..n-1 in WGSL: `((x % n) + n) % n` |
| `>>` on negative numbers | Rounds down in both, so it is NOT the same as `/` |
| `return` before a workgroup sum or barrier | Not allowed. Wrap the work in `if (is_alive(i)) { ... }` and let every thread reach the sum |
| More than 65535 workgroups | Use the 2-D dispatch the file already has |
| Bindings | With `layout="auto"` list exactly what the entry point uses. With an explicit layout list every binding |

## 7. Working habits

- Edit ONLY the files the task names. Never touch a file ending in `.TW.py`: it is a frozen test.
- Search for the line first, read only that part, make one small edit per change.
- Keep each file's line endings. Most files in `gpu/` use Windows ones (CRLF).
- Never invent a function. If the task does not show it, search for it. Reuse helpers (`pcg`, `gauss`, `isqrt64`, `renorm16`), never copy them.
- Write above each new part which spec rule it follows, like the code around it does.
- Never weaken or skip a test to make it pass.

## Example: a fair share, checked

```python
def share(requests, have):
    total = sum(requests)
    if total <= have:
        return list(requests)
    return [r * have // total for r in requests]

for requests, have in [([5, 5, 5], 10), ([7, 2], 10), ([0, 0], 10), ([9, 1], 0)]:
    got = share(requests, have)
    left = have - sum(got)
    assert left >= 0 and left + sum(got) == have
    print(got, left)
```

It prints `[3, 3, 3] 1`, `[7, 2] 1`, `[0, 0] 10`, `[0, 0] 0`. In the first line 1 quantum is left over: it stays in the square and is not lost.

## Before you hand over

- Is `error` 0 on every step, and `overflow` false?
- With the feature off, is everything byte-identical to before?
- Do two runs with the same seed give the same bits?
- Is every energy amount computed once and used on both sides?
- Did you run the test the task names and see its OK line? If you could not run it, say so plainly.
