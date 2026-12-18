# sw

Software on the all-sky Raspberry Pi 5: the controller service (owns GPIO and I²C, heartbeat, MQTT) and the
indi-allsky configuration.

## The Pi as found (2026-11-10)

| Item | State |
|---|---|
| Hardware | Raspberry Pi 5 Model B Rev 1.1, 8 GB, NVMe root (234 GB, 14 % used), PoE. Ethernet now, Wi-Fi later. |
| OS | Raspberry Pi OS Bookworm (Debian 12), kernel 6.12.34+rpt-rpi-2712, Python 3.11.2 |
| Camera | Player One Neptune-C II (`a0a0:4640`) on a USB 3 port |
| INDI | libindi 2.1.5 in `/usr/local` (built from source). User service `indiserver.service`: `indi_playerone_ccd` + `indi_simulator_telescope` on port 7624. |
| indi-allsky | `~/indi-allsky`, git `indi_v2026.12.01` (upgraded 2026-12-16 from `indi_v2025.08.1-145-g9aa6cb46` with `setup.sh`; backup of the old rev, config, database, Apache file and user units in `~/upgrade-backup-2026-12-16/`), its own virtualenv. User services `indi-allsky` and `gunicorn-indi-allsky` (2026.12 has no `indi-allsky.timer` any more), Apache in front (HTTPS, self-signed; `/allsky/` and `/indi-allsky/images/` also over plain HTTP since 2026-11-25: two `RewriteCond` exceptions in the port-80 vhost of `/etc/apache2/sites-available/indi-allsky.conf`, original saved as `.before-http-dashboard`). **Every `setup.sh` run rewrites this file**: put the two exceptions back afterwards (re-added after the upgrade; setup's own copy is `.after-setup-2026.12`). Run `setup.sh` in a real terminal (`ssh -t`, no pipe: a `| tee` breaks its whiptail dialogs) and preset `INDIALLSKY_TIMEZONE=<your timezone> INDIALLSKY_CAMERA_INTERFACE=indi INDIALLSKY_INSTALL_INDI=false INDIALLSKY_INSTALL_INDISERVER=false INDIALLSKY_INSTALL_MOSQUITTO=false`; answer No to system packages, OIDC and optional modules, Yes to GPIO modules (the focuser). It's capturing: images go to `/var/www/html/allsky/images`. |
| I²C | `dtparam=i2c_arm=on` → `/dev/i2c-1`. **I²C3 overlay for the outside-air bus isn't set yet** (`dtoverlay=i2c3-pi5,pins_14_15`). `i2c-tools` isn't installed. |
| GPIO | `gpiod` 2.3.0 Python bindings present. The user `allsky` is in the `gpio`, `i2c` and `spi` groups. |
| MQTT | No broker installed (mosquitto absent). |
| Access | User `allsky`, SSH key login, passwordless sudo. |

`/boot/firmware/config.txt` has two harmless leftovers in the `[cm5]` section (it doesn't apply to a Pi 5):
`dtparam=pciex` and a typo `dtparampciex_gen=3`. If PCIe Gen 3 for the NVMe was intended, it should be
`dtparam=pciex1_gen=3` under `[all]`.

All Pi LEDs are off (2026-11-25), so no light leaks into the dome: `dtparam=act_led_trigger=none`,
`pwr_led_trigger=none`, `eth_led0=4` and `eth_led1=4` at the end of `config.txt` (backup
`config.txt.bak-2026-11-25-leds`). The controller board has no LEDs. To get the green activity LED back
for debugging without a reboot: `echo mmc0 | sudo tee /sys/class/leds/ACT/trigger`.
