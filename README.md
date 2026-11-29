# Modular 24h

A [Watch Face Format](https://developer.android.com/training/wearables/wff) v2 watch face for round
Wear OS watches, with a layout based on Samsung's "Digital Modular".

![Modular 24h](docs/screenshot.png)

- 24-hour time, or 12-hour with AM/PM (Customize → Hour format)
- seconds as a ring at the edge, or as digits after the time (Customize → Seconds)
- date, current weather with the feels-like temperature, forecast for the next three hours
- four edge arcs and the feels-like slot, all editable
- always-on display with only the time

## Requirements

Wear OS 5 or later (WFF v2).

## Complications

Long-press the face → Customize to change them.

| Slot | Default on Samsung watches | Default elsewhere |
|---|---|---|
| Top-left arc | Samsung Health steps | step count |
| Top-right arc | battery | battery |
| Bottom-left arc | Samsung Health heart rate | heart rate |
| Bottom-right arc | Samsung Weather UV index | empty |
| Next to the weather icon | Samsung Weather feels-like temperature | empty |

The arcs accept `RANGED_VALUE`, `GOAL_PROGRESS` and `SHORT_TEXT`. The forecast row shows plain
temperatures, because WFF has no feels-like forecast. Tapping the face opens nothing, by design.

## Install

Download the APK from the [latest release](../../releases/latest) and install it:

```sh
adb install modular24h-*.apk
```

Then long-press the current face, tap **Add watch face** and pick **Modular 24h**. A debug-signed
build has to be uninstalled first.

## Build

Needs Android SDK build-tools 35.0.0 and platform android-34 (`ANDROID_HOME`), Python 3 and Java.

```sh
./build.sh            # build/modular24h.apk, signed with the debug key
./build.sh install    # build and adb install -r
```

For a release key, set `RELEASE_KEYSTORE`, `RELEASE_KEY_ALIAS` and `RELEASE_KEYSTORE_PASSWORD`. Set
`WFF_VALIDATOR` to the validator from [google/watchface](https://github.com/google/watchface) to check
the XML during the build.

`src/main/res/raw/watchface.xml` is generated: edit `tools/gen-watchface.py`.

## License

GPL-3.0-or-later, see [`LICENSE.md`](LICENSE.md). The Outfit typeface is under the
[SIL Open Font License 1.1](third_party/outfit/OFL.txt).
