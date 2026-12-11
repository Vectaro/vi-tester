# Contributing

Thanks for your interest! The V-I tester is an early prototype, so almost any feedback helps. Issues and pull requests can be in English or Ukrainian.

## Ways to help

### Report a board or boardview
The PC software predicts expected curves from the boardview's net names and topology. Net naming differs a lot between vendors (Apple, Quanta, Wistron, Clevo, Compal/LCFC, AMD platforms…). If the board blocks (CPU, RAM, power…) are detected badly on your board, open a **Board / boardview report** issue with the board model, the boardview format and what went wrong. Don't attach boardview files you are not allowed to share.

### Share reference curves
Curves from **known-good boards** are the most valuable data for this project: they make direct comparison possible and are the start of a reference signature database. If you probed a good board, attach the `<board>.good.vitest` file (plain text) to an issue together with the board model and revision.

### Report false alarms
If the report flags something as FAULT or SUSPECT that turns out to be fine, open a **Bug report** with the net name, what the report said, what you measured with a multimeter, and the `.vitest` session file if possible.

### Hardware
Ideas and measurements for a better front end are welcome: a difference amplifier across Rs, an external ADC, a proper PCB, relay drivers. If you build your own tester, photos and measured Rs values help others.

## Pull requests

- Keep changes focused; one topic per PR.
- Firmware: Arduino-ESP32 2.x / 3.x, keep the serial protocol in [`docs/PROTOCOL.md`](docs/PROTOCOL.md) compatible or update the doc in the same PR.
- Docs are in English first; the Ukrainian versions live in `README.uk.md` and `docs/uk/`.

## Safety

The board under test must be unpowered. Never connect the probes to a live circuit.
