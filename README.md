# xARI

A personal AR workspace on the Valve Steam Frame: every machine on the desk as
a movable panel in the headset, a desk tracked with AprilTags, a personalised
hand model, and a voice LLM console running on the home server.

The headset shell is [Frametop](https://github.com/Frametop/frametop). xARI is
the layer around it: fleet inventory and host setup, desk tracking, hand data,
and the LLM console. See [docs/architecture.md](docs/architecture.md) for why.

## Roadmap

1. **Every system in the Frame** (in progress): hosts stream with Frametop's
   Vibepollo build or Sunshine, physical monitors off. `xari doctor` checks
   readiness.
2. Window organisation, shared keyboard and mouse following the focused panel.
3. AprilTag desk tracking from an overhead Pi camera; personalised hand model.
4. Voice LLM console (llama.cpp + Whisper) on the 5995WX, docked as a panel.

## xari doctor

Read-only checks, Python 3.11+ with no dependencies:

```
python -m xari.doctor local                  # this PC: GPU, monitors, streamer
python -m xari.doctor scan 192.168.1.0/24    # find Sunshine-family hosts
cp inventory/hosts.example.toml inventory/hosts.toml   # then fill in addresses
python -m xari.doctor check                  # every host, OK or what's missing
python -m unittest discover -s tests
```

`inventory/hosts.toml` is git-ignored: this repo is public, so real addresses
stay local.

## Host setup

- [Windows hosts](hosts/windows/README.md)
- [Ubuntu media server](hosts/linux-ubuntu/README.md)
- [Steam Deck](hosts/steamdeck/README.md)
