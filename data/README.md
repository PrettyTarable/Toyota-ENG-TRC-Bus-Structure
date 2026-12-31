# Capture directory

[Home](../README.md) · [Buffer index](index.csv) · [Decoder assumptions](../analysis/protocol.md)

KOEO means key on, engine off. Directory names identify the connected engine computer. The vehicle name in an original filename can refer to the chassis. A session plus a one-based buffer identifies a local timeline.

| Session | Arrangement | What was happening |
|---|---|---|
| [S1](2UZ/S1) | Installed 2UZ and 4Runner VSC | Key-on and shutdown |
| [S2](2UZ/S2) | Same | KOEO pedal sweep from startup |
| [S3](2UZ/S3) | Same | Start, idle and two blips despite original filename |
| [S4](2UZ/S4) | Same | KOEO sweep, associated with second KOEO scan sweep |
| [S5](2UZ/S5) | Same | VSC clear with pedal marker, no saved scan row showing one DTC |
| [B1](5VZ/B1) | Isolated 5VZ | Bench startup, analog probe on ENG+ |
| [B2](5VZ/B2) | Isolated 5VZ | Second bench trial, analog probe on NEO |
| [R](5VZ/R) | Original ECM with VSC | NEO disconnected, clear status untested |
| [C](5VZ/C) | Original ECM with VSC | Confirmed VSC clear, engine ECU partially connected, zero rpm |

## What the CSVs contain

* **logic-N.csv** is a lossless run-length representation of D0, D1, D8 and D9 from the four digital MAT inputs at 1 MS/s. Each row holds the state from start_us inclusive through start_us + duration_us exclusive. Repeat the state duration_us times to restore samples. All rows including idle and pair disagreements are retained. Logic states carry no voltage information. The two bench TRC inputs have no connected peer.
* **frames.csv** contains every validated four-character message in capture order within each line and buffer. Sort by buffer and start_us to interleave ENG and TRC. The first and following three timestamps are character starts in µs. The measured words column contains four space-separated hexadecimal values. AB_hex contains two payload bytes and slot_hex the high nibble. Pair check both means independent polarity decodes agreed. Bench ENG uses a combined signal because of noise.
* **cycles.csv** holds complete consecutive ENG slots 0–7. E0_B is the low byte, E1_low9 and E2_low9 are low nine bits, E4_B_bit7 is bit 7 and E7_packed is the experimental packing in the frame map. Partial cycles remain in frames.csv.
* **techstream.csv** under each engine family gives distinct skid data-list samples with relative VM ticks and 23 original bytes. Three cumulative exports had 27, 65 and 70 rows. Identical ticks and bytes were deduplicated. The VM clock and scope have no shared origin. For instance S4 raw throttle 60 matches ENG0 at 2.012608 and 4.632952 s. No unique sample-level match follows. The 5VZ C scan was in the same archive, with unknown alignment.
* **early_single_wire.csv** includes 222 supplementary messages from short single-wire captures, separate from the main totals. A and B are hex. These do not establish differential pair quality. A separate capture with a known ground problem was excluded.
* **index.csv** gives original filenames, modes and variability masks for each buffer. A mask bit is set when that bit took both values. [Startup table](../analysis/startup.csv) keys concatenate session and buffer, e.g. S21 means S2 buffer 1. Never infer elapsed time across files.

Original PicoScope and Techstream containers, analog samples, VIN information and wall-clock metadata from the diagnostic records are excluded. The NEO analysis provides derived intervals only. Some original short filenames contain dates.

## Repeating the extraction

For a trusted 1 MS/s PicoScope MAT file or ZIP in the same layout, install NumPy and SciPy, then use a new output folder.

```sh
python tools/eng_trc_read.py capture.zip -o local-output
```

Use --neo only with a known NEO connection on A using the same scaling. Use --bench only for the isolated setup. The reader assigns temporary labels T1, T2, etc. It smooths over 17 samples, seeks falling edges after at least 300 µs of idle, samples nominal 52 µs cells and validates timing, tags and complements. No recovered word implies successful reception by the physical ECU.
