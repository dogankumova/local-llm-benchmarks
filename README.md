# local-llm-benchmarks

Benchmarks of local LLM inference engines on home-lab NVIDIA cards, and the small scripts used to make them.

All numbers were measured on my own machines. They are not vendor numbers, and every engine and model changes fast, so check the date on each report.

## Reports

| Date | Report | What it covers |
|---|---|---|
| 2026-12-07 | [Strata + Qwen4-35B-A3B on three home-lab setups](reports/2026-12-07-strata-qwen4-three-rigs.md) | RTX 3090 + 4060 Ti 16 GB, 2x RTX 3060, and an Arm mini PC with an RTX 3060 over OCuLink; 256K vs 512K, YaRN, layer splits, 2 slots, PLE precision; Unsloth Studio for comparison |

## How I score

Quality decides; speed only breaks ties.

- **Hard-10:** 10 harder Python tasks (6 write, 2 fix, 2 predict the output). Temperature 0, 12K max tokens. The answer's code runs against hidden tests.
- **30-task set:** 30 easier tasks of the same kinds (14 write, 10 fix, 6 predict).
- **Decode:** two 1200-token answers at temperature 0, timed on the client.
- **Prefill:** long unique prompts (~4.6K, ~19K, ~79K tokens) with 1 output token.
- **Needle:** three codes hidden at the start, middle and end of a long filler text. 3/3 means the model read all of it.
- **Pictures:** two generated test images with a known invoice total and three shapes.

## Tools

Python 3.10+, standard library only (the vision test also needs Pillow). Every script talks to an OpenAI-compatible `/v1/chat/completions` endpoint.

| Script | Usage |
|---|---|
| `vibe_eval.py` | `python vibe_eval.py --run TAG=URL[=MODEL]` runs the 30-task set; add `VIBE_SET=hard` for hard-10. `--report TAG [TAG ...]` prints a side-by-side table. `--selfcheck` checks that every reference answer passes its own tests. |
| `decode_bench.py` | `python decode_bench.py URL [RUNS]` |
| `prefill_bench.py` | `python prefill_bench.py URL 3000 12000 48000` (sizes are approximate token targets) |
| `needle_bench.py` | `python needle_bench.py URL 85000 195000` (~96K and ~225K tokens) |
| `vision_bench.py` | `python vision_bench.py URL [640x400 1280x800]` |
| `concurrency_bench.py` | `python concurrency_bench.py URL N [MAXTOK]`: N requests at once, per-request and total tok/s |
| `parallel_bench.py` | `python parallel_bench.py URL N [ROUNDS]` |
| `grade_one.py` | `python grade_one.py TASK_ID ANSWER_FILE [--set hard\|std]`: grade one saved answer |

Environment variables (see `tools/bench_http.py`):

- `BENCH_KEY`: API key, sent as a Bearer token. `vibe_eval.py` also reads `VIBE_KEY_<TAG>` per lane.
- `BENCH_MODEL`: model name to send, for servers that check it.
- `VIBE_SET=hard`: use the hard-10 set in `vibe_eval.py` and `grade_one.py`.
- `VIBE_SAMPLING='{"temperature":1.0,"top_p":0.95}'`: override the greedy default in `vibe_eval.py`.

Example:

```sh
cd tools
export BENCH_MODEL=qwen4-35b-a3b-ud-q4_k_xl
VIBE_SET=hard python vibe_eval.py --run myrig=http://localhost:8090/v1/chat/completions=$BENCH_MODEL
python vibe_eval.py --report myrig
```

**Safety:** `vibe_eval.py` runs code written by the model. It runs each answer in a fresh temp folder with `python -I`, no stdin and a 15 s timeout, but that is not a sandbox. Run it in a VM or container if that matters to you.

## License

MIT, see [LICENSE](LICENSE).
