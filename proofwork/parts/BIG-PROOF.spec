THE SPEC (what the code must do after the change):
- A creature brain has I = 64 sense slots, H memory neurons, O = 8 outputs; weights are i8 packed 4 per u32 word.
  brain.layout(H) gives the word layout: BW = 16*H + (H/4)*H + (H/4)*8 + H + 8 words per brain, and
  numbers = 64*H + H*H + 8*H + H + 8. Valid H: a multiple of 4 from 4 to 128 (was 4 to 64). Any other H:
  layout raises AssertionError.
- GPU (GpuBrains) == CPU answer key (CpuBrains) BIT FOR BIT for every valid H, in every call: think outputs, and the
  whole state (weights W and memories HS) after randomize, think and copy_mutate. Sizes up to 64 are unchanged.
- The GPU brain table lives in at most 4 buffers of per slots each (per given, or 0 = as many as fit 2 GiB):
  if capacity needs more than 4 buffers, GpuBrains(...) raises AssertionError.
- In the world (globe_gpu.GpuGlobe vs globe_cpu.CpuGlobe, brains=1) the GPU world stays equal to the CPU world bit
  for bit at the new sizes too.
