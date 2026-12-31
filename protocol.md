# Frame analysis

[Home](../README.md) · [Shared VSC](vsc.md) · [Bit counts](bit_counts.csv)

## Wire format inferred from both ECMs

ENG is assigned to the engine side because it also transmits with the original ECM alone. TRC is assigned to the skid side from the connected captures. NEO is a separate pulse signal. The paired inputs were sampled as logic. Their electrical interface and termination remain unknown.

| Property | Observed interpretation |
|---|---|
| Inputs | ENG+ D0, ENG− D1, TRC+ D8, TRC− D9 |
| Sampling | PicoScope 3206 MSO, 1 MS/s per digital stream |
| Character | Idle high on +, low start, nine LSB-first data bits, high stop interval. About 52 µs per bit, consistent with 19,200 baud. Extra idle prevents a unique stop-bit count. |
| Frame | Four characters. Ninth bits 0, 1, 0, 1. Lower bytes A, B, A XOR FF, B XOR FF. |
| Packing | AB = (A shifted left 8) OR B. Slot = AB bits 15–12 for ENG. Bit 0 is B's least significant bit. |
| Cadence | ENG about 1.02 ms per character and 4.09 ms per frame. TRC about 2.05 ms and 8.19 ms. Both repeat in about 32.76 ms. |

Example from S5 buffer 1 at 9,347 µs: `02E 10E 0D1 1F1` gives `2E0E`. The two trailing low bytes complement 2E and 0E. The ninth bit marks alternating positions. Framing alone can admit a two-character phase ambiguity. Check the entire slot order before trusting alignment. The decoder assumes this format, so the accepted words alone cannot prove the protocol. Check the underlying logic files too.

## Interpreting the ECM messages

These are representative steady cycles from C and S5 with the pedal released. The mask column counts only bits fixed and opposite across the larger engine-off comparison. Hex masks refer to AB, excluding its slot nibble.

| Slot | 5VZ | 2UZ | Fixed opposite | Working interpretation and limitations |
|---|---|---|---|---|
| ENG0 | 0200 | 0000 | 0200 | Bits 7–0 follow throttle movement on 2UZ. Strong throttle candidate. Pedal vs commanded or actual blade remains open. Bit 9 differs with setup. |
| ENG1 | 1A00 | 1600 | 0C00 | Low nine bits follow demand and reach 0x160 on the sweep. A demand or target field is plausible. Upper three payload bits differ. |
| ENG2 | 2A00 | 2E0E | 0400 | Low nine bits respond with a lag and settle at different baselines. Possible measured actuator or filtered response. The 5VZ had disconnected inputs. |
| ENG3 | 3000 | 3EFF | 0EFF | Status or unavailable value candidate. 2UZ low byte stays FF, even during running. Bits 11–10 fall together during startup in S3. No confirmed yaw mapping. |
| ENG4 | 4A00 | 4680 | 0C00 | Bit 7 closely tracks zero ENG0 low byte on 2UZ. Possible closed-throttle flag. Bit 9 rises on both ECMs. |
| ENG5 | 5000 | 5000 | 0000 | Bit 2 briefly set at V8 startup. No stable discriminator. |
| ENG6 | 642E | 6000 | 042E | Multiple original-ECM startup flags. Bit 10 rises even on the bare bench. No verified acknowledgement. |
| ENG7 | 7000 | 7000 | 0000 | Speed-related candidate in running S3. Original ECM briefly sends 7020 at power-up. No calibrated RPM conversion. |

Remaining fields without a dynamic observation are unknown. A bit fixed low is not evidence that it is unused. The [96-row table](bit_counts.csv) gives sample counts and states. Counts use individual complete ENG frames in C versus S1, S2, S4 and S5. Exclude the first 1,000,000 µs from first ENG in C, S1 and S2 buffer 1 only. R, bench runs and running S3 are independent checks. Bits 11–9 of ENG1/2/4 read 101/101/101 versus 011/111/011. These could be sensor validity, configuration, or high bits of larger fields.

## Throttle evidence

In S2–S5, ENG4 bit 7 agrees with ENG0 low byte equal to zero in 1,522 of 1,523 cycles. This includes startup and running data. At S5 pedal onset, ENG0 first moves at 2.850804 s, ENG1 at 2.854911 s and ENG2 at 2.891764 s. ENG0 returns to zero at 3.473143 s and ENG2 reaches its initial 2E0E again at 3.645088 s. Slot order contributes to the delays. S4 and S5 both reach the exact same 00B8, 1760, 2F60 combination. The Techstream throttle scale is 0.49 degrees/count. Applying it to ENG0 is a hypothesis because the two clocks are unaligned.

## ENG7 and engine speed

![Comparison of the fitted ENG7 signal against NEO marker frequency](speed.svg)

In [S3](../data/2UZ/S3), try `p = ((AB & 0x0F00) >> 1) | (AB & 0x007F)`. This removes bit 7, which stays clear through observed rollovers. The first startup ramp includes 7075 → 7105, which becomes 117 → 133.

[Fit script](../tools/speed.py) compares the [NEO markers](neo_markers.csv) with interpolated ENG7 at actual frame times. Each marker interval spans 24 threshold transitions between successive 165–240 µs low-pulse markers at a 5 V threshold. Its reciprocal in Hz times 60 is rpm if there is one marker per revolution. The 210 interior intervals in buffer 2 give Pearson r = 0.945 at zero lag and 0.9997 when ENG7 is sampled 93 ms later. The exploratory fit is marker rate × 60 ≈ 6.131p + 68.83, median absolute residual 12.9. See [residuals](eng7_fit.csv).

The delay was selected on these same two blips over 0–200 ms in 1 ms increments. This is an in-sample association. Buffer 1 contains a startup transient where the relationship breaks down. At zero the fitted intercept also fails. Filtered engine speed, another speed-dependent quantity and a different packing remain possible. An independent synchronized RPM reference would distinguish these.
