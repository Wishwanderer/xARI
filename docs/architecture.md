# xARI architecture (step 1: every system in the Frame)

Status: **proposed**, waiting for Carnival's input. Last checked against
upstream sources on 2026-12-10.

## What we verified about the Steam Frame

From Valve's Steamworks docs ([Steam Frame](https://partner.steamgames.com/doc/steamhardware/steamframe),
[compatibility](https://partner.steamgames.com/doc/steamhardware/steamframe/compatibility),
[custom engines](https://partner.steamgames.com/doc/steamhardware/steamframe/engines/custom),
[loading builds](https://partner.steamgames.com/doc/steamhardware/steamframe/loadgames),
[debugging](https://partner.steamgames.com/doc/steamhardware/steamframe/debugging)):

- SteamOS (Arch-based Linux) on a Snapdragon 8 Gen 3, Arm64. Vulkan via Mesa.
- SteamVR's own OpenXR runtime runs on the headset. Valve recommends OpenXR
  for custom engines; Godot, Unity and Unreal all have Frame guides.
- Native targets: Linux Arm64 (Steam Linux Runtime 3.0 "sniper") or Android
  APK through Lepton. x86 runs through FEX, Windows through Proton.
- Developer Mode (Settings > System) enables `ssh steamos@frame`, adb and RDP.
  Builds deploy with the SteamOS DevKit Client ("Title Upload").
- The headset runs a full KDE Plasma desktop (Launch a program > Desktop).
- Not documented by Valve: the full OpenXR extension list (quad/cylinder
  layers, passthrough, hand tracking). Community apps show cylinder layers,
  passthrough and camera hand tracking working in practice.

## The key finding: Frametop already does most of step 1

[Frametop](https://github.com/Frametop/frametop) (MIT, ~460 stars, active
daily) runs on the headset and turns its KDE desktop into a multi-screen VR
workspace:

- Remote displays from Windows and Linux hosts (its build of Vibepollo, a
  Sunshine fork, GPL-3.0) or any stock Sunshine/Moonlight host, hardware
  decoded on the headset.
- Virtual displays on the host (up to four per Windows PC), so physical
  monitors can stay off; it can also switch physical monitors off itself.
- Grab, move, resize, curve panels; profiles that remember layouts.
- Shared mouse/keyboard to remote PCs, shared clipboard, Bluetooth mouse as a
  3D pointer, experimental camera hand tracking (with NPU offload), gaze, and
  local voice dictation.

A second project, [framewall](https://github.com/TylerK26/framewall)
(GPL-3.0, new, single-author), does a narrower "one stream, many curved
panels" approach.

Building our own OpenXR compositor client to match this would take months
before we got to the parts of xARI that nobody else is doing.

## Proposed decision

**Adopt Frametop as the headset shell. xARI becomes the layer around it.**

| Concern | Owner |
|---|---|
| Headset panels, decode, placement, profiles | Frametop (upstream) |
| Windows hosts: capture, encode, virtual displays | Frametop's Vibepollo build |
| Linux hosts that Vibepollo doesn't support | stock Sunshine + headless EDID |
| Fleet inventory, readiness checks, host provisioning | **xARI** |
| Desk AprilTag tracking (Pi camera) -> objects in VR | **xARI** (step 3) |
| Personalised hand model | **xARI** (step 3), may feed Frametop |
| LLM + Whisper console on the 5995WX | **xARI** (step 4), shown as a panel |
| Upstream fixes we need | PRs to Frametop |

If Frametop ever stops fitting, panels are just Moonlight streams, so the host
side we set up stays valid for a custom OpenXR client later (Godot 4.6+ or
plain C++/OpenXR/Vulkan on Linux Arm64).

## Per-machine plan

| Machine | GPU / encoder | Streams how | Notes |
|---|---|---|---|
| Primary PC, Win10 IoT LTSC | RX 6700 XT, AMF H.264/HEVC | Frametop Vibepollo, virtual displays | 4x 2160p physical can stay off |
| Server, 5995WX, Win10 | Radeon Pro W6600, AMF | Frametop Vibepollo, virtual displays | Also hosts step-4 LLM |
| Ubuntu media server | check for an encoder | Sunshine (deb) + EDID or dummy plug | Vibepollo Linux needs Arch + KDE |
| Steam Deck | VCN (VAAPI) | Sunshine flatpak in Desktop Mode | SteamOS is read-only; flatpak avoids that |
| TrueNAS | none needed | its web UI in a browser panel on the Frame | don't install streaming on the NAS |
| Raspberry Pi cluster | none needed | SSH terminals / dashboards on the Frame's own KDE | streaming not needed |

Open risks:

1. Vibepollo for Frametop is "tested on an NVIDIA card". Both Windows boxes
   are AMD. 2026-12-10, primary PC: installed cleanly; it picked the
   RX 6700 XT (1002:73df) and found h264_amf and hevc_amf (AV1 is not
   available on RDNA2, as expected). Still to test: virtual displays from the
   Frame, and four streams at once.
2. Windows 10 IoT LTSC: both virtual display drivers (SudoVDA 1.10.9 and the
   Sunshine VDD 1.6.5) installed and loaded on the primary PC.
3. Four or more simultaneous 4K streams: bandwidth and headset decode limits.
   Plan on 1440p virtual displays for secondary machines.

## Sources

- Valve Steamworks Steam Frame docs (linked above)
- [Frametop README](https://github.com/Frametop/frametop),
  [Windows host](https://github.com/Frametop/frametop/blob/main/host/windows/README.md),
  [Linux host](https://github.com/Frametop/frametop/blob/main/host/linux/README.md)
- [framewall](https://github.com/TylerK26/framewall)
