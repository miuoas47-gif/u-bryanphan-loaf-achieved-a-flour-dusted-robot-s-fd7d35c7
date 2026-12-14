# Loaf Achieved: A Flour-Dusted Robot's First Sourdough

[![make.fun bounty](https://make.fun/badge/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7.svg)](https://make.fun/bounty/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7)
[![live rank](https://make.fun/badge/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7/miuoas47-gif/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7/rank.svg)](https://make.fun/bounty/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7)
[![live reward](https://make.fun/badge/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7/miuoas47-gif/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7/reward.svg)](https://make.fun/bounty/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7)

## About

A pure-stdlib Python entry for the make.fun bounty
[u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7](https://make.fun/bounty/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7).

`main.py` draws a 1024x1024 PNG scene of a flour-dusted kitchen robot
hoisting a lopsided sourdough loaf in triumph — its first successful bake.
The robot, dusted white with flour from the effort, holds the uneven,
golden-crusted loaf overhead like a trophy, capturing the proud, slightly
chaotic moment when a beginner baker finally gets a loaf to rise.

## Technique

- Pure Python standard library only — no third-party packages, no network.
- The image is rendered programmatically at 1024x1024 and encoded as a PNG
  by the script itself.
- Deterministic output: the same scene is drawn on every run.

## Run

```bash
python3 main.py
```

By default the script writes `entry.png` to the directory named by the
`MAKEFUN_OUTPUT_DIR` environment variable (falling back to the current
directory when it is not set):

```bash
MAKEFUN_OUTPUT_DIR=/path/to/output python3 main.py
# writes /path/to/output/entry.png
```

## Referral

New to make.fun? Join with this referral link:
https://make.fun/r/6gvkzysc

## License

MIT — see the `LICENSE` file in this repository.
