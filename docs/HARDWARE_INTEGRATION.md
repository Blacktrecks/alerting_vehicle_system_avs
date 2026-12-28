# Hardware integration · Phase 1.5

Start with the [proposed pin map](GPIO_PIN_MAPPING.md) and [acceptance gates](BREADBOARD_ACCEPTANCE_CHECKLIST.md). The design assumes a compatible ultrasonic module, one active buzzer, **one** warning LED and digital vibration inputs. The teammate's assembly remains unverified. Only warning outputs are in scope.

## Safe development

Activate the existing venv from the repository root. Keep the service stopped when starting a separate development worker. The following session uses SIMULATED GPIO and radios.

```sh
source .venv/bin/activate
export MCD_SIMULATE=1 MCD_HW_TESTS=0 MCD_GPIO_ENABLED=0 DJANGO_DEBUG=1
python -m mcd.test
python -m rte.test
python manage.py test -v 2
python manage.py check
python manage.py runserver --noreload
```

Use the [Phase 1 Node runner](testing.md#phase-1-verification) when Node is unavailable. The [API contract](API_CONTRACT.md) covers authorization, lab controls and result polling. With default settings, run the five-step SIMULATED demo. It uses 120, 80 and 30 cm, six edges, then a valid 300 cm clear sample. Separately inject distance 0 for no echo, then 50 cm for recovery. A simulated loopback checks signed packets locally.

| Setting | Effect |
| --- | --- |
| `MCD_SIMULATE=1` | Forces global simulation at boot. Runtime mode changes remain available through the existing confirmed API |
| `MCD_GPIO_ENABLED=0` | In auto or hardware mode, skip GPIO acquisition and refuse pulses. Keep this setting while wiring is unknown |
| `MCD_GPIO_ENABLED=sim` | Use SIMULATED sensors and actuators independently of radio selection |
| `MCD_RADIO_SIMULATE=1` | Select SIMULATED default application radio links independently of GPIO. Leave external device connections and the standalone pair tool unused |
| `MCD_GPIO_ENABLED=1` | Physical GPIO opt-in outside global simulation, only after electrical sign-off. Auto can fall back to simulation. Check source on every run |
| `MCD_HW_TESTS=1` | Enables physical smoke tests and implicitly enables GPIO if its setting is absent. Leave at 0 during development |
| `AVS_IMPACT_MIN_EDGES` | Integer 1–65535 at startup, default 3. A higher threshold can invalidate the demo's six-edge stimulus |

## Hardware and software interaction

```mermaid
flowchart LR
  S["ECHO and vibration"] --> M["MCD · PCS and ultrasonic"]
  M --> I[IOC] --> R[RTE]
  T["SCHED · 100 ms"] --> R
  R --> N["Node worker · PRX and IMP"]
  N --> A["ALR"] --> R
  R --> I --> M --> O["TRIG, buzzer and one LED"]
  R <--> D["SDC · radio links"]
  N --> H["Signal snapshot and history"] --> W["Dashboard and Hardware Lab"]
  W --> Q["Commands and pulse requests"] --> N
```

## Ultrasonic acquisition

```mermaid
flowchart TD
  Start["Read request"] --> Mode{"GPIO mode"}
  Mode -->|disabled| Skip["Node skips acquisition"]
  Mode -->|SIMULATED| Range{"2 to 400 cm?"}
  Mode -->|hardware| Idle{"ECHO low?"}
  Idle -->|no| F["FAULT"]
  Idle -->|yes| Trigger["TRIG high for at least 12 µs then low"]
  Trigger --> Rise{"Rise within 30 ms?"}
  Rise -->|no| NT["NO_TARGET"]
  Rise -->|yes| Fall{"Fall within 30 ms?"}
  Fall -->|no| F
  Fall -->|yes| Three{"Three pulse widths?"}
  Three -->|no| Idle
  Three -->|yes| Convert["Median µs divided by 58 and rounded"] --> Range
  Range -->|yes| V["VALID"]
  Range -->|no| NT
```

A measurement exception yields FAULT. The driver uses an edge wait when available and polling otherwise. A missing edge ends the read early. Three pairs of 30 ms waits give a conservative 180 ms wait budget plus overhead. Linux scheduling can delay a step. Validate trigger spacing, kernel edge support and actual cadence on the returned module before relying on timing. The API maps invalid current readings to null. The raw RTE sentinel is 65535.

## Sensor-to-radio flow

```mermaid
sequenceDiagram
  participant N as Node worker
  participant R as RTE
  participant A as PRX and IMP
  participant L as ALR
  participant S as SDC
  N->>R: Consume edge count once and read distance
  N->>A: Share count with jobs and update local signals
  N->>L: Level, impact, distance
  L->>R: Drain up to eight alerts per radio
  L->>R: Write buzzer and LED commands
  opt Level at least 2 or impact and period due
    L->>R: Request alert
    R->>S: Forward permitted requests
    S-->>N: SIMULATED signed send or blocked physical send via RTE and ALR
  end
  N->>N: Update history and report counters
```

See [state rules](ALERT_STATE_MACHINES.md) for rate limits. The existing [radio gates](RADIO_IMPLEMENTATION.md) still apply. Physical Zigbee and LoRa Meshtastic application sends are blocked. No USB handshakes or RF trials were repeated.
