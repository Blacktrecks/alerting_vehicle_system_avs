# Running AVS in Docker (and Portainer)

Fast setup for the Proximity and Impact Warning System (`alerting_vehicle_system_AVS`).
One image, two stacks:

| Stack | Compose file | Use it for |
| --- | --- | --- |
| Simulation | `docker-compose.yml` | Laptop, server, or a Pi without wiring (`MCD_SIMULATE=1`) |
| Raspberry Pi | `docker-compose.pi.yml` | The Pi with real GPIO, XBee (Zigbee) and Heltec (Meshtastic) (`MCD_SIMULATE=0`) |

You only ever use **one** of the two compose files.

> **What was NOT verified:** The Docker build and `docker compose config` were not run on a real machine during development. If something fails, copy the error output and fix from the troubleshooting section at the end.

---

## 1. Files you need

Put these in the **project root**, next to `manage.py`, and commit them to the repo:

| File | Status |
| --- | --- |
| `Dockerfile` | required |
| `docker-compose.yml` **or** `docker-compose.pi.yml` | required (one of them) |
| `.dockerignore` | required (keeps the build context small) |
| `docker-entrypoint.sh` | required (generates a secret key if missing) |
| `docker-healthcheck.py` | required (health check for the container) |

---

## 2. Laptop quick start (simulation)

```bash
# 1. Clone the repo
git clone <your-repo-url>
cd alerting_vehicle_system_AVS

# 2. Build and start
docker compose up -d --build

# 3. Open the dashboard
# http://localhost:8080/
```

The simulation stack uses `MCD_SIMULATE=1`, so no hardware is needed. The dashboard shows simulated sensor data.

**Environment variables (optional):**

Create a `.env` file in the project root to set custom values:

```bash
# .env
DJANGO_SECRET_KEY=your-secret-key-here
MESH_HMAC_KEY=your-shared-secret-here
APP_PORT=8080
```

If `DJANGO_SECRET_KEY` is empty, the container generates one and keeps it in the data volume. If you want a fixed key, set it yourself.

---

## 3. Raspberry Pi quick start (real hardware)

```bash
# 1. Clone the repo on the Pi
git clone <your-repo-url>
cd alerting_vehicle_system_AVS

# 2. Find your GPIO chip number and group IDs
gpiodetect                    # shows gpiochip0, gpiochip1, etc.
getent group gpio             # shows the gpio group ID (e.g. 996)
getent group dialout          # shows the dialout group ID (e.g. 20)

# 3. Create a .env file with your values
cat > .env <<EOF
DJANGO_SECRET_KEY=$(python3 -c "import secrets; print(secrets.token_urlsafe(50))")
MESH_HMAC_KEY=your-shared-secret-here
GPIOCHIP_NUM=0                # from gpiodetect (usually 0 on Pi 4/5)
DIALOUT_GID=20                # from getent group dialout
GPIO_GID=996                  # from getent group gpio
ZIGBEE_PORT=/dev/ttyUSB0      # or leave empty for auto-detection
MESHTASTIC_PORT=/dev/ttyACM0  # or leave empty for auto-detection
EOF

# 4. Build and start
docker compose -f docker-compose.pi.yml up -d --build

# 5. Open the dashboard
# http://<pi-ip>:8080/
```

**Finding the right GPIO chip on a Pi 5:**

Run `gpiodetect` to see all GPIO chips:

```bash
gpiodetect
gpiochip0 [pinctrl-bcm2712] (54 lines)
gpiochip1 [rp1_gpio] (32 lines)
```

On a Pi 4 or Pi 5, the header pins are usually `gpiochip0`. If you have an RP2040 co-processor (Pi Pico), it shows up as `gpiochip1` or similar. Set `GPIOCHIP_NUM=0` in your `.env` file if the header is on `gpiochip0`.

**Finding the right serial ports:**

Run `ls -l /dev/serial/by-id/` to see stable paths for your USB adapters:

```bash
ls -l /dev/serial/by-id/
# usb-FTDI_FT232R_USB_UART_A506A5IL-if00-port0 -> ../../ttyUSB0
# usb-Silicon_Labs_CP2102_... -> ../../ttyACM0
```

Use the `/dev/serial/by-id/` paths in `ZIGBEE_PORT` and `MESHTASTIC_PORT` if you want stable names across reboots. Otherwise, leave them empty and the app will auto-detect.

---

## 4. How to paste the stack into Portainer

### Repository mode (recommended)

1. Open Portainer → **Stacks** → **Add stack**.
2. Name: `avs`.
3. Build method: **Repository**.
4. Repository URL: `<your-repo-url>`.
5. Compose path: `docker-compose.yml` (or `docker-compose.pi.yml` for the Pi).
6. Environment variables: add `DJANGO_SECRET_KEY`, `MESH_HMAC_KEY`, and any other variables from your `.env` file.
7. Click **Deploy the stack**.

### Web editor mode

1. Open Portainer → **Stacks** → **Add stack**.
2. Name: `avs`.
3. Build method: **Web editor**.
4. Paste the contents of `docker-compose.yml` (or `docker-compose.pi.yml`) into the editor.
5. Environment variables: add `DJANGO_SECRET_KEY`, `MESH_HMAC_KEY`, and any other variables from your `.env` file.
6. Click **Deploy the stack**.

**Environment variables to set in Portainer:**

| Variable | Required | Meaning |
| --- | --- | --- |
| `DJANGO_SECRET_KEY` | yes (or empty = generated) | Django secret key |
| `MESH_HMAC_KEY` | yes | Shared secret for the 4-byte alert signature (same value on every node) |
| `APP_PORT` | no (default: 8080) | Host port for the dashboard |
| `DJANGO_ALLOWED_HOSTS` | no (default: *) | Comma-separated list of allowed hosts |
| `ZIGBEE_PORT` | no (empty = auto-detect) | XBee serial port |
| `MESHTASTIC_PORT` | no (empty = auto-detect) | Heltec serial port |
| `MCD_GPIOCHIP` | no (empty = auto-detect) | GPIO chip number or name |

---

## 5. How the Pi stack reaches the hardware

`docker-compose.pi.yml` uses explicit `devices:` entries for the GPIO chip and USB serial ports, plus `group_add` for the host's `dialout` and `gpio` groups. This is tighter than `privileged: true` and follows the principle of least privilege.

**If you need to plug in adapters after the container started:**

Use `/dev/serial/by-id/` paths (stable) instead of `/dev/ttyUSB*` (unstable). The app will auto-detect them if you leave `ZIGBEE_PORT` and `MESHTASTIC_PORT` empty.

**If you still need `privileged: true`:**

Replace the `devices:` and `group_add:` sections with:

```yaml
privileged: true
user: "0:0"
volumes:
  - /dev:/dev
```

This is the simplest way to reach `/dev/gpiochip*` and the USB serial adapters, including ones plugged in after the container started. The container runs as root here, because the device nodes belong to the `gpio` / `dialout` groups of the host. **Use this only if the explicit `devices:` approach does not work for your setup.**

The app runs as a **single process** (`manage.py runserver --noreload`, the same command as `scripts/proximity.service`), because one process must own the GPIO pins and the radios.

---

## 6. Data and persistence

The named volume `avs-data` is mounted at `/app/data`. It holds `devices.json` and the generated secret key, and survives rebuilds and restarts.

The named volume `avs-logs` is mounted at `/app/logs`. It holds log files (if any).

---

## 7. Everyday commands

```bash
docker compose -f docker-compose.pi.yml logs -f        # follow the logs
docker compose -f docker-compose.pi.yml restart        # restart
docker compose -f docker-compose.pi.yml down           # stop and remove the container (keeps data)
docker compose -f docker-compose.pi.yml down -v        # also delete the data volume
```

Update after changing the code:

```bash
git pull
docker compose -f docker-compose.pi.yml up -d --build
```

In Portainer: open the stack and use **Pull and redeploy** (Repository method).

Use `docker-compose.yml` instead of `docker-compose.pi.yml` in these commands for the simulation stack.

---

## 8. Troubleshooting

| Symptom | Cause / fix |
| --- | --- |
| `port is already allocated` | Another service uses 8080. Set `APP_PORT` to a free port |
| Dashboard shows HTTP 400 / `DisallowedHost` | Add the name or IP you typed to `DJANGO_ALLOWED_HOSTS` |
| `SIMULATION` badge on the Pi stack | You deployed `docker-compose.yml` instead of `docker-compose.pi.yml`, or `/dev/gpiochip*` is not visible. Check `ls /dev/gpiochip*` on the Pi, set `MCD_GPIOCHIP` if needed, and read the container logs |
| Zigbee or Meshtastic shows `SIMULATED` | Adapter not found. Check `ls -l /dev/serial/by-id/` on the Pi, or set `ZIGBEE_PORT` / `MESHTASTIC_PORT` |
| Port detection says "ambiguous" | Two matching adapters are plugged in: set both port variables |
| Warning about the development HMAC key | Set `MESH_HMAC_KEY` (same value on every node) |
| Packets from another node are dropped | Different `MESH_HMAC_KEY`, or the sender repeated an old sequence number (replay guard) |
| `ImproperlyConfigured: DJANGO_SECRET_KEY is not set` | You removed `docker-entrypoint.sh`: set `DJANGO_SECRET_KEY` yourself, or set `DJANGO_DEBUG=1` for testing |
| Build fails while installing packages | Check the Pi has internet access and enough disk space (`df -h`), then rebuild |
| Container keeps restarting | Open the container **Logs** in Portainer; the first Python error line is the cause |
| Permission denied on `/dev/gpiochip*` | Check that the container's user is in the `gpio` group. Run `getent group gpio` on the host and set `GPIO_GID` in your `.env` file |
| Permission denied on `/dev/ttyUSB*` | Check that the container's user is in the `dialout` group. Run `getent group dialout` on the host and set `DIALOUT_GID` in your `.env` file |

---

## 9. What was NOT verified

- **Docker build:** The Dockerfile was not built and tested on a real machine during development. If you encounter build failures, check the error output and fix from the troubleshooting section.
- **`docker compose config`:** The compose files were not validated with `docker compose config`. If you encounter syntax errors, check the YAML formatting.
- **Portainer deployment:** The stack was not deployed to a real Portainer instance. If you encounter issues with Portainer, check the Portainer logs and the container logs.
- **Hardware access on Pi:** The explicit `devices:` and `group_add:` approach in `docker-compose.pi.yml` was not tested on a real Raspberry Pi with GPIO and USB serial adapters. If you encounter permission issues, try the `privileged: true` fallback (section 5).

If something fails, copy the error output and fix from the troubleshooting section at the end.
