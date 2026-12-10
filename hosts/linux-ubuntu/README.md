# Ubuntu media server

Frametop's Vibepollo Linux build needs Arch/CachyOS with KDE Plasma 6, so
Ubuntu uses stock Sunshine, which Frametop accepts by PIN pairing
(Remote displays > Add computer > Pair with a PIN instead).

Two choices, pick one:

- **No stream (recommended to start):** manage it from the Frame's own KDE
  desktop with an SSH terminal and the media app's web UI. Zero install.
- **Full desktop stream:** Sunshine .deb from
  https://github.com/LizardByte/Sunshine/releases, KMS capture, and a display
  to capture. Without a monitor, use a dummy HDMI plug or a kernel EDID
  override (`drm.edid_firmware=` plus `video=<connector>:e`). Needs a hardware
  encoder (VAAPI/NVENC/QSV); check with `vainfo`.
