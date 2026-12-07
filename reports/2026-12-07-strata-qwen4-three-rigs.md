# Strata + Qwen4-35B-A3B on consumer NVIDIA cards: three home-lab setups

Status as of 2026-12-07. All numbers were measured on my own machines with my own scripts (described at the end). They are not official Strata numbers.

## Summary

| | Rig A | Rig B | Rig C (retired) |
|---|---|---|---|
| GPUs | RTX 3090 24 GB + RTX 4060 Ti 16 GB | 2x RTX 3060 12 GB | 1x RTX 3060 12 GB (OCuLink) |
| Total VRAM | 40 GB | 24 GB | 12 GB |
| CPU / RAM | Xeon Gold 6136 (12c/24t), 96 GB | Xeon E5-1650 v4 (6c/12t), 64 GB DDR4-2400 quad channel | Minisforum MS-R1, CIX P1 (8x Cortex-A720 + 4x A520), 64 GB LPDDR5-5500 |
| GPU link | x16 + x8 (PCIe slots) | x8 + x16, PCIe 3.0 | **OCuLink, PCIe 4.0 x4** (external card) |
| Model | Qwen4-35B-A3B UD-Q4_K_XL | Qwen4-35B-A3B **abliterated** UD-Q4_K_XL | Qwen4-35B-A3B UD-Q4_K_XL |
| Context | 512K | 256K | 256K (128K tested too) |
| Request slots | 2 | 1 | 1 |
| Strata / engine | 0.2.27 / q4_lite 0.1.74 | 0.2.28 / q4_lite 0.1.75.1 | 0.2.27 / 0.1.74.2 built from source (sm_86, aarch64) |
| Decode, 1 request | **158-164 tok/s** | **100-107 tok/s** | 77-89 tok/s |
| Hard-10 coding set | **10/10** (3 runs) | 8/10, 6/10 (abliterated); 8/10, 7/10 (original) | 9/10, 9/10 (128K), 8/10 (256K) |
| 30-task coding set | 30/30 | – | 30/30 |
| Needle 225K tokens | 3/3 in 44.5 s | – | 3/3 in 237 s |
| Needle 453K tokens | 3/3 in 106 s | (256K limit) | – |
| Pictures (2 tests) | 2/2, 2.5 s (CPU vision) | 2/2 (CPU vision) | 2/2, 8-14 s |

Rig A is the one I use every day. Rig B serves an uncensored build. Rig C was a single-card test and is now switched off.

## Rig A: RTX 3090 + RTX 4060 Ti 16 GB, 512K, 2 slots

- Ubuntu 26.04.1, kernel 7.0, NVIDIA 595.99.02. 3090 at PCIe x16, 4060 Ti at x8. 3090 power limit 350 W, 4060 Ti 165 W.
- systemd service, `LimitMEMLOCK=infinity` (the PLE table is locked in RAM), `OOMScoreAdjust=800`.
- VRAM in use: 3090 ~21.9 GB, 4060 Ti ~12.9 GB. Strata engine RSS ~57 GB.

Engine arguments that matter:

```
--expert-cache auto --prefill 4096 --vram-reserve-mib 512 --kv int8
--max-context 524288 --kv-resident 20480 --vision --layer-split 15 --batch 2
--conversation-cache-mib 21760 --mtp <mtp-rt> --spec 3 --spec-min-p 0.5
```

Config: `"gpu": [1, 0]`, `"layer_split": "15"`, `"parallel": 2`, vision on CPU (8 threads).

### What I tried on this rig (hard-10 decides, speed breaks ties)

| Config | Hard-10 | Decode tok/s | Needle 225K | Needle 453K |
|---|---|---|---|---|
| 256K, auto split | 10/10 x3 | 159-164 | 45 s | – |
| 512K + YaRN, auto split | 9/10 | 167-168 | 90 s | 238 s |
| 512K no YaRN, auto split | 9/10 (H06 fails both runs) | 175-177 | 91 s | 240 s |
| **512K no YaRN, manual split 15 (in use)** | **10/10 x3** | **158-163** | **44.5 s** | **106 s** |
| PLE table in Q8 instead of the default | 7/10 (30-task: 29/30) | – | – | – |

- **Two slots** on the manual split: 1 request 159-163 tok/s, 2 at once 98 + 98 = ~197 tok/s total, still 10/10. On the auto split, 2 at once were only 67 + 67.
- **Pictures:** 2/2 in ~2.5 s with the vision encoder on the CPU.

## Rig B: 2x RTX 3060 12 GB, 256K, 1 slot

- Dell Precision 5810 tower; CPU and RAM moved over from an HP Z440, which could not fit two cards.
- Ubuntu 26.04.1, NVIDIA 620.73.04 open. One card at PCIe x8, one at x16 (both PCIe 3.0). 170 W limit each. No P2P between the cards.
- VRAM in use: ~11.2 GB per card. Engine RSS ~42 GB; system RAM ~42 GB used, ~17 GB free.

Engine arguments:

```
--expert-cache auto --prefill 4096 --vram-reserve-mib 512 --kv int8 --vision
--max-context 262144 --kv-resident 16384 --layer-split auto
--conversation-cache-mib 11776 --mtp <mtp-rt> --spec 3 --spec-min-p 0.5
```

| Test | Result |
|---|---|
| Decode | 99-107 tok/s (rechecked today: 104 / 100) |
| Prefill 4.6K / 19K / 79K tokens | 1699 / 2798 / 3243 tok/s (engine 0.1.75.1) |
| Prefill on engine 0.1.74, same rig | ~1300 / 2050 / 2610 (0.1.75.1 is +20-25%) |
| Hard-10, original Qwen4 | 8/10, 7/10 |
| Hard-10, abliterated Qwen4 | 8/10, 6/10 |
| 2 slots | 1 request 98-109, 2 at once 54 + 54 (no gain), hard-10 8/10, so back to 1 slot |
| `--pool-workers` 5 / 8 / 11 | no difference (experts mostly in VRAM) |

## Rig C: Arm mini PC + one RTX 3060 over OCuLink (retired)

This was the most interesting box and the one with the most lessons: a desktop GPU on an Arm mini PC over a 4-lane cable.

### Hardware

- **Minisforum MS-R1**, CIX P1 SoC, 12 cores: 8x Cortex-A720 (big) + 4x Cortex-A520 (little). Ubuntu 26.04 aarch64.
- **64 GB LPDDR5-5500**, soldered. Linux sees ~60 GB. With full in-band ECC turned on in the BIOS it drops to ~53.6 GB.
- **GPU in an external OCuLink dock, PCIe 4.0 x4.** Strata measured the link at ~5.6 GB/s.
- Cards that went through this box: RTX 2080 Ti 11 GB, two RTX 3060 12 GB, and an RTX 2080 8 GB. The 3060 has since moved to Rig B.

### Arm-specific setup

- **No prebuilt engine.** The Strata feed has no sm_86 aarch64 Qwen4 engine, so I built it from source: `SHAPE=q4_lite ARCHS=86 sh engine/spark/build_engine.sh`. The vision encoder is built the same way. CUDA 13.1; point `CUDACXX` at the CUDA 13 `nvcc` or CMake may pick up an older one.
- **The CPU expert pool is memory-bandwidth bound, not core bound.** Sweep of `--pool-workers` (older Qwen3.8 model, decode tok/s): 4 → 23.0, 5 → 24.6, 6 → 26.1, **7 → 26.0 (default)**, 10 → 21.9, 11 → 25.7. More workers only add little cores and hurt. Setup also assumed a 4 big + 8 little layout; the real layout is 8 big (CPU 0, 1, 6-11) + 4 little (CPU 2-5).

### The OCuLink link matters

- The GPU link first came up as **PCIe 3.0 x4**. After a BIOS memory-configuration change it came up as **PCIe 4.0 x4** (the NVMe went from Gen3 to Gen4 too).
- Same model, same engine, before → after: prefill 3.1K 187 → **363** tok/s, 12.5K 359 → **676**, 52.5K 468 → **853**. Prefill nearly doubled. Decode barely changed.
- Newer engines measure the link at start-up and pick how much of the expert traffic goes over PCIe (`--pcie-frac` auto, 0.10 → 0.35 here). Auto (0.35) beat my fixed 0.10 here.
- With 12 GB VRAM and a 4-lane link, the cold experts in RAM are the bottleneck. That is why decode here (77-89) is well below two 3060s in a tower (100-107).

### Card choice and idle power

- **Same GPU model, very different idle power.** A Gigabyte Aorus RTX 3060 idled at **~49 W** (P8, nothing running) in the dock, and persistence mode did not help. An ASUS RTX 3060 in the same dock idles at **7-8 W**, even with 11.5 GB of the model loaded. ASPM was off in both cases, so the card itself was the cause.
- RTX 2080 Ti (sm_75) worked with an sm_75 build. One RTX 2080 8 GB caused a kernel SError panic in the NVIDIA driver and once did not show up on the bus at all; I called it faulty.

### Stability under memory pressure

- The box had **several kernel panics** over a few weeks. Most of them were in memory-reclaim or page-cache code (kswapd, dentry/inode pruning, list corruption). Several came **5-6 seconds after Strata started reloading ~40 GB of experts** after an idle unload, with RAM nearly full.
- What I tried: link ECC, then full in-band ECC (costs ~4.3 GB, no speed loss), then off again; `memtester` over 52 GB found no errors. The BIOS on this unit matches a version with a public RAM-corruption report for 64 GB MS-R1s ([cixtech/bios#5](https://github.com/cixtech/bios/issues/5)).
- What helped: turning off idle unload (no 40 GB reload bursts), keeping RAM headroom, and running Strata under systemd with `LimitMEMLOCK=infinity` so the PLE table stays locked. During the Qwen4 tests a 5-minute monitor logged no OOM, kswapd, Xid or SError events.
- Lesson: on a soldered-RAM Arm mini PC, leave plenty of free RAM and avoid big reload bursts.

### Qwen4-35B-A3B results (one 3060, ~32% of experts in VRAM, the rest in RAM)

| Config | Hard-10 | Decode | Prefill 4.6K / 19K / 79K | Needle |
|---|---|---|---|---|
| 128K, run by hand | 9/10, 9/10 | 77-78 | 513 / 1022 / 1054 | 96K: 3/3 in 93 s |
| 128K as a service (PLE mlocked) | – | 86-89 | – | – |
| 256K | 8/10 | 86-87 | – | 225K: 3/3 in 237 s |
| 2 slots | 7/10 | 1 request 76-79, 2 at once 59 total | – | – |

30-task set: 30/30. Pictures: 2/2 (CPU vision, 8-14 s; the Arm cores are slower than Rig A's Xeon here). RAM with the service running: ~41-43 GB used, ~16-17 GB free.

### Earlier models on the same box

| Model | GPU | Decode | Prefill (~3K / 12K / 52K) |
|---|---|---|---|
| Qwen3.8-Flash-Next IQ3_XXS (76 GB) | RTX 2080 Ti 11 GB, PCIe 3.0 x4 | 22-25 | ~25-28 on short prompts, ~330-350 on 26K-128K |
| Swift 1.5 IQ3_XXS | RTX 3060, PCIe 4.0 x4 | 38-40 | 534 / 725 / 822 |
| **Qwen4-35B-A3B UD-Q4_K_XL** | RTX 3060, PCIe 4.0 x4 | **77-89** | 513 / 1022 / 1054 (4.6K / 19K / 79K) |

Qwen4 (3B active parameters) doubled decode on the same hardware.

## Same model, other engine: Unsloth Studio (for comparison)

Qwen4-35B-A3B **UD-IQ4_XS** (a smaller quant than the UD-Q4_K_XL above), 451K context, on a different machine.

| Test | Unsloth Studio | Strata Rig A | Strata Rig B |
|---|---|---|---|
| Hard-10 | 7/10, 7/10 (same tokens both runs) | 10/10 | 7-8/10 |
| 30-task set | 30/30 | 30/30 | – |
| Decode | 101-107 | 158-163 | 99-107 |
| Prefill 4.6K / 19K / 79K | 1881 / 1896 / 1365 | – | 1699 / 2798 / 3243 |
| Needle 225K | 3/3, 155 s | 3/3, 44.5 s | – |
| Needle 441K | 3/3, 906 s | 3/3 (453K), 106 s | – |
| Pictures | 2/2, 1.8-2.7 s | 2/2, 2.5 s | 2/2 |

The quant is not the same, so this does not compare the engines alone. Unsloth's prefill slows down as the prompt grows; Strata's speeds up.

## Things I learned the hard way

1. **Qwen4 is natively 1M; YaRN is not needed.** Qwen's `config.json` has `max_position_embeddings` 1048576 and no rope scaling. The Unsloth GGUF metadata says 262144, which prints a warning that can be ignored. At 512K, YaRN cost a hard-10 point and was not faster.
2. **At 512K the auto split hurt quality.** On two cards it picked a split that kept 99.7% of the experts but streamed the KV cache, and failed H06 (sudoku) on every run. A manual split fixed it.
3. **With a manual split the card order is the order of the `gpu` list, and the last card runs the head and MTP.** `"gpu": [0, 1]` with `"layer_split": "15"` gave 15 layers to the 3090 and 25 to the 4060 Ti (86% of experts resident). Swapping to `"25"` put the head on the 4060 Ti and decode dropped to 125-129. The working setup is `"gpu": [1, 0]` (4060 Ti first) with `"15"`: the 4060 Ti runs layers 0-14, the 3090 runs 15-39 plus head and MTP, and 100% of the experts are resident.
4. **Two slots pay off only when nothing is starved.** With 40 GB and a balanced split, the second slot was free (2 at once: ~197 tok/s total). On 12 GB and 2x12 GB cards it ate the expert cache and quality dropped.
5. **Keep the PLE table at its default precision.** Q8 PLE dropped hard-10 from 10/10 to 7/10.
6. **`model_name` must stay the official build name.** A custom name made Strata turn MTP drafting off without saying so (decode 75 instead of 102). Put other names in `aliases`.
7. **Under systemd with `LimitMEMLOCK=infinity` the PLE table is locked in RAM.** When started by hand it is not, and decode was ~10% lower on the 12 GB card.
8. **Abliterated builds cost some coding accuracy.** The same rig scored 8/10 and 6/10 on different days, against 8/10 and 7/10 for the original weights.

## How the numbers were measured

- **Hard-10:** 10 harder Python tasks (6 write, 2 fix, 2 predict the output), temperature 0, 12K max tokens, graded by running the code against hidden tests. This is the score I decide on.
- **30-task set:** easier tasks of the same kinds.
- **Decode:** two 1200-token answers, temperature 0, measured on the client (completion tokens / wall time, so it includes prefill of a short prompt).
- **Prefill:** prompts of ~4.6K, ~19K and ~79K tokens, 1 output token.
- **Needle:** three facts hidden in a long filler document; 3/3 means all three were found.
- **Pictures:** two generated images with a known total and three shapes.
- Everything goes through the OpenAI-compatible `/v1/chat/completions` endpoint of each server.
