#!/usr/bin/env python3
"""Generate res/raw/watchface.xml (Watch Face Format v2) for the Modular 24h face.

Geometry is computed here rather than typed by hand: four edge arcs, their
labels and icons, the seconds ring and the forecast row all derive from the
constants below. Angles follow the WFF convention: 0 degrees at 12 o'clock,
increasing clockwise.
"""
import math
import pathlib
from xml.sax.saxutils import quoteattr

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "src/main/res/raw/watchface.xml"

SIZE = 450
C = SIZE / 2
R = 207            # centre line of the complication arcs
ARC_W = 13         # arc stroke thickness
LABEL_R = 181      # radius of the arc labels
ICON_R = 211       # radius of the slot icons at the cardinal points
ICON = 24          # icon box size
RING_R = 221.5     # seconds ring centre line
RING_W = 3

FONT_LIGHT = "outfit_light"
FONT_THIN = "outfit_thin"
FONT_SEMI = "outfit_semibold"

TIME_COLOR = "#FFE6E6E6"
AOD_COLOR = "#FF7F8F99"   # must stay fully opaque, see ambient_group()

# Bitmap font of the AOD time; cell sizes must match tools/make-time-glyphs.py.
AOD_FONT = "time_thin"
AOD_DIGIT_W = 68
AOD_COLON_W = 24
AOD_CELL_H = 96
# The same font split in two for the 12 h AOD time, see ambient_clock_12h():
# one has only the 0 drawn, the other everything but the 0.
AOD_FONT_ZERO = "time_thin_zero"
AOD_FONT_NO_ZERO = "time_thin_no_zero"
DIM_TEXT = "#FFC4C9CC"


def f(v):
    """Format a number for XML without pointless trailing zeros."""
    s = f"{v:.2f}".rstrip("0").rstrip(".")
    return "0" if s == "-0" else s


def polar(angle, r):
    a = math.radians(angle)
    return C + r * math.sin(a), C - r * math.cos(a)


def a(**attrs):
    return " ".join(f"{k}={quoteattr(str(v))}" for k, v in attrs.items())


def shift_right(xml, n):
    return "\n".join(" " * n + line for line in xml.split("\n"))


# --- Complication slots -----------------------------------------------------
# Tap handling: Samsung's WFF runtime (2.0.32) hit-tests a tap against the
# ComplicationSlot element's own x/y/width/height rectangle, not against its
# bounding shape, and fires the tap action of every slot that contains the
# point. Rendering, on the other hand, is clipped only to the bounding shape,
# and the editor outline comes from the bounding shape too. So every slot is
# a 1x1 rectangle in the top-left corner (outside the round display, so it
# cannot be touched) while its content and bounding shape are laid out in
# face coordinates. Result: the face opens nothing when tapped, and the slots
# stay visible and customizable in the editor.
SLOT_TAP_RECT = dict(x=0, y=0, width=1, height=1)
# style: "fill"     track + filled arc
#        "segments" track + filled arc, both dashed into segments
#        "dot"      full gradient arc + knob at the value
SLOTS = [
    dict(id=0, name="top_left", display="Top left", start=276, end=352,
         label_angle=297, label_rot=-63, icon_angle=270, style="fill",
         track="#FF262A2D", fill="#FF23B35F", text="#FF2CC46C", icon_tint="#FFF06A12",
         policy=dict(defaultSystemProvider="STEP_COUNT", defaultSystemProviderType="SHORT_TEXT",
                     primaryProvider="com.samsung.android.wear.shealth/"
                                     "com.samsung.android.wear.shealth.complications.steps."
                                     "StepsComplicationProviderService",
                     primaryProviderType="GOAL_PROGRESS")),
    dict(id=1, name="top_right", display="Top right", start=8, end=82,
         label_angle=64, label_rot=64, icon_angle=0, style="segments",
         track="#FF173B49", fill="#FF36A9D3", text="#FF3FB3DC", icon_tint="#FF36A9D3",
         policy=dict(defaultSystemProvider="WATCH_BATTERY", defaultSystemProviderType="RANGED_VALUE")),
    dict(id=2, name="bottom_left", display="Bottom left", start=190, end=260,
         label_angle=212, label_rot=32, icon_angle=180, style="dot",
         gradient=(["#FFE2542E", "#FFD6342E"], [0, 1]), text="#FFE0503A", icon_tint="#FFE0473A",
         policy=dict(defaultSystemProvider="HEART_RATE", defaultSystemProviderType="SHORT_TEXT",
                     primaryProvider="com.samsung.android.wear.shealth/"
                                     "com.samsung.android.wear.shealth.complications.heartrate."
                                     "HeartrateComplicationProviderService",
                     primaryProviderType="SHORT_TEXT")),
    dict(id=3, name="bottom_right", display="Bottom right", start=100, end=170,
         label_angle=117, label_rot=-63, icon_angle=90, style="dot",
         gradient=(["#FF3CBE5A", "#FFC8C828", "#FFDE5A28", "#FFD6323C", "#FF963CDC"],
                   [0, 0.25, 0.5, 0.75, 1]),
         text="#FF2CC46C", icon_tint="#FFE0B23A",
         policy=dict(defaultSystemProvider="EMPTY", defaultSystemProviderType="RANGED_VALUE",
                     primaryProvider="com.samsung.android.watch.weather/"
                                     "com.samsung.android.watch.weather.complication."
                                     "UvIndexComplicationService",
                     primaryProviderType="RANGED_VALUE")),
]

SEGMENTS = 22


def arc(start, end, stroke, end_expr=None, indent="        "):
    span_attrs = dict(centerX=f(C), centerY=f(C), width=f(2 * R), height=f(2 * R),
                      startAngle=f(start), endAngle=f(end))
    inner = stroke
    if end_expr:
        inner += f'\n{indent}  <Transform target="endAngle" value={quoteattr(end_expr)}/>'
    return f"{indent}<Arc {a(**span_attrs)}>\n{indent}  {inner}\n{indent}</Arc>"


def stroke(color, cap="ROUND", dash=None, gradient=None, start=0, end=360, thickness=ARC_W):
    attrs = dict(color=color, thickness=f(thickness), cap=cap)
    if dash:
        attrs["dashIntervals"] = dash
    if not gradient:
        return f"<Stroke {a(**attrs)}/>"
    colors, positions = gradient
    grad = a(centerX=f(C), centerY=f(C), startAngle=f(start), endAngle=f(end),
             colors=" ".join(colors), positions=" ".join(f(p) for p in positions))
    return f"<Stroke {a(**attrs)}><SweepGradient {grad}/></Stroke>"


def frac_expr(kind):
    if kind == "RANGED_VALUE":
        return ("clamp(([COMPLICATION.RANGED_VALUE_VALUE] - [COMPLICATION.RANGED_VALUE_MIN]) / "
                "([COMPLICATION.RANGED_VALUE_MAX] - [COMPLICATION.RANGED_VALUE_MIN]), 0, 1)")
    return ("clamp([COMPLICATION.GOAL_PROGRESS_VALUE] / "
            "[COMPLICATION.GOAL_PROGRESS_TARGET_VALUE], 0, 1)")


def dash_pattern(s):
    seg_len = 2 * math.pi * R * (s["end"] - s["start"]) / 360 / SEGMENTS
    on = seg_len * 0.5
    return f"{f(on)} {f(seg_len - on)}"


def slot_track(s):
    if s["style"] == "dot":
        return arc(s["start"], s["end"],
                   stroke("#FFFFFFFF", cap="ROUND", gradient=s["gradient"],
                          start=s["start"], end=s["end"]))
    dash = dash_pattern(s) if s["style"] == "segments" else None
    cap = "BUTT" if dash else "ROUND"
    return arc(s["start"], s["end"], stroke(s["track"], cap=cap, dash=dash))


def slot_value(s, kind):
    span = s["end"] - s["start"]
    frac = frac_expr(kind)
    if s["style"] == "dot":
        knob_x, knob_y = C - 9.5, C - R - 9.5
        return (f'        <Group {a(name=s["name"] + "_knob", x=0, y=0, width=SIZE, height=SIZE, pivotX=0.5, pivotY=0.5)}>\n'
                f'          <Transform target="angle" value={quoteattr(f"{s["start"]} + {span} * {frac}")}/>\n'
                f'          <PartDraw {a(x=0, y=0, width=SIZE, height=SIZE)}>\n'
                f'            <Ellipse {a(x=f(knob_x), y=f(knob_y), width=19, height=19)}>\n'
                f'              <Fill color="#FFE6E6E6"/>\n'
                f'            </Ellipse>\n'
                f'          </PartDraw>\n'
                f'        </Group>')
    dash = dash_pattern(s) if s["style"] == "segments" else None
    cap = "BUTT" if dash else "ROUND"
    # endAngle starts equal to startAngle and is driven by the value.
    return (f'        <PartDraw {a(x=0, y=0, width=SIZE, height=SIZE)}>\n'
            + arc(s["start"], s["start"], stroke(s["fill"], cap=cap, dash=dash),
                  end_expr=f"{s['start']} + {span} * {frac}", indent="          ")
            + "\n        </PartDraw>")


def slot_label(s):
    x, y = polar(s["label_angle"], LABEL_R)
    w, h = 110, 32
    return (f'        <PartText {a(x=round(x - w / 2), y=round(y - h / 2), width=w, height=h, pivotX=0.5, pivotY=0.5, angle=s["label_rot"])}>\n'
            f'          <Text align="CENTER" ellipsis="TRUE">\n'
            f'            <Font {a(family=FONT_SEMI, size=22, color=s["text"])}>\n'
            f'              <Template>%s<Parameter expression="[COMPLICATION.TEXT]"/></Template>\n'
            f'            </Font>\n'
            f'          </Text>\n'
            f'        </PartText>')


def slot_icon(s):
    x, y = polar(s["icon_angle"], ICON_R)
    return (f'        <PartImage {a(x=round(x - ICON / 2), y=round(y - ICON / 2), width=ICON, height=ICON, tintColor=s["icon_tint"])}>\n'
            f'          <Image resource="[COMPLICATION.MONOCHROMATIC_IMAGE]"/>\n'
            f'        </PartImage>')


def complication_slot(s):
    track = f'        <PartDraw {a(x=0, y=0, width=SIZE, height=SIZE)}>\n{slot_track(s)}\n        </PartDraw>'
    parts = []
    for kind in ("RANGED_VALUE", "GOAL_PROGRESS"):
        parts.append(f'      <Complication type="{kind}">\n{track}\n{slot_value(s, kind)}\n'
                     f'{slot_label(s)}\n{slot_icon(s)}\n      </Complication>')
    # SHORT_TEXT has no value: draw the track (or the full gradient) only.
    parts.append(f'      <Complication type="SHORT_TEXT">\n{track}\n{slot_label(s)}\n{slot_icon(s)}\n      </Complication>')
    # The runtime clips slot content to the BoundingArc's box, so the arc must
    # span the whole face or the outer half of the stroke and the icons vanish.
    bounding = a(centerX=f(C), centerY=f(C), width=SIZE, height=SIZE, thickness=60,
                 startAngle=f(s["start"] - 6), endAngle=f(s["end"] + 6), isRoundEdge="TRUE")
    return (f'    <ComplicationSlot {a(slotId=s["id"], name=s["name"], displayName=s["display"], **SLOT_TAP_RECT, supportedTypes="RANGED_VALUE GOAL_PROGRESS SHORT_TEXT", isCustomizable="TRUE")}>\n'
            f'      <Variant mode="AMBIENT" target="alpha" value="0"/>\n'
            f'      <DefaultProviderPolicy {a(**s["policy"])}/>\n'
            f'      <BoundingArc {bounding}/>\n'
            + "\n".join(parts) + "\n    </ComplicationSlot>")


# --- Weather ----------------------------------------------------------------
WEATHER_NAMES = ["unknown", "clear", "cloudy", "fog", "heavy_rain", "heavy_snow", "rain",
                 "snow", "sunny", "thunderstorm", "sleet", "light_snow", "light_rain",
                 "mist", "partly_cloudy", "windy"]
DAY_NIGHT = {"clear", "sunny", "partly_cloudy"}


def bitmap_fonts():
    out = ["  <BitmapFonts>"]
    for variant in ("day", "night"):
        out.append(f'    <BitmapFont name="weather_{variant}">')
        for i, n in enumerate(WEATHER_NAMES):
            res = f"wx_{n}"
            if n in DAY_NIGHT:
                res = "wx_clear_" + variant if n in ("clear", "sunny") else f"wx_{n}_{variant}"
            tag = "Character" if i < 10 else "Word"
            out.append(f'      <{tag} {a(name=i, resource=res, width=96, height=96)}/>')
        out.append("    </BitmapFont>")
    # AOD time digits, rendered by tools/make-time-glyphs.py. All ten digit
    # cells must have the same size, or Samsung's runtime refuses to offload
    # the clock ("DigitalClock does not have uniform atlas").
    for name, drawn in ((AOD_FONT, "0123456789:"), (AOD_FONT_ZERO, "0"), (AOD_FONT_NO_ZERO, "123456789:")):
        out.append(f'    <BitmapFont name="{name}">')
        for d in range(10):
            res = f"time_{d}" if str(d) in drawn else "time_blank"
            out.append(f'      <Character {a(name=d, resource=res, width=AOD_DIGIT_W, height=AOD_CELL_H)}/>')
        res = "time_colon" if ":" in drawn else "time_blank_colon"
        out.append(f'      <Character {a(name=":", resource=res, width=AOD_COLON_W, height=AOD_CELL_H)}/>')
        out.append("    </BitmapFont>")
    out.append("  </BitmapFonts>")
    return "\n".join(out)


def weather_icon(prefix, x, y, size, indent):
    cond = f"[WEATHER.{prefix}CONDITION]"
    is_day = f"[WEATHER.{prefix}IS_DAY]"
    expr = f"{cond} &gt;= 0 &amp;&amp; {cond} &lt;= 15 ? {cond} : 0"

    def part(variant):
        return (f'{indent}    <PartText {a(x=f(x), y=f(y), width=size, height=size)}>\n'
                f'{indent}      <Text align="CENTER">\n'
                f'{indent}        <BitmapFont {a(family="weather_" + variant, size=size)}>\n'
                f'{indent}          <Template>%s<Parameter expression="{expr}"/></Template>\n'
                f'{indent}        </BitmapFont>\n'
                f'{indent}      </Text>\n'
                f'{indent}    </PartText>')
    return (f'{indent}<Condition>\n'
            f'{indent}  <Expressions><Expression name="day">{is_day}</Expression></Expressions>\n'
            f'{indent}  <Compare expression="day">\n{part("day")}\n{indent}  </Compare>\n'
            f'{indent}  <Default>\n{part("night")}\n{indent}  </Default>\n'
            f'{indent}</Condition>')


def forecast_column(n, cx):
    # WFF has no per-hour feels-like source; the label is the plain forecast
    # temperature for that hour, in the user's preferred unit.
    icon = 40
    ind = "            "
    return (f'      <Group {a(name=f"forecast_{n}", x=round(cx - 40), y=290, width=80, height=74)}>\n'
            f'        <Condition>\n'
            f'          <Expressions><Expression name="avail">[WEATHER.HOURS.{n}.IS_AVAILABLE]</Expression></Expressions>\n'
            f'          <Compare expression="avail">\n'
            f'{weather_icon(f"HOURS.{n}.", 20, 0, icon, ind)}\n'
            f'            <PartText {a(x=0, y=46, width=80, height=26)}>\n'
            f'              <Text align="CENTER">\n'
            f'                <Font {a(family=FONT_SEMI, size=21, color=DIM_TEXT)}>\n'
            f'                  <Template>%s°<Parameter expression="[WEATHER.HOURS.{n}.TEMPERATURE]"/></Template>\n'
            f'                </Font>\n'
            f'              </Text>\n'
            f'            </PartText>\n'
            f'          </Compare>\n'
            f'        </Condition>\n'
            f'      </Group>')


# Current weather: icon plus the feels-like temperature on its right. WFF has
# no feels-like data source (only WEATHER.TEMPERATURE), so the value comes from
# Samsung Weather's feels-like complication bound to a small text-only slot.
WX_ICON_X = 168
FEELS_SLOT = dict(id=4, name="feels_like", display="Next to weather icon",
                  x=WX_ICON_X + 54, y=58, width=96, height=44,
                  policy=dict(defaultSystemProvider="EMPTY", defaultSystemProviderType="SHORT_TEXT",
                              primaryProvider="com.samsung.android.watch.weather/"
                                              "com.samsung.android.watch.weather.complication."
                                              "FeelsLikeTempComplicationService",
                              primaryProviderType="SHORT_TEXT"))


def feels_like_slot():
    s = FEELS_SLOT
    w, h = s["width"], s["height"]
    return f"""    <ComplicationSlot {a(slotId=s["id"], name=s["name"], displayName=s["display"], **SLOT_TAP_RECT, supportedTypes="SHORT_TEXT", isCustomizable="TRUE")}>
      <Variant mode="AMBIENT" target="alpha" value="0"/>
      <DefaultProviderPolicy {a(**s["policy"])}/>
      <BoundingBox {a(x=s["x"], y=s["y"], width=w, height=h)}/>
      <Complication type="SHORT_TEXT">
        <PartText {a(x=s["x"], y=s["y"], width=w, height=h)}>
          <Text align="START" ellipsis="TRUE">
            <Font {a(family=FONT_SEMI, size=26, color="#FFD0D4D6")}>
              <Template>%s<Parameter expression="[COMPLICATION.TEXT]"/></Template>
            </Font>
          </Text>
        </PartText>
      </Complication>
    </ComplicationSlot>"""


# --- Assembly ---------------------------------------------------------------
def seconds_ring():
    d = 2 * RING_R
    ring = dict(centerX=f(C), centerY=f(C), width=f(d), height=f(d))
    dot_r = 3.2
    dot_y = C - RING_R - dot_r
    return f"""    <Group {a(name="seconds_ring", x=0, y=0, width=SIZE, height=SIZE)}>
      <PartDraw {a(x=0, y=0, width=SIZE, height=SIZE)}>
        <Arc {a(**ring, startAngle=0, endAngle=360)}>
          <Stroke {a(color="#FF1B2023", thickness=RING_W)}/>
        </Arc>
        <Arc {a(**ring, startAngle=0, endAngle=0)}>
          <Stroke {a(color="#FF8E9AA1", thickness=RING_W, cap="ROUND")}/>
          <Transform target="endAngle" value="[SECOND] * 6"/>
        </Arc>
      </PartDraw>
      <Group {a(name="seconds_marker", x=0, y=0, width=SIZE, height=SIZE, pivotX=0.5, pivotY=0.5)}>
        <Transform target="angle" value="[SECOND] * 6"/>
        <PartDraw {a(x=0, y=0, width=SIZE, height=SIZE)}>
          <Ellipse {a(x=f(C - dot_r), y=f(dot_y), width=f(2 * dot_r), height=f(2 * dot_r))}>
            <Fill color="#FFE8ECEE"/>
          </Ellipse>
        </PartDraw>
      </Group>
    </Group>"""


# --- Seconds style (user option) ------------------------------------------
# "ring": HH:mm plus the 1 Hz ring at the edge (default).
# "digits": HH:mm:ss, seconds smaller and dimmer, no ring.
# Labels are string resources (values/ and values-pl/); the runtime resolves
# displayName as a resource name.
SECONDS_CONFIG = "seconds_style"
TIME_BOX = dict(x=25, y=160, width=400, height=124)
SEC_SIZE = 50
SEC_COLOR = "#FFA3ABB0"
MAIN_DIGITS_SIZE = 92

# --- Hour format (user option) ---------------------------------------------
# "24h": 00 to 23 with a leading zero (default). "12h": 1 to 12 without one,
# with an AM/PM marker in interactive mode.
# The interactive clock depends on both options. It reads this one with a
# Condition inside the seconds_style ListOption, because Samsung's runtime
# (2.0.32) breaks on a ListConfiguration inside a ListOption: changing the
# outer option adds the inner node to the map of all ListConfigurations while
# the runtime iterates over that map, and nodes are never removed from it.
HOUR_CONFIG = "hour_format"
# With the seconds after it, a one-digit hour would leave the line far right
# of centre, so the whole 12 h line moves left.
DIGITS_12H_DX = -20
AMPM_SIZE = 22
AMPM_W, AMPM_H = 44, 32


def user_configurations():
    return f"""  <UserConfigurations>
    <ListConfiguration {a(id=SECONDS_CONFIG, displayName="seconds_style_label", screenReaderText="seconds_style_label", defaultValue="ring")}>
      <ListOption {a(id="ring", displayName="seconds_style_ring", screenReaderText="seconds_style_ring")}/>
      <ListOption {a(id="digits", displayName="seconds_style_digits", screenReaderText="seconds_style_digits")}/>
    </ListConfiguration>
    <ListConfiguration {a(id=HOUR_CONFIG, displayName="hour_format_label", screenReaderText="hour_format_label", defaultValue="24h")}>
      <ListOption {a(id="24h", displayName="hour_format_24h", screenReaderText="hour_format_24h")}/>
      <ListOption {a(id="12h", displayName="hour_format_12h", screenReaderText="hour_format_12h")}/>
    </ListConfiguration>
  </UserConfigurations>"""


def time_format(hour_format):
    # "h" is the hour without a leading zero.
    return dict(format="h:mm" if hour_format == "12" else "hh:mm", hourFormat=hour_format)


def clock_hhmm(hour_format):
    return f"""        <DigitalClock {a(**TIME_BOX)}>
          <TimeText {a(**time_format(hour_format), align="CENTER", x=0, y=0, width=TIME_BOX["width"], height=TIME_BOX["height"])}>
            <Font {a(family=FONT_LIGHT, size=108, color=TIME_COLOR)}/>
          </TimeText>
        </DigitalClock>"""


def clock_hhmmss(hour_format):
    # HH:mm is right-aligned to a fixed edge and the seconds start just after
    # it. Text is vertically centred in its box, so with Outfit's metrics
    # (ascent 1.0, descent 0.26 em) the baseline sits 0.37 em below the box
    # centre; the seconds box is shifted down to share the HH:mm baseline.
    w, h = TIME_BOX["width"], TIME_BOX["height"]
    split = 285                      # right edge of HH:mm in clock coordinates
    gap = 10
    sec_dy = round(0.37 * (MAIN_DIGITS_SIZE - SEC_SIZE))
    box = dict(TIME_BOX)
    if hour_format == "12":
        box["x"] += DIGITS_12H_DX
    return f"""        <DigitalClock {a(**box)}>
          <TimeText {a(**time_format(hour_format), align="END", x=0, y=0, width=split, height=h)}>
            <Font {a(family=FONT_LIGHT, size=MAIN_DIGITS_SIZE, color=TIME_COLOR)}/>
          </TimeText>
          <TimeText {a(format="ss", align="START", x=split + gap, y=sec_dy, width=w - split - gap, height=h)}>
            <Font {a(family=FONT_LIGHT, size=SEC_SIZE, color=SEC_COLOR)}/>
          </TimeText>
        </DigitalClock>"""


def ampm_marker(x, center_y):
    def part(text):
        return (f'            <PartText {a(x=x, y=round(center_y - AMPM_H / 2), width=AMPM_W, height=AMPM_H)}>\n'
                f'              <Text align="START">\n'
                f'                <Font {a(family=FONT_SEMI, size=AMPM_SIZE, color=DIM_TEXT)}>{text}</Font>\n'
                f'              </Text>\n'
                f'            </PartText>')
    # Literal AM/PM: [AMPM_STRING] is localized and may be wider than the box.
    return f"""        <Condition>
          <Expressions><Expression name="pm">[AMPM_STATE] == 1</Expression></Expressions>
          <Compare expression="pm">
{part("PM")}
          </Compare>
          <Default>
{part("AM")}
          </Default>
        </Condition>"""


def by_hour_format(clock_24h, clock_12h, marker):
    return f"""          <Condition>
            <Expressions><Expression name="is_12h">[CONFIGURATION.{HOUR_CONFIG}] == "12h"</Expression></Expressions>
            <Compare expression="is_12h">
              <Group {a(name="time_12h", x=0, y=0, width=SIZE, height=SIZE)}>
{shift_right(clock_12h, 8)}
{shift_right(marker, 8)}
              </Group>
            </Compare>
            <Default>
{shift_right(clock_24h, 6)}
            </Default>
          </Condition>"""


def time_and_seconds():
    # Marker position. Ring: level with the middle of the digits, between the
    # rotated labels of the two right-hand arcs; the widest 12 h time (10:00)
    # ends at x=364. Digits: above the seconds, level with the top of HH:mm.
    ring = by_hour_format(clock_hhmm("24"), clock_hhmm("12"), ampm_marker(374, 224))
    digits = by_hour_format(clock_hhmmss("24"), clock_hhmmss("12"),
                            ampm_marker(320 + DIGITS_12H_DX, 199))
    return f"""    <ListConfiguration {a(id=SECONDS_CONFIG)}>
      <ListOption id="ring">
        <Group {a(name="time_ring_mode", x=0, y=0, width=SIZE, height=SIZE)}>
          <Variant mode="AMBIENT" target="alpha" value="0"/>
{seconds_ring()}
{ring}
        </Group>
      </ListOption>
      <ListOption id="digits">
        <Group {a(name="time_digits_mode", x=0, y=0, width=SIZE, height=SIZE)}>
          <Variant mode="AMBIENT" target="alpha" value="0"/>
{digits}
        </Group>
      </ListOption>
    </ListConfiguration>"""


def active_group():
    return f"""    <Group {a(name="active", x=0, y=0, width=SIZE, height=SIZE)}>
      <Variant mode="AMBIENT" target="alpha" value="0"/>
      <Group {a(name="current_weather", x=WX_ICON_X, y=56, width=48, height=48)}>
        <Condition>
          <Expressions><Expression name="avail">[WEATHER.IS_AVAILABLE]</Expression></Expressions>
          <Compare expression="avail">
{weather_icon("", 0, 0, 48, "            ")}
          </Compare>
        </Condition>
      </Group>
      <PartText {a(name="date", x=75, y=113, width=300, height=50)}>
        <Text align="CENTER">
          <Font {a(family=FONT_SEMI, size=38, color="#FF1D8DB8")}>
            <Upper><Template>%s<Parameter expression="[DAY_OF_WEEK_S]"/></Template></Upper>
          </Font>
          <Font {a(family=FONT_LIGHT, size=38, color="#FFD2D6D8")}>
            <Template> %s<Parameter expression="[DAY]"/></Template>
          </Font>
        </Text>
      </PartText>
{chr(10).join(forecast_column(n, cx) for n, cx in ((1, 160), (2, 225), (3, 290)))}
    </Group>"""


def ambient_clock(font, hour_format, x=15, width=420):
    return f"""<DigitalClock {a(x=0, y=0, width=SIZE, height=SIZE)}>
  <TimeText {a(format="hh:mm", hourFormat=hour_format, align="CENTER", x=x, y=175, width=width, height=AOD_CELL_H + 4)}>
    <BitmapFont {a(family=font, size=AOD_CELL_H, color=AOD_COLOR)}/>
  </TimeText>
</DigitalClock>"""


def ambient_clock_12h():
    # 12 h without a leading zero, built only from what the offload checker
    # accepts (see ambient_group()). "h:mm" is rejected, and after a rejection
    # the runtime drops offload until the face is loaded again, so it would
    # cost the 24 h setting its offload too. Instead:
    #   1. a clock with a font that has only the 0 draws all the zeros,
    #   2. a black rectangle covers the cell of the hour's tens digit,
    #   3. a clock with a font without the 0 draws all the other characters.
    # The tens digit of a 12 h hour is 0 or 1, so the only zero under the
    # rectangle is the leading one. The checker allows two clocks with one hour
    # and one minute each, and what is between them is a frozen bitmap.
    # hh_10 and hh_1 are no way out: the runtime ignores hourFormat for them
    # when it draws the clock itself, and offloads hh_1 one cell too far right.
    #
    # The position cannot depend on the hour, so the line is shifted to put
    # one-digit hours as far right of centre as two-digit hours are left of it
    # (at most 24 px).
    shift = -23
    width = 360
    x = round(C - width / 2) + shift
    text_x = round(C - (4 * AOD_DIGIT_W + AOD_COLON_W) / 2) + shift
    margin = 4
    mask_w, mask_h = AOD_DIGIT_W + margin, AOD_CELL_H + 2 * margin
    return f"""<Group {a(name="ambient_12h", x=0, y=0, width=SIZE, height=SIZE)}>
{shift_right(ambient_clock(AOD_FONT_ZERO, "12", x, width), 2)}
  <PartDraw {a(x=text_x - margin, y=173, width=mask_w, height=mask_h)}>
    <Rectangle {a(x=0, y=0, width=mask_w, height=mask_h)}>
      <Fill color="#FF000000"/>
    </Rectangle>
  </PartDraw>
{shift_right(ambient_clock(AOD_FONT_NO_ZERO, "12", x, width), 2)}
</Group>"""


def ambient_group():
    # The AOD time is a DigitalClock with a bitmap font, so that Samsung's
    # runtime can hand it to the display offload hardware (the watch then
    # keeps the time on screen with the application processor asleep). Its
    # offload checker (runtime 2.0.32) accepts only a DigitalClock/AnalogClock
    # that is visible in ambient, and rejects a clock that:
    #   - uses a TrueType Font instead of a BitmapFont ("no font atlas"),
    #   - has digits 0-9 of different cell sizes ("no uniform atlas"),
    #   - shows seconds or a hour/minute without a leading zero (h, m, s),
    #   - has a Transform, Gyro, Localization, mask or a rotated parent,
    #   - has a font color or ancestor alpha below 255 in ambient,
    #   - has a text box smaller than the rendered text.
    # Everything else visible in ambient is frozen into the offload
    # background bitmap, so nothing else may change while in AOD.
    # Samsung runtime 2.0.32 ignores the <Outline> text decoration (nothing is
    # drawn with a transparent or black fill), so AOD uses thin filled digits.
    # The position is on the TimeText, with the DigitalClock covering the whole
    # screen: the first layout the runtime sends after the face is selected
    # places the time relative to the DigitalClock without adding its offset
    # (it is added only from the next refresh on), which put the time at the
    # top edge of the screen until then.
    return f"""    <Group {a(name="ambient", x=0, y=0, width=SIZE, height=SIZE, alpha=0)}>
      <Variant mode="AMBIENT" target="alpha" value="255"/>
      <ListConfiguration {a(id=HOUR_CONFIG)}>
        <ListOption id="24h">
{shift_right(ambient_clock(AOD_FONT, "24"), 10)}
        </ListOption>
        <ListOption id="12h">
{shift_right(ambient_clock_12h(), 10)}
        </ListOption>
      </ListConfiguration>
    </Group>"""


def main():
    xml = f"""<?xml version="1.0" encoding="utf-8"?>
<!-- Generated by tools/gen-watchface.py. Edit the generator, not this file. -->
<WatchFace width="{SIZE}" height="{SIZE}">
  <Metadata key="CLOCK_TYPE" value="DIGITAL"/>
  <Metadata key="PREVIEW_TIME" value="19:43:07"/>
{user_configurations()}
{bitmap_fonts()}
  <Scene backgroundColor="#FF000000">
{time_and_seconds()}
{active_group()}
{chr(10).join(complication_slot(s) for s in SLOTS)}
{feels_like_slot()}
{ambient_group()}
  </Scene>
</WatchFace>
"""
    OUT.write_text(xml)
    print(f"wrote {OUT.relative_to(ROOT)} ({len(xml)} bytes)")


if __name__ == "__main__":
    main()
