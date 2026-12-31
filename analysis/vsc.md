# One 4Runner skid-control ECU, two engine computers

[Home](../README.md) · [Frame map](protocol.md) · [Capture index](../data/index.csv)

The vehicle is a 2001 Toyota 4Runner Limited with TRAC/VSC. Its original skid ECU stayed in the truck. Tests connected either the installed 2003 Sequoia 2UZ-FE ECM or the original 5VZ-FE ECM. The loose donor Translate ECU was not in the link. No Sequoia skid ECU was tested.

## TRC, the observed return stream

All 12,677 complete TRC frames in the main set follow the same cyclic sequence, allowing rotation at a buffer boundary. With four positions, each frame starts about 8.19 ms after the prior one.

| Position | Packed AB | Four 9-bit words in hex | Interpretation |
|---|---|---|---|
| 0 | 0000 | 000 100 0FF 1FF | Recurring zero |
| 1 | 231D | 023 11D 0DC 1E2 | Constant nonzero, function unknown |
| 2 | 0000 | 000 100 0FF 1FF | Second zero |
| 3 | 5000 | 050 100 0AF 1FF | Constant nonzero, function unknown |

The phase origin is conventional. The two zero positions cannot be distinguished by value alone. No TRC bit changed at a given position. A default request, a heartbeat and a fixed status can look alike under these conditions. There is no basis for assigning torque values or a fault flag to these words. A valid scope decode also cannot establish how the VSC receiver handled the signal.

## Diagnostic history

| Condition | Skid codes | Raw yaw / zero yaw | Steering | Evidence |
|---|---|---|---|---|
| 2UZ before clear | Two reported as C1201 and C1203 | FF / FF | 83 FF | [65 samples](../data/2UZ/techstream.csv), including three at 1,138–1,143 rpm |
| 2UZ S5 clear | Operator observed C1203 returning immediately while C1201 remained clear | Unknown | Unknown | [Scope only](../data/2UZ/S5). The pedal blip marks initiation approximately. |
| 5VZ C clear | Zero in five VSC readings | 7F / 80 then 80 / 80 | 83 FF | [Five samples](../data/5VZ/techstream.csv). Original engine ECU was never scanned or cleared. |

Techstream applies raw minus 128 to both yaw bytes. FF gives +127°/s, the highest displayable count. Both fields staying at the limit suggests unavailable or inhibited reporting. The sensor connects directly to the VSC. A causal role for C1203 remains unproven because ECM, wiring conditions and DTC state changed together. Steering stayed at the same extreme value. Forty-one 2UZ samples match the five 5VZ samples in all bytes except zero-based offsets 16, 17 and 22. Those offsets are yaw, zero yaw and code count. A count does not identify a code. No sample in the saved scan data has a count of one.

## What the clears narrow down

* **S5, 2UZ.** The 87 cycles starting before 2.84 s and 193 starting after 3.65 s in buffer 1 and all 233 in buffer 2 have identical payloads. ENG0 moves at 2.850804 s and ENG2 settles at 3.645088 s. The scope did not log the diagnostic command. The comparison brackets pedal movement. It cannot timestamp DTC changes.
* **S4 versus S5.** The bitwise variability masks for each run separately and both combined are identical in slot order: 00FF 01FF 01FF 0000 0080 0000 0000 0000. The closed-pedal ENG2 baseline differs within an already varying field. No persistent bit outside these masks separates the sessions.
* **C, 5VZ.** In [startup.csv](startup.csv), C1 and isolated B21 show ENG6 bit 10 rising at 516.037 and 515.930 ms from first ENG. This weakens an acknowledgement hypothesis. In [startup_bits.csv](startup_bits.csv), old means original 5VZ, V8 means 2UZ. Twenty-one of 22 differences appear before the first TRC in both startup comparisons. Receiver interpretation, ECM family and input validity are open questions.
* **C1201.** The partially wired 5VZ may have engine faults of its own. The VSC clear provides no engine-side baseline. ENG4 bit 9 rises at 49.077 ms on C1 and 81.867 ms on S21. General startup status is plausible. Assigning an engine-fault meaning would require independent engine diagnostics.

The highest-value comparison is an unmodified same-generation 5VZ with TRAC, normal inputs and known diagnostic status. This would separate family-specific patterns from disconnected-sensor effects.
