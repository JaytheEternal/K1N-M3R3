# spec MODELSPEED: what each model load did, read from the server logs

`model_speed.py` reads the server logs of our model program and prints one line per load of a model: settings, room on
the graphics card, and speed at the start, at the end and on average. It only reads. It never writes or deletes a file.
Python standard library only.

## The log
One JSON object per line. Lines that are not a JSON object, or have no text under "event", are skipped. Real examples
(the long one is shortened):

    {"timestamp": "2026-12-27T15:13:49.10Z", "event": "GGUF size: 12.7 GB, est. KV cache: 1.6 GB, context: 73472, GPUs free: [(1, 16222)], selected: [1], --fit: off"}
    {"timestamp": "2026-12-27T15:13:50.20Z", "event": "Windows GPU commit pre-check: about 15007 MiB on the GPU, 0 MiB private host, 43656 MiB commit headroom, page file not read"}
    {"timestamp": "2026-12-27T15:13:50.90Z", "event": "Starting llama-server: C:\\x\\llama-server.exe -m D:\\models\\Big-Q3-00001-of-00002.gguf --port 63061 --parallel 4 -c 73472 --cache-type-k q8_0 --spec-type ngram-mod"}
    {"timestamp": "2026-12-27T15:14:40.00Z", "event": "engine_stats", "gen_tok_s": 60.9, "prompt_tok_s": 0.0, "running": 1, "waiting": 0, "decode_calls_s": 53.8}
    {"timestamp": "2026-12-27T15:25:23.00Z", "event": "Unloaded GGUF model: D:\\models"}

## S1 Loads
- A load begins at an event that starts with "Starting llama-server". It ends at the next such event, at an event that
  starts with "Unloaded GGUF model", or at the end of the file. A load never goes on in the next file.
- The newest "GGUF size:" line and the newest pre-check line since the start before belong to the load that starts next.
  Each is used once: a load without its own line gets None, never the value of an older load.
- A "GGUF size:" line can come without "GPUs free". Then it does not count and does not replace an earlier one.

## S2 One dict per load, with exactly these keys
- `start`: the timestamp text of the start event. `end`: the timestamp text of the last counted sample (S3), else None.
- `file`: the name after `-m`, without folder, without ".gguf" and without an ending like "-00001-of-00002". The path may
  hold spaces and both kinds of slashes.
- `context` (int, from `-c`), `kv` (from `--cache-type-k`), `spec` (from `--spec-type`), `slots` (int, from `--parallel`).
  Missing on the line: None.
- `free_mib`: the free number of the SELECTED card; with more than one selected, their sum. `gpu_mib` and `host_mib`: from
  the pre-check line. `left_mib`: free_mib - gpu_mib, None when one of them is None.
- `samples`, `tokens`, `avg`, `first`, `last`, `step_first_ms`, `step_last_ms`: S3.

## S3 Speed
- Each engine_stats line covers 10 seconds. It is a counted sample when "gen_tok_s" is a number above 0.
- `samples`: how many. `tokens`: the sum of gen_tok_s * 10, rounded to a whole number.
- `avg`: the mean of gen_tok_s over all counted samples. `first` and `last`: the mean over the first 6 and the last 6
  counted samples; with fewer than 6, over all of them. Rounded to 1 decimal.
- `step_first_ms` and `step_last_ms`: 1000 / the mean of "decode_calls_s" over the same first 6 and last 6 samples, leaving
  out samples where it is missing or not above 0. Rounded to 1 decimal. None when no sample is left.
- No counted samples: samples 0, tokens 0, the other five None.
- true and false are not numbers.

## S4 Functions
- `read_loads(lines)`: takes any iterable of text lines (also a generator, read once), returns the list of dicts in order.
- `log_files(path)`: a file gives [path]; a folder gives its files named server-*.log, sorted by name, not from subfolders.
- `table(rows)`: one heading line, then one line per row, columns lined up, None shown as "-". Returns text without a
  newline at the end. Column names are the keys of S2 in the order: start end file context kv spec slots free_mib gpu_mib
  host_mib left_mib samples tokens avg first last step_first_ms step_last_ms.
- `main(argv)`: `model_speed.py <file or folder> [--model TEXT] [--last N]`. --model keeps the loads whose file name holds TEXT,
  upper and lower case alike. --last keeps the newest N after that (N at least 1). Prints the table and returns 0. No
  loads left: prints "NO LOADS" and returns 1. Path not there: prints "NO SUCH PATH <path>" and returns 2.
- Files are read as UTF-8, bad bytes replaced, line by line: a log can be hundreds of MB, so never the whole file at once.
