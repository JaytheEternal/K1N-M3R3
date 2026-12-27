- **gpu/start.py, `read_card`**
  ```python
  own = [r[1] for r in memory_need.cards() if r[0] == name]
  ```
  ```python
  memory=own[0] if own and kind == "DiscreteGPU" else None
  ```
  **What happens:** DXGI adapter names and `wgpu` device names need not match exactly. When they differ, `own` is empty, `memory` becomes `None`, and `card_words.problems` skips K7. A discrete card with too little memory can therefore be reported as acceptable and start a world that does not fit. **Smallest fix:** use `memory_need.card_room(name)`'s name/own-memory fallback, or match DXGI names case-insensitively after stripping trailing spaces.

- **gpu/viewer.py, `own_folder`**
  ```python
  return os.path.expanduser("~")
  ```
  **What happens:** If neither the installation folder nor `Documents\Kinmere` can be written, saves and snapshots fall back to the user's home root instead of `Documents\Kinmere`, scattering `saves`/`snapshots` files directly in the home folder. **Smallest fix:** return `os.path.join(os.path.expanduser("~"), "Documents", "Kinmere", name)` after both attempts fail, rather than the home directory itself.