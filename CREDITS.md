# Credits & attribution

## KAT — Keyfob Analysis Toolkit (the project this builds on)

- **Author / owner:** **.kara** — <https://github.com/KaraZajac/KAT>
- **What it is:** a research-grade Rust Sub-GHz key-fob / car / gate RF capture,
  decode and identification toolkit (HackRF, RTL-SDR and Flipper Zero radios;
  `ratatui` terminal UI).
- **License:** BSD-3-Clause (see upstream `LICENSE`).
- **Version packaged here:** v1.32.0.

Everything this repository does is in service of running **KAT** on the
CardputerZero's LCD. The radio handling, protocol decoders, key tables and
analysis are entirely KAT's. If you find this useful, the thanks belong to .kara —
please star and support the upstream repository.

The menu icon `share/images/kat.png` is KAT's own artwork, © .kara, redistributed
here under KAT's BSD-3-Clause license.

## Tamzen bitmap font (`kat-term/Tamzen5x9r.ttf`)

Tamzen is a bitmap font that renders pixel-perfectly at the small sizes the
320×170 panel forces, which is far more legible than a vector font blurred down.

- Tamzen © 2011 Suraj N. Kurapati — <https://github.com/sunaku/tamzen-font>
- Tamsyn (which Tamzen is derived from) © 2010 Scott Fial — <http://www.fial.com/~scott/tamsyn-font/>
- License: a free-font license granting permission to "use, copy, modify, and
  distribute it as you see fit." Full text: [kat-term/FONT-LICENSE-Tamzen.txt](kat-term/FONT-LICENSE-Tamzen.txt).

## This add-on

The CardputerZero integration layer (`bin/run-kat`, `kat-term/kat_term.py`,
installers and docs) is maintained by [stonervpn-design](https://github.com/stonervpn-design),
BSD-3-Clause.
