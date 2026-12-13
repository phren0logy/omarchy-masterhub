# omarchy-masterhub

Colours a Cooler Master MasterHUB from your [Omarchy](https://omarchy.org) theme. It works through
[OpenMasterHUB](https://github.com/hoxton314/openmasterhub), the open-source driver for the hub.
Every time you switch themes or fonts, it updates:

- **the LEDs:** the Base strip, knobs and faders;
- **the key backgrounds and labels**, coloured by what each key does (see below);
- **the dial** (the rotary encoder's screen);
- **the label font**, which becomes your Omarchy font;
- **the status colours** a tool can light the Base with: Omarchy's red, green and blue meanings,
  in the theme's own shades;
- **the OpenMasterHUB app window**, through an app theme called "Omarchy".

Every colour comes from the theme. Nothing is hand-picked.

![Key and LED colours for the 24 stock Omarchy themes](docs/stock-themes.png)

This project only covers the hub. Theme colour for the Framework Desktop's ARGB fan is coming to
Omarchy itself in [omacom/omarchy#4593](https://github.com/omacom/omarchy/pull/4593).

## Requirements

- Omarchy
- OpenMasterHUB, with `masterhubd` running (AUR: `openmasterhub-bin`)
- `python-tomlkit` (`omarchy pkg add python-tomlkit`)

## Install

```sh
git clone https://github.com/phren0logy/omarchy-masterhub ~/github/omarchy-masterhub
~/github/omarchy-masterhub/install.sh
omarchy-masterhub-apply        # colour the hub now instead of waiting for the next theme switch
```

`install.sh` needs no root. It links:
- the commands into `~/.local/bin` and an optional service into `~/.config/systemd/user`;
- two templates into `~/.config/omarchy/themed/`;
- a `theme-set` hook and a `font-set` hook into `~/.config/omarchy/hooks/`.

Run `./install.sh --remove` to remove only links owned by this checkout.
Your current colours and OpenMasterHUB installation stay in place.

## Optional lock privacy, night lighting and theme browser

Run `./install.sh` again after updating. It links the desktop command and user
service. Enable the watcher in your Omarchy session with:

```sh
systemctl --user daemon-reload
systemctl --user enable --now omarchy-masterhub-desktop.service
```

- **Lock privacy** checks Hyprland every 200 ms, using the same monitor flags as
  `omarchy-hyprland-session-locked`. A lock or unreadable lock state blanks the
  screens, switches off the LEDs and captures the controls, including pending
  agent questions. Unlock and release any held buttons to return to the board.
  This is a convenience for a shared desk. Polling takes time, and if the watcher
  disconnects, the daemon releases its controls until it reconnects.
- **Night lighting** follows `omarchy-toggle-nightlight --status` within about
  four seconds. Screens share one temporary level capped at 20%, and LED zones
  are capped at 12%, respecting lower global and profile levels. Higher-priority
  clients can take over LEDs. Daytime settings stay in the config.

### Preview a theme

The browser needs `python-cairo`, `python-gobject` and `gdk-pixbuf2`. Run
`omarchy-masterhub-desktop preview` or bind that command to a key. To add
**Themes** to the third slot in **Desktop › More**, run
`omarchy-masterhub-desktop install-key`. It requires that folder and a free slot.

Turn the dial or use **Prev** and **Next** to browse installed themes with a
`colors.toml`. The keys show sample labels and the LEDs show the theme colours.
**Reset** returns to the starting selection. Press the dial or **Review** to
review, then press **Apply** at bottom right to run `omarchy-theme-set` for the
whole desktop. Turning the dial cancels confirmation. Press **Exit** at top left
or wait 45 seconds to leave without applying. Locking or losing the dial or keys
to another client also ends the preview.

Before removing the install links, undo the optional setup:

```sh
omarchy-masterhub-desktop remove-key
systemctl --user disable --now omarchy-masterhub-desktop.service
```

The desktop tests exercise lock signals, brightness and preview input without
changing your session. With `masterhubd` installed, they also start an isolated
daemon with `--no-modules` to test claims, rendering and restoration. Set
`MASTERHUBD` to a T3 build to include the T3 simulator tests.

## Optional Omatags suggestion keys

Use an Omatags Omarchy picker with the version 1 `OMATAGS_REVIEW_HELPER`
interface. Support for the CLI's `draft_review` feature alone is insufficient.
The helper needs the same Python packages as the theme browser, a running
`masterhubd` and a readable Hyprland lock state. The desktop watcher is optional.

Run `./install.sh` to link the helper. To enable the top row, save the
helper’s absolute path in the Omatags configuration directory. These
commands preserve an existing helper file.

```sh
config="${XDG_CONFIG_HOME:-$HOME/.config}/omatags"
mkdir -p "$config"
(set -C; printf '%s\n' "$HOME/.local/bin/omarchy-masterhub-omatags" > "$config/review-helper")
```

The next review picks up the change without a new login. If the file already
exists, check its contents before switching helpers. The picker expects one
absolute executable path without arguments. An `OMATAGS_REVIEW_HELPER`
override in the running Omarchy shell takes priority. To disable the helper,
remove its file and clear any shell override.

When an app opens a focused review with suggestions, **the top row mirrors
Alt+1 through Alt+5**. Each key keeps its number. **+** adds a suggestion to
the staged selection, **On** toggles it back off, and **Fixed** marks a tag
already in the editor. Check the picker for full names when a label is
shortened. Keyboard and mouse changes also update the keys. Use **Enter**
with an empty input to save or **Esc** to discard in the picker. The other
rows and the dial retain their normal actions.

The picker sends only ranked labels, selection flags and a revision to a
private child process. The helper returns numbered toggles. It never opens
the database or reads draft text. Anyone who can see the hub or its live
display feed can see the displayed labels. Losing focus, locking the session,
closing the picker or a higher-priority claim ends the device interaction.
Continue with the keyboard if the hub is unavailable.

For the cross-project test, build the matching Omatags release and run the
following from its checkout. It uses a disposable library, headless Sway and
a simulated hub. Adjust the helper path if you cloned elsewhere.

```sh
OMATAGS_TEST_HELPER="$HOME/github/omarchy-masterhub/tests/omatags_device.py" \
  bash integrations/omarchy/check.sh
```

## Optional T3 Code profile

With a Linux build running `masterhubd --t3`, the board follows the font,
status colours and base colour applied by the existing theme and font hooks.
To show it whenever T3 Code has focus, run:

```sh
omarchy-masterhub-t3 install --dry-run
omarchy-masterhub-t3 install --base Desktop --app com.t3tools.T3Code
```

This adds a single-page profile named `T3 Code` via validated config IPC.
Use `--name` to choose another profile name. The desktop profile remains
intact. With explicit setups, include the profile in your follow or hybrid
setup. Switch focus away and back to activate it.

Run `omarchy-masterhub-t3 remove` before uninstalling the links to remove
the default managed profile. Pass the same `--name` if you customized it.
The command refuses to remove an unrelated profile or one with added keys.

For the optional render checks, set `MASTERHUBD` to the absolute path of
a build with `t3-sim` and run `python3 -B -m unittest discover tests`.
These tests use ImageMagick and each installed stock theme in a temporary
directory. They do not switch your desktop theme.

## How keys are coloured

Each key gets a colour by what it does, not by its position. Someone who relies on colour more
than text can then find the same kind of key in every theme.

| Kind | What counts | Theme colours tried, in order |
|---|---|---|
| media | play/pause, next, previous (actions or media keys) | green, bright green, cyan |
| audio | volume, mute | blue, bright blue, cyan |
| obs | OBS actions | red, bright red, orange |
| sessions | Claude Code sessions | magenta, bright magenta, yellow |
| profiles | profile switching, setup, pin | cyan, bright cyan, yellow |
| navigation | page, folder, back | muted, dark foreground, selection |
| general | everything else | the theme's lighter background |

**How a kind's colour is picked:**
1. Each kind uses the theme's colour as it is, with a light or dark label, whichever reads.
2. The label must read at 4.5:1 or better, the WCAG standard for normal text. If it can't, the
   colour is blended into the theme's darkest background just enough that it does.
3. A blend must also look clearly different from every kind already placed. "Clearly" means a
   minimum distance in OKLab, a colour space built so equal distances look equally different.

If none of a kind's own colours qualify, it tries in turn:
1. the theme's yellow, orange and brown;
2. shades of the accent;
3. shades of the text colour.

That way near-monochrome themes still get seven kinds you can tell apart, by lightness if
nothing else. The choice is fixed: the same theme always gives the same colours.

A key or the dial that shows now-playing gets the theme's lightest text colour, since its text
is drawn over cover art rather than the key colour. Keys that show an image keep it. Widgets that draw their own colours, such as the Claude
session status, keep those.

**LEDs:**
- They use Omarchy's lighting colour: the theme's `keyboard.rgb` if it has one, else its accent.
  A grey colour becomes the theme's blue, as Omarchy does elsewhere.
- That colour is pushed towards full saturation and brightness, because LEDs make pale colours
  look white.
- If the theme defines a border gradient (`hyprland_active_border`), it's spread across the
  knobs and faders. A grey gradient is ignored.

## Your own colours win

If you set a key's colour in the OpenMasterHUB app, theme switches leave it alone. The same
goes for the LEDs, the font, the status colours and the app theme.

The tool records what it wrote last, in `~/.local/state/omarchy-masterhub/written.json`. It only
changes a setting that is unset or still holds that value.

To give a key back to the theme:

```sh
omarchy-masterhub-apply --reset Terminal   # keys whose label contains "Terminal"
omarchy-masterhub-apply --reset            # everything
```

Clearing the colour in the app works too.

## Changing the colours

**For all themes:** copy a template from `themed/` into `~/.config/omarchy/themed/`, replacing
the link, and edit it. Omarchy's template tokens work, such as `{{ accent }}` and
`{{ mix background foreground 30% }}`.

**For one theme:** that theme can ship its own `openmasterhub.toml` or `openmasterhub-app.json`.
Omarchy prefers a file a theme ships over a rendered template.

## Other commands

```sh
omarchy-masterhub-apply --dry-run                 # show what would change
omarchy-masterhub-apply --preview colors.toml     # the colours a palette would give, as JSON
python3 tools/sheet.py out.svg                    # every stock theme's key colours on one sheet
python3 -m unittest discover tests                # tests (checks every stock theme)
```

The log is at `~/.local/state/omarchy-masterhub/apply.log`.

## Limits

- The OpenMasterHUB app reads its themes at startup. After a theme switch, reopen it or press
  **Settings › Appearance › Reload themes**. The hub itself updates straight away.
- The red mute ring on the knobs is fixed in OpenMasterHUB, so it can't follow the theme.

## License

MIT
