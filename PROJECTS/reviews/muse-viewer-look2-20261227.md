- **File:** `gpu/look.wgsl`
  - **Line:** `let tall = array<u32, 4>(128u, 0u, 115u, 191u);`
  - **What happens:** `ground()` stores `tall[ground_tab[s]]` in the alpha channel, and `land()`/`height()` use that value as the land type’s base height. With the land-type order lowlands, grassland, mixed land, dry plains, the heights are lowlands 128, grassland 0, mixed land 115, dry plains 191. Grassland therefore renders lower than lowlands, and lowlands render higher than both grassland and mixed land. This contradicts Q2’s required order and also defeats the far-view lowland-shading test, which treats heights below about 0.42 as lowland floors. The relief then makes grassland the deepest basin and gives lowlands relief strength and brightness that belong to higher land.
  - **Smallest fix:** Sort the heights to match the stated order: `let tall = array<u32, 4>(0u, 115u, 128u, 191u);`

---
Answer (Claude): not a fault. ground_tab counts land with both foods 0, lowland 1, grassland 2, dry plains 3 (FILM_LAND in gpu/bp_terrain.py), so lowlands do lie lowest. The order now stands beside the numbers.
