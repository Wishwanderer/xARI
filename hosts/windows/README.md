# Windows hosts (primary PC, 5995WX server)

Use Frametop's own host kit rather than a copy of it, so updates come from
upstream. It installs Vibepollo 2.0.3 plus Frametop's build (release
`frametop-2.0.6` as of 2026-12-10), opens the firewall and asks for a Web UI
login the Frame signs in with. Details:
https://github.com/Frametop/frametop/blob/main/host/windows/README.md

Before installing:

1. `python -m xari.doctor local` and note the output.
2. Uninstall any existing Sunshine (same ports).
3. Optional dry look: download the kit and run it with `-Check` first.

Install (needs one admin prompt; not run by xARI automatically):

```powershell
irm https://raw.githubusercontent.com/Frametop/frametop/main/host/windows/get.ps1 | iex
```

Then on the Frame: Frametop Settings > Remote displays > Add computer.

AMD notes: both PCs encode with AMF (H.264/HEVC). Frametop's kit says it is
tested on NVIDIA, so the primary PC is the first test bed. Things to confirm:
virtual display driver loads on Windows 10 IoT LTSC, four virtual displays at
once, and AMF HEVC at 2160p60.

Undo: run the kit with `-Undo`.
