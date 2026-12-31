# Toyota ENG / TRC communication study

Looking to Document the TRC/ENG bus structure on the Late 90s/early 2000s era Toyota vehicles.  Specifically I am looking at the communication differences between a 2001 4runner 5VZ ecu and a 2003 Sequoia 2UZ ecu but I expect this data will have wider applications for engine swaps.  The goal is to create a microcontroller based module that can allow communication after engine swaps to maintain electronic traction control and e-LSD systems.

This repository gives other researchers the digital captures, decoded messages and assumptions needed to check that comparison. **No individual bit has been confirmed to cause C1203 or C1201.** The 5VZ test used a partial harness with disconnected inputs. Its engine fault status is unknown.

## Start here

| Question | Evidence |
|---|---|
| How do I decode the bus? | [Framing, masks and signal hypotheses](analysis/protocol.md) |
| Which captures are comparable? | [Session guide](data/README.md) and [18-buffer index](data/index.csv) |
| What did the Sequoia ECM send during the clear? | [2UZ S5 frames](data/2UZ/S5/frames.csv) and [cycles](data/2UZ/S5/cycles.csv) |
| What did the original ECM send? | [5VZ C frames](data/5VZ/C/frames.csv) and [cycles](data/5VZ/C/cycles.csv) |
| What did the shared VSC send back? | Filter either frames file to TRC. See [VSC evidence](analysis/vsc.md). |
| What could disprove the interpretations? | [Review questions and contributions](CONTRIBUTING.md) |

![Twelve payload bits for each ENG slot, comparing 5VZ and 2UZ](analysis/bits.svg)

The orange cells are stable differences in these particular engine-off runs. They include several adjacent bits that may belong to one value. Twenty-one were already different before the first complete TRC message in the startup comparison. The remaining bit also changes with the ECM isolated on the bench. [Counts for every bit](analysis/bit_counts.csv) · [Startup timing](analysis/startup_bits.csv)

## Data included

| Connected engine computer | ENG frames | TRC frames | VSC scan samples |
|---|---:|---:|---:|
| [2003 Sequoia 2UZ-FE](data/2UZ) | 12,723 | 6,207 | 65 |
| [2001 4Runner 5VZ-FE](data/5VZ), including 5,496 bench-only ENG frames | 18,664 | 6,470 | 5 |

44,064 validated frames, 3,910 complete ENG cycles and 18 digital buffers. One 4Runner VSC module was used in the connected tests. The donor Sequoia Translate ECU was outside the measured link. All trials were stationary. There is no active traction intervention example.

## Verify locally

Download the repository and run from its root with Python 3.10 or later. The first check uses only the standard library. Run without Python optimization so assertions remain enabled.

```sh
python tools/check.py
python -m pip install numpy scipy
python tools/check.py --logic
python tools/speed.py
python tools/plot.py
```

The full check expands the four digital inputs, repeats the offline decode and compares every word and its start time. It may take a few minutes. The final two commands regenerate the exploratory speed fit and figures. See [data layout](data/README.md) for the original MAT reader. The digital CSVs preserve sampled logic, including invalid pair states. Analog voltage waveforms and proprietary session files are excluded.

## Scope

Independent reverse engineering. The labels ENG0–ENG7 are local names. This dataset describes observed behavior and provides no tested translator, brake calibration or instructions for vehicle control. Review offline. Do not use these hypotheses to suppress faults or command a road vehicle.
