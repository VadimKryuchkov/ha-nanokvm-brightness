# NanoKVM Desk Brightness — Home Assistant integration

Turns the **1.47″ LCD backlight of the NanoKVM Pro "Desk" SKU** into a real
Home Assistant light: one slider, live state, no YAML.

It talks to a small HTTP bridge that must be installed **on the KVM itself** —
the device has no brightness API of its own. The bridge is part of
[nanokvm-desk-brightness](https://github.com/VadimKryuchkov/nanokvm-desk-brightness)
(`device/nanokvm-brightness.py`, stdlib only, systemd unit included).

```
Home Assistant  ──HTTP :8099──▶  bridge on the KVM  ──sysfs──▶  /sys/class/backlight/backlight/brightness
```

> Desk SKU only. The ATX SKU has an OLED that is switched on/off over I2C and no
> backlight class device — the bridge refuses to start there, and the discovery
> probe fails with `cannot_connect`.

## Requirements

1. NanoKVM Pro **Desk** with SSH enabled, root access.
2. The bridge installed and running on it — follow the
   [device guide](https://github.com/VadimKryuchkov/nanokvm-desk-brightness) or,
   in short:

   ```sh
   scp -r device root@<kvm-ip>:/tmp/nanokvm
   ssh root@<kvm-ip> 'sh /tmp/nanokvm/device/install.sh'
   ssh root@<kvm-ip> 'cat /etc/nanokvm-brightness.token'
   ```

3. Home Assistant 2026.10 or newer.

## Install

### HACS / Marketplace

[![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=VadimKryuchkov&repository=ha-nanokvm-brightness&category=integration)

Add this repository as a custom repository of type **Integration**, install
**NanoKVM Desk Brightness**, restart Home Assistant.

### Manual

Copy `custom_components/nanokvm_brightness` into `<config>/custom_components/`
and restart Home Assistant.

## Configure

**Settings → Devices & services → Add integration → NanoKVM Desk Brightness.**

| Field | Value |
|---|---|
| Host | IP of the KVM, e.g. `192.168.1.50` |
| Port | `8099` (the bridge default) |
| API token | contents of `/etc/nanokvm-brightness.token` on the device |

The token is validated at setup time: a wrong token gives
*"The bridge rejected the token"*, an unreachable device gives
*"Cannot reach the bridge"*, and an address outside the bridge's `ALLOW` list
gives *"outside the bridge's ALLOW list"*. Nothing is saved until the probe
succeeds.

## Entities

| Entity | Type | Notes |
|---|---|---|
| `light.<device>` | light | Brightness 0–255. Off = raw 0 = panel dark, the KVM keeps running. |
| `sensor.<device>_backlight` | sensor | Raw duty cycle, 0–100 %. Handy for graphs and automations. |
| `sensor.<device>_maximum_backlight_level` | sensor (diagnostic, disabled by default) | `max_brightness` of the node, 100 on stock firmware. |

### Why the slider is not linear

The NanoKVM app maps its own slider through a gamma of about 3: what it calls
50 % is raw 13. With **Match the NanoKVM slider** enabled (default in the
options), this integration applies the same curve, so Home Assistant and the
device UI show the same number.

| HA slider | Raw level | NanoKVM app |
|---|---|---|
| 20 % | 1 | 22 % |
| 30 % | 3 | 31 % |
| 50 % | 13 | 50 % |
| 80 % | 51 | 80 % |
| 100 % | 100 | 100 % |

Turn the option off if you want a plain linear mapping.

### Manual changes vs. the on-device schedule

Every write from Home Assistant marks the value as *manual* on the device, and
the on-device schedule (`lcd-brightness.sh auto`) leaves it alone for 60 minutes
before taking over again. Configure that window with `OVERRIDE_MIN` in
`/etc/nanokvm-brightness.env`. If you would rather have the schedule live in
Home Assistant, disable `lcd-brightness.timer` on the device and drive the light
from an automation.

## Options

**Settings → Devices & services → NanoKVM Desk Brightness → Configure**

- **Poll interval** — 5…600 s, default 30.
- **Match the NanoKVM slider (gamma 3)** — see above.

## Example automations

Night dimming driven from Home Assistant instead of the device:

```yaml
alias: KVM screen - night
triggers:
  - trigger: time
    at: "23:00:00"
actions:
  - action: light.turn_on
    target:
      entity_id: light.nanokvm_pro_desk
    data:
      brightness_pct: 30
mode: single
```

Screen off at night, back on in the morning:

```yaml
alias: KVM screen - off
triggers:
  - trigger: time
    at: "00:30:00"
actions:
  - action: light.turn_off
    target:
      entity_id: light.nanokvm_pro_desk
```

## Troubleshooting

| Message | Meaning |
|---|---|
| `Cannot reach the bridge` | `systemctl status nanokvm-brightness.service` on the device; check the port and firewall |
| `The bridge rejected the token` | token mismatch, re-read `/etc/nanokvm-brightness.token` |
| `outside the bridge's ALLOW list` | add your Home Assistant subnet to `ALLOW` in `/etc/nanokvm-brightness.env` and restart the bridge |
| Entity `unavailable` after working | device rebooted or bridge died — the poller retries every interval |

Debug logging:

```yaml
logger:
  logs:
    custom_components.nanokvm_brightness: debug
```

## Notes

- The integration is read/write over plain HTTP inside your LAN. There is no TLS
  on the bridge; keep it on a trusted network, or front it with a reverse proxy
  that terminates TLS and whitelists Home Assistant.
- The connect flow only needs the token once; it is stored in the config entry
  (as any integration secret is).
- `manifest.json` calls this a `local_polling` device integration; the bridge
  answers in a few milliseconds, so a 30 s interval is plenty.

## License

MIT
