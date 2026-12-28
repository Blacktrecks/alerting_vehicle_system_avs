# GPIO pin mapping · proposed and UNVERIFIED

The board is unavailable. This table describes the design in `mcd/config.py`. Check the actual module labels, polarity, pin order, supply limits and 40-pin header orientation with the teammate before connecting anything. All directions are relative to the Pi. Keep power disconnected during wiring.

| Signal | BCM | Header | Direction | Expected interface and reset state |
| --- | ---: | ---: | --- | --- |
| BUZZER | 17 | 11 | Out | Low, off. 3.3 V through 1 kΩ to NPN base. Active buzzer on a separately rated 5 V load path with protection diode |
| LED | 27 | 13 | Out | Low, off. One active-high LED, 330 Ω in series to ground |
| US_TRIG | 23 | 16 | Out | Low at initialization. 3.3 V pulse. Verify the module accepts this logic level |
| US_ECHO | 24 | 18 | In | Expect idle low. Level shift any 5 V return before the Pi |
| VIB1 | 22 | 15 | In | 3.3 V digital output, rising edges, pull-down requested |
| VIB2 | 25 | 22 | In | Same, optional. Set `MCD_VIB2=0` if absent. Default includes both |
| 5V | — | 2 | Supply | Proposed sensor and buzzer supply after current and voltage checks |
| 3V3 | — | 1 | Supply | Proposed vibration module supply |
| GND | — | 6 | Return | Common reference for all branches |

The [Raspberry Pi GPIO specification](https://www.raspberrypi.com/documentation/computers/raspberry-pi.html#gpio) limits logic to 3.3 V. A 5 V ECHO must never reach a GPIO directly. The legacy 1 kΩ upper and 2 kΩ lower divider gives about 3.33 V at exactly 5 V and has no margin for tolerance. Verify worst-case voltage and measure the high level with the Pi input disconnected. Use a suitable level shifter or a divider with verified margin before connecting. See the [HC-SR04 interface guidance](https://gpiozero.readthedocs.io/en/stable/api_input.html#distancesensor).

Confirm transistor pinout, load current, base drive, protection diode rating and polarity. Keep the emitter at ground. Put the diode across the load with cathode toward supply. Never power the buzzer from the GPIO. Confirm off bias during boot and after release independently of software.

```mermaid
flowchart LR
  subgraph Proposed["UNVERIFIED · proposed connections only"]
    P5["5 V"] --> US["Ultrasonic module"]
    T["BCM23"] -->|TRIG| US
    US -->|ECHO| Shift["Verified 3.3 V interface"] --> E["BCM24"]
    B["BCM17"] --> R["1 kΩ"] -->|base| Q["NPN transistor"]
    P5 --> Load["Active buzzer with parallel diode"] -->|collector| Q
    Q -->|emitter| Ground["Common GND"]
    L["BCM27"] --> RL["330 Ω"] --> LED["LED"] --> Ground["Common GND"]
    P3["3.3 V"] --> V["Digital vibration modules"]
    V --> V1["BCM22"]
    V -. optional .-> V2["BCM25"]
    US --- Ground
    V --- Ground
  end
```

PCS validates unique BCM assignments, range and agreement with the configured inventory before opening a chip. The map reserves VIB2 even when omitted. IOC skips its diagnostic read when disabled. Hardware presence cannot be inferred from a low input or a valid configuration.
