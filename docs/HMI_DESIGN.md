# Driver and engineering interfaces

## Live Experience · `/live/`

The shared toolbar controls one worker-owned sequence across Live Experience and Simulation Studio. Play starts the selected inputs. Pause and Resume affect the sequence clock. Step finishes an interrupted distance change or applies the next stage and holds. Stop retains the current inputs. Reset restores the neutral stimulus and clears the guided receiver. A manual stimulus takes over playback. The older five-step test remains separate.

When another page has already started a sequence, a stale Play or a Step for another scenario receives HTTP 409. The active sequence and its inputs stay intact. Read the updated stage, then use Resume or explicitly Stop before choosing another scenario. Reset deliberately changes the shared state for all pages.

The scene uses a single front range. A represents the Pi reading for illustration. Selecting B shows its receiver evidence and unavailable sensors. V2 and V3 are virtual senders. Use the obstacle slider or release a dragged barrier to change the SIMULATED input. While dragging, placement is a preview. Read the measured value and severity in the header. Rate is a scripted change of gap in cm per simulated second. The map uses independent display coordinates.

The current local state, Pi remote alarm and guided B warning have separate labels. The processing strip uses available readings, application state, packet outcomes and command patterns. MCD and RTE are architectural illustrations. The event panel gives recent history, including packet correlation IDs. Presentation mode expands the workspace and requests browser fullscreen. Exit remains available if the browser only permits the expanded layout. Reduced motion disables movement transitions and packet effects.

Driver Mode is read-only. The forward obstacle and bands represent a single front reading. The numeral disappears when unavailable. The label changes immediately and only the bands interpolate. Reduced motion disables the transition. A local impact takes priority over proximity. The separate remote pane shows the sender, type, source, verification and hold. Outputs are commands with no feedback channel.

```mermaid
flowchart LR
  Echo[Front sample] --> PRX --> Local[Local banner]
  Edges --> IMP --> Local
  RX[Validated incoming alert] --> ALR --> Remote[Remote pane]
  PRX --> ALR
  IMP --> ALR
  ALR --> Commands[LED and buzzer]
```

```mermaid
stateDiagram-v2
  [*] --> NoData
  NoData --> Valid: fresh sample
  Valid --> NoData: missing echo or stale
  Valid --> Fault: confirmed sensor fault
  Fault --> Valid: recovery
  state Valid {
    [*] --> Clear
    Clear --> Caution: 120 cm example
    Caution --> Warning: 60 cm example
    Warning --> Danger: 20 cm example
    Danger --> Clear: 300 cm recovery
  }
```

These example distances exercise the three-sample confirmation and recovery margin in app/prx.py. A connection loss invalidates the displayed readings. A remote hold is independent of this state machine. See [Driver captures](screenshots/phase3d/).

Engineering uses the existing offline CSS tokens and SVG icons. The rail wraps on smaller displays. Tables scroll within their container. Settings stores compact panel spacing in this browser. Demo names and positions are shared by the worker. Profile changes use a restart.
