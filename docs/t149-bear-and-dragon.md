# T149 Zangief's bear and Tabasa's dragon

Input T117, output SHA-256 `30324d14e56b36c10e09425bb0d665c13e60580f01a781b8f93f3a8895d5e12a`, 8 MiB. Built like T148.

- Zangief 64: bear in brown with white eyes and a darker snout, Zangief's face in skin colour with red eye and white mouth, hands in skin colour, yellow wristband, red boots. Colours as in the arcade recording except the boots (dark brown there).
- Tabasa 55 and 85: dragon with green scales and red eyes, as requested (purple in the original). Colour 13 changed from f84 to 4a4; it had 86 dots in all captures, which now use colour 2 (e96).

## Checks

All three poses seen in running fights. Torn frames: 0 on all 12 routes. Versus on routes 5 to 11 runs. Select screen equal to T148. 32 patches applied and compared. pytest: 271 passed, 3 failed for the missing font Galmuri11.ttf as before. Not run: real hardware, Mednafen standalone, emucap harness.
