# Changelog

Versions follow [semantic versioning](https://semver.org): **major**.**minor**.**patch**.
A patch is fixes only, a minor version adds features, a major version may change how things work.
Built apps also carry a build number (date and time of the build), shown in **About Confidence**.

## [Unreleased]

## [0.23.0] — 2027-01-01

### Added
- **Timer and Cue Light HAT.** Its two jacks on a Raspberry Pi 5 or CM5 (`ttyAMA4`, `ttyAMA2`) are listed as *Timer port* and *Cue Light port* alongside USB adapters. **Detect adapters** picks them even when nothing is switched on yet, because each jack is wired for one device. They're listed only when both are there. Listening only: Software Limitimer can't send through the Timer jack.
- **Save startup settings.** A button under **Show output**, in the app and in the browser remote, saves the output mode, the display and whether the output is showing, straight away. Until now they were saved only when Confidence quit, so a Raspberry Pi that was switched off or rebooted came back with the old ones. Shows *Startup settings saved*.

### Fixed
- **Settings carried over from TruTime or DSANClock on a Mac.** On macOS the settings looked non-empty from the start (they also list the system-wide preferences), so the one-time copy from an earlier name never ran there.
- **Tests on a Mac.** Under Qt's offscreen platform the Mac full-screen code handed a placeholder window to macOS, which crashed Python. It now only touches real macOS windows.
- **Limitimer signal reading on a busy computer.** When a computer reads the serial port late (a Raspberry Pi under load, say), several packets land at once, and the reading counted the long gap before them as lost packets — a perfect line could read as 25–50%. It now counts the packets in the whole 10 seconds against the console's beat, so late reads no longer look like losses.

## [0.22.0] — 2026-12-28

### Added
- **OSC values in labels.** `{osc:/address}` shows the latest values received at that address, and `{osc:/address#2}` just the second one — anything the OSC monitor sees, on Confidence's own OSC ports or the monitor port. Empty until something arrives; text that arrives over OSC is shown as it is.

## [0.21.1] — 2026-12-28

### Fixed
- **Intel copies on Apple silicon update to the Apple silicon build.** Under Rosetta, Python reports the Mac as Intel, so an Intel copy of Confidence on an Apple silicon Mac was offered the Intel download again and never moved to the native app. Confidence now asks macOS whether it is being translated. Rosetta goes away for apps in macOS 28.

## [0.21.0] — 2026-12-28

### Added
- **OSC monitor.** Devices → OSC monitor (⇧⌘O), or **OSC monitor…** in the OSC box, shows every OSC message that reaches Confidence — on its Receive OSC, TruCue and Millumin ports, and on an optional port that only listens (9100 to start with) for OSC that isn't meant for Confidence. A table shows each address's last value, count, rate, sender and when it last arrived; a log underneath lists every message. Filter, Pause and Clear; text values are quoted so `"12"` and `12` can be told apart.

## [0.20.0] — 2026-12-14

### Added
- **Saved layouts in the layout dropdown.** The dropdown above the preview (now labelled **Layout**) lists the built-in presets and then, under **Saved layouts**, every layout file in your layouts folder — the folder you last saved a layout to or opened one from, Documents/Confidence to start with. Picking one opens it, and **Save** writes back to that file. The list is re-read each time the dropdown opens, so a layout you just saved is there straight away.

## [0.19.1] — 2026-12-13

### Fixed
- **Limitimer signal quality counts the packets that never arrive.** 0.19.0 compared good packets with damaged ones, but a packet whose start byte is damaged leaves no error behind, so a line losing 4 packets in 10 could still read as healthy. The console sends status packets on a steady beat, so the reading now counts every missing beat as lost.

## [0.19.0] — 2026-12-13

### Added
- **Riding through lost Limitimer packets.** On a noisy RS-485 line, whole seconds of the Limitimer's packets can fail their checksum, and the clock would hold, then jump a second. While a program is running, Confidence now fills in a missed second on time (up to 3 in a row) and hands back to the console's own time with the next good packet, so the clock keeps an even pace.
- **Signal quality on the Limitimer status line.** When fewer than 95% of the Limitimer's packets arrive intact over the last 10 seconds, the status line says so (amber, or red under 70%) and points to the cable, its ground wire and termination.

## [0.18.2] — 2026-12-13

### Added
- **GUI stalls in the debug console.** When the main thread is busy long enough to hold back the clock, the debug console logs a GUI STALL line with how long and what was running.
- **Mac builds from your own Mac.** `packaging/release_mac.sh vX.Y.Z [--intel]` builds the Mac app on a Mac and attaches it to the GitHub release, for when GitHub has no Mac build machine free.

### Changed
- **Releases go out without the Mac builds.** When GitHub's Mac builds fail or can't get a machine, the release is still published with Windows and Linux, and the run summary says to add the Mac app with `release_mac.sh`. Re-running a release whose files are already up adds or replaces them rather than failing.

### Fixed
- **Clock hitches.** The check for plugged-in adapters (every 2 seconds) now runs in the background. On some Macs it took a few hundred milliseconds on the main thread and held the on-screen clock back for that long. A new Limitimer time is now painted as soon as it arrives instead of at the next frame, and the output window's frame timer is more precise.

## [0.18.1] — 2026-11-18

### Fixed
- **Left panel width.** The control window's left column now widens to fit its panels as they fill in (port names, DeckLink devices, status text), so nothing is cut off at the right. It can be dragged as wide as you like, and the width is remembered.

## [0.18.0] — 2026-11-16

### Added
- **Timer digits format.** Each timer element has a **Digits** setting: *Auto* (MM:SS, HH:MM:SS from an hour, as before), always *HH:MM:SS*, or always *MM:SS* with minutes past 59. It works for Limitimer, Millumin and TruCue timers and in the web layout editor. *Follow DIP 2/3 format* still takes priority.

## [0.17.0] — 2026-11-16

### Added
- **Waveshare 2-CH RS485 HAT.** Its two channels (`ttySC0`, `ttySC1`) are listed as *RS485 HAT CH1/CH2* alongside USB adapters and are included in **Detect adapters**, so Confidence can run from source on a Raspberry Pi desktop without USB adapters.

## [0.16.0] — 2026-11-15

### Removed
- **Raspberry Pi support.** The headless mode (`--headless`), the Pi installer (`packaging/pi/install.sh`), the Linux-aarch64 build and the Waveshare RS485 HAT ports are gone; Confidence is for Mac, Windows and Linux PCs. The browser remote's System section keeps the version and *Check for updates*; updating in place, restart, reboot and shut down (Pi only) are removed.

## [0.15.0] — 2026-11-15

### Added
- **LIMITIMER CONTROL shows the selected program's Total and Sum-up time** next to the time (sum-up in yellow), from the software Limitimer, the TP-2000X or the Limitimer's own data — so Time ± and Sum-up ± show what they changed. Also on the browser remote.

### Changed
- **Waveshare RS485 HAT ports (`ttySC*`) on a Raspberry Pi count as RS-485 hardware:** they're listed with the USB adapters (no need for *Show all serial ports*), for the Limitimer, the Perfect Cue and the TP-2000X.

## [0.14.0] — 2026-11-09

### Added
- **Edit layouts from the browser.** The remote's Layout section has **Edit layout…**: a layout editor for a computer, tablet or phone with the live output as its canvas — drag to move, handles to resize, snapping to the canvas and other elements, arrow-key nudges; the element list (show/hide, add, duplicate, reorder, delete); the same properties as the app, colors with opacity; layout settings; Undo/Redo shared with the app; Save, Save as, New.
- **Import and download layouts from the browser.** **Import…** saves a layout `.json` into the layouts folder (never over an existing one) and opens it; **Download** gets the current layout as `.json`.

## [0.13.1] — 2026-11-09

### Changed
- American spelling throughout the app and docs: Center, Color, Gray.

## [0.13.0] — 2026-11-08

### Added
- **Confidence Pi — headless on a Raspberry Pi.** `confidence --headless` runs with no control window: the browser remote is always on, the clock goes full-screen on HDMI with no desktop (straight to the display through DRM/KMS), and SIGTERM saves and quits. A one-line installer (`packaging/pi/install.sh`) sets up a Pi 4/5 on Raspberry Pi OS Lite (64-bit) as a service that starts at power-on, with permission for USB-RS485 adapters and HDMI. Releases now include a **Linux-aarch64** build.
- **System section on the browser remote:** version, check for updates; on a Pi install also update in place (keeps the previous version), restart Confidence, reboot and shut down.
- The browser remote can now pick the **TP-2000X** adapter and set the **software Limitimer's switches** (count down/up, past zero, changes while running, display formats, sound).

## [0.12.0] — 2026-11-08

### Added
- **Limitimer control.** A new LIMITIMER CONTROL box with the console's buttons (1 · 2 · 3 · Session, Start/Stop, Repeat, Clear, Time ±, Sum-up ±, Seconds, Beep, Blink), lit like the console, with the green/yellow/red lamps and the time. Also on the browser remote and over OSC (`/dsan/limitimer/start`, `/p2`, `/time+`…), so Companion and Stream Deck can run it.
  - **Real Limitimer:** the buttons press the console through DSAN's TP-2000X adapter (RS-232, 9600 8N1, DSAN's ASCII API) and its lamps and times come back.
  - **Software Limitimer:** Confidence runs the timer itself, no console needed — four programs with total and sum-up times and the console's switches (Programs & switches…). Everything that shows a Limitimer runs from it.
  - **Drive DSAN lights:** the software Limitimer can send console data out of the Limitimer's RS-485 adapter (Send to lights) to run DSAN signal lights and displays, and warns if another console is on the same bus.
- Python library: `dsan.LimitimerControl` (TP-2000X), `dsan.LimitimerEmulator` and `dsan.emulator.LimitimerBus`.

## [0.11.0] — 2026-11-08

### Added
- **New preset: Limitimer + TruCue.** The same look as *Limitimer + Millumin*, with TRUCUE in the lower half: clip number, TRT, play state, countdown to OUT and clip name. The lower half empties when no clip is loaded.

## [0.10.0] — 2026-11-08

### Added
- **New preset: Limitimer + Millumin.** The Limitimer (program, digits, time of day) on top, the current Millumin clip below (column, TRT, play state, countdown, clip name), and a Perfect Cue frame round the screen, on a black background.
- **Open the remote at `http://confidence.local:8080`.** Confidence announces itself on the network with Bonjour/mDNS, so phones, tablets and computers can use a name instead of an IP address. New **Name** field in the REMOTE box for running more than one Confidence (e.g. `stage-left.local`); if the name is already taken on the network, `-2` is added. Re-announced automatically when the network changes. Port 80 is now allowed, for an address without `:8080`.

### Changed
- The REMOTE box no longer lists names like `Mac.localdomain` that only work on the Mac itself.

## [0.9.0] — 2026-11-06

## [0.8.0] — 2026-11-06

### Added
- **DeckLink SDI output in the browser remote.** Pick the device, video mode, cut/fill (hardware keyer or separate key output), what layout goes out on SDI (same as screen, a preset or a saved layout) and premultiplied fill; start and stop the SDI output (stopping asks first); re-scan devices. Shows the same on-air status and warnings as the app. Device, mode and cut/fill are locked while on air; the layout can change live.

## [0.7.2] — 2026-11-06

### Fixed
- Crash when quitting on Macs with a DeckLink card ("Confidence quit unexpectedly"): the SDI bridge released its DeckLink devices after the Blackmagic driver library had already shut down.

## [0.7.1] — 2026-11-06

### Added
- **Remote control from a web browser.** Turn it on in the new REMOTE box (port, optional PIN) and open the address it shows on a phone, tablet or computer on the same network: live preview of the output, presenter messages, presets and saved layouts, output mode/display/show-hide, adapter choice and connect/disconnect, Demo, and the Millumin, TruCue and OSC settings. Self-contained page, no internet needed.

## [0.7.0] — 2026-11-05

### Added
- **In-app updates on the Mac with Sparkle.** Signed release builds update themselves: Check for Updates shows what's new and Install Update downloads, verifies and installs it on relaunch — as a **delta** (only what changed, usually a few MB) when one is available. Windows, Linux and unsigned builds keep the download check.
- Developer ID signing, notarization and stapling in the Mac build (picked up from your keychain locally; from encrypted secrets on GitHub), a `.zip` update archive next to the `.dmg`, and Sparkle appcasts + deltas on every release (`packaging/make_appcast.sh`). One-time setup: `packaging/setup_signing.sh`.

### Changed
- The Mac bundle version is now version + build (e.g. `0.7.0.20261106.0930`), so a release always counts as newer than a local build of an older version.

## [0.6.1] — 2026-11-05

### Fixed
- The window can be made much narrower (from 1205 to 973 pixels): the editor toolbar wraps onto a second row, the layout's file name shortens with …, and the left panel no longer scrolls sideways.
- The element list and the properties panel have a draggable divider, and the properties panel never needs a sideways scroll bar.
- The debug console's filters and buttons wrap in a narrow window (it was at least 1268 pixels wide).

## [0.6.0] — 2026-11-05

### Added
- **TruCue feedback.** A TRUCUE box receives TruCue's status feed (Settings → OSC → Companion feedback): clip, countdown to OUT, play state, loop / auto mode, next and previous clip, next bookmark and its countdown, volume. Timers, progress bars and lights get a *TruCue* source (a timer can show the bookmark countdown); labels get `{tc_clip}` `{tc_remaining}` `{tc_bookmark}`…; new *TruCue countdown* preset. **Forward to** passes the feed on so Companion's TruCue module keeps working. Library: `dsan.trucue`.

## [0.5.1] — 2026-11-05

### Fixed
- Check for Updates failed with CERTIFICATE_VERIFY_FAILED on Macs (python.org Python and apps built from it don't use the Mac's certificates). The app now carries its own certificate list (`certifi`), and a certificate problem is reported as such rather than as "Are you online?".

## [0.5.0] — 2026-11-05

### Added
- **Check for updates**: Help → Check for Updates… and a daily check at launch (can be turned off). Shows the release notes and downloads the right file for the computer — Mac (Apple silicon / Intel), Windows or Linux. Library: `dsan.updates`.
- Pushing a version tag (`v0.5.0`) now publishes a GitHub Release with the four builds and that version's changelog notes.
- Linux build: `packaging/build_linux.sh` makes `Confidence-<version>-Linux-<arch>.tar.gz` (app folder, icon, desktop entry, `install.sh`), and the GitHub workflow builds it on Ubuntu 22.04.

### Fixed
- Millumin: the clip name no longer flashes on and off when advancing to a new column — a late *stoppedColumn* for the previous column, or a repeated *launchedColumn* for the current one, no longer clears it.

### Fixed
- Millumin follows columns: a clip stays up (frozen where it stopped) until you launch the next column, then switches to what starts there — or blanks if that column has nothing on the layer. Stopping the column blanks it.

### Changed
- **Renamed to Confidence** (was DSAN Viewer), with a new icon and logo: a countdown ring shaped like a C, running green → yellow → red (`packaging/brand/`). The app is `Confidence.app`, the disk image `Confidence-<version>-macOS-<arch>.dmg`, the launcher `Confidence.command`, the command `confidence` (`dsan-clock` still works), and new layouts go in Documents/Confidence. Settings move to `TRUCUE / Confidence`; anything saved by DSAN Viewer (or the short-lived TruTime build) is copied over on first launch. The Python library keeps its name, `dsan`.

### Fixed
- The layout editor's **Add ▾** button no longer shows as "dd": the extra menu arrow is gone and the button row is sized to fit its labels.

### Added
- **Millumin feedback.** A MILLUMIN box (listen port, layer, yellow/red thresholds) receives Millumin's OSC feedback: clip name, duration (TRT), elapsed and remaining time, play state, and loop / freeze worked out from the time feed. Timers, progress bars and phase lights get a *Millumin* source; labels get `{clip}` `{layer}` `{column}` `{trt}` `{remaining}` `{elapsed}` `{state}` `{playmode}`. New *Millumin countdown* preset. Millumin messages are logged in the debug console. Library: `dsan.millumin` (`MilluminTracker`, `MilluminReceiver`).

## [0.4.0] — 2026-11-05

### Added
- OSC in for the Perfect Cue: `/dsan/perfectcue/next`, `/prev`, `/blank 1|0`, `/press`, `/led`, `/command` — in DSAN Viewer (**Receive OSC**, listen port), `dsan serve --osc-in PORT` and `dsan.osc.OscListener`. Received messages are logged in the debug console.
- `PerfectCue.press()` to act as if a button was pressed.
- Perfect Cue LED feedback (master mode): `PerfectCue.light()` and `perfectcue.Led` — Enter lights the green arrow, an arrow key the red arrow, R/E blink yellow and leave it on/off.

### Changed
- Inputs panel tidied: the status line just says *Connected* (problems still show in amber/red); Detect, Swap and Debug moved to the new **Devices** menu; the debug console opens with ⌘D (Duplicate in the layout editor is now ⇧⌘D).
- DSAN Viewer: the baud rate drop-downs are gone; the Limitimer and Perfect Cue both run at a fixed 19200 8N1. (The library and command line keep their `baudrate` / `--pc-baud` options.)

### Fixed
- Drop-down lists (presets, ports, DeckLink modes…) are wide enough for their longest item instead of cutting names off on macOS.
- Saving a layout from the app opened in Finder no longer fails with "Read-only file system"; file dialogs start in the last-used folder (else Documents/DSAN Viewer).
- The library and `dsan` command line now default the Perfect Cue to 19200 baud, like DSAN Viewer. The receiver's ASCII command interface stays at 9600 (`perfectcue.RECEIVER_BAUDRATE`).

### Docs
- README: RJ45 pinouts for the Perfect Cue and Limitimer (pins 2 and 4 differ).

## [0.3.0] — 2026-11-04

DSAN Viewer (formerly DSAN Clock).

### Added
- **DeckLink SDI output with cut/fill.** Fill only, hardware keyer (fill on SDI A, key on SDI B) or a separate key output. Paced by the card's clock and genlock. Premultiplied or straight fill. Status line with reference lock and late or dropped frames. The output comes back on air at launch if it was on air at quit.
- **Layout editor alignment tools.**
  - Multi-select, box select, eight resize handles (Shift keeps proportions, Option resizes from the center).
  - Smart guides to the canvas, safe areas and other elements.
  - Align, distribute, match size and fill.
  - Grid, and title- and action-safe overlays.
  - Live % and pixel readout, and undo and redo.
- **Debug console** (⇧⌘D). Raw bytes, framed packets with CRC results or rejection reasons, decoded Limitimer state, and Perfect Cue bytes with unknown bytes flagged. Link stats, a byte-by-byte breakdown of the last status packet, and save-log and raw-capture recording.
- **Limitimer DIP switch panel**, read live from the status data.
- **Choosing adapters.** Port, baud and **Connect / Disconnect** for the Limitimer and the Perfect Cue separately, with live status lines. Ports refresh when adapters are plugged in, and an adapter is found again by its USB serial number if its name changes.
- **Perfect Cue outline frame style.** Green on NEXT, red on PREV, with the width set in output pixels. New *Cue frame* preset.
- **Progress bar direction** (left/right/up/down) and what it shows (auto, remaining, elapsed).
- **Standalone Mac app** (`Build Mac App.command`) with an icon, a `.dmg`, and optional signing and notarization. Windows build script and GitHub workflow (untested).
- **Version numbers.** One version for the whole project, a build number in each app build, the **About DSAN Viewer** box, this changelog, and `packaging/bump_version.py`.

### Changed
- Renamed the app to **DSAN Viewer**. Settings carry over.
- Full screen is now a borderless window on the chosen display, not macOS full screen, which blacked out the laptop screen. If the display is unplugged, the output drops into a window and goes back when the display returns.
- Picking a port no longer connects by itself; use **Connect**.

### Fixed
- Digits flashing every second: the Limitimer's blink flag is now only followed if you turn on *Flash with Limitimer blink*.
- DeckLink bridge failing to compile on macOS (`IID_IUnknown`).

## [0.2.0] — 2026-11-03
- DSAN Clock: video clock for a Limitimer and a Perfect Cue on two USB-RS485 adapters, with layouts, presets, an overlay mode, Detect, demo mode and OSC out.

## [0.1.0] — 2026-10-17
- `dsan` library: Limitimer and Perfect Cue protocol, threaded serial clients, HTTP/WebSocket server, OSC bridge, simulators, CLI and the Limitimer viewer.
