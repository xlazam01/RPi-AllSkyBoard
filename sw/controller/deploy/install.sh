#!/bin/bash
# Install or update allsky-controller on the all-sky Pi. Run from the copied sw/controller folder:
#   sudo bash deploy/install.sh [--no-enable]
# It never reboots. Overlay changes in config.txt need one reboot (do it in daytime, not while capturing).
set -euo pipefail
cd "$(dirname "$0")/.."
SRC=$(pwd)
DEST=/opt/allsky-controller
CFG=/boot/firmware/config.txt
ENABLE=1
[ "${1:-}" = "--no-enable" ] && ENABLE=0

echo "== packages"
apt-get install -y -q mosquitto mosquitto-clients i2c-tools python3-venv python3-dev gcc >/dev/null

echo "== mosquitto: localhost only"
install -m 644 deploy/mosquitto-local.conf /etc/mosquitto/conf.d/allsky-local.conf
systemctl enable -q --now mosquitto
systemctl restart mosquitto

echo "== overlays in $CFG"
REBOOT=0
add_line() {
    if ! grep -qxF "$1" "$CFG"; then
        cp -n "$CFG" "$CFG.before-allsky-controller"
        # append under [all] at the end so a [cm4]/[cm5] section can't swallow it
        printf '\n[all]\n%s\n' "$1" >> "$CFG"
        echo "   added: $1"
        REBOOT=1
    fi
}
add_line "dtoverlay=i2c3-pi5,pins_14_15"
add_line "dtoverlay=pwm-2chan,pin=18,func=2,pin2=19,func2=2"

echo "== venv and package"
mkdir -p "$DEST"
[ -x "$DEST/venv/bin/python" ] || python3 -m venv --system-site-packages "$DEST/venv"
PYTHONNOUSERSITE=1 "$DEST/venv/bin/pip" install -q --upgrade "$SRC"
PYTHONNOUSERSITE=1 "$DEST/venv/bin/python" -c "import gpiod, smbus2, paho.mqtt; print('   gpiod', gpiod.__version__)"

echo "== config"
mkdir -p /etc/allsky-controller
[ -f /etc/allsky-controller/config.toml ] || install -m 644 deploy/config.example.toml /etc/allsky-controller/config.toml

echo "== dashboard page (https://<pi>/allsky/dashboard/)"
DASH=/var/www/html/allsky/dashboard
install -d -o allsky -g allsky -m 755 "$DASH"
install -o allsky -g allsky -m 644 deploy/dashboard/index.html deploy/dashboard/archive.html "$DASH/"

echo "== systemd"
install -m 644 deploy/allsky-controller.service /etc/systemd/system/allsky-controller.service
systemctl daemon-reload
if [ "$ENABLE" = 1 ]; then
    systemctl enable -q allsky-controller
    systemctl restart allsky-controller
    sleep 3
    systemctl --no-pager --lines=5 status allsky-controller || true
fi
[ "$REBOOT" = 1 ] && echo "!! config.txt changed: reboot once (daytime) for I2C3 and hardware PWM"
echo "done"
