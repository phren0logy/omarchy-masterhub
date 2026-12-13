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
- the commands into `~/.local/bin`;
- two templates into `~/.config/omarchy/themed/`;
- a `theme-set` hook and a `font-set` hook into `~/.config/omarchy/hooks/`.

Run `./install.sh --remove` to remove only links owned by this checkout.
Your current colours and OpenMasterHUB installation stay in place.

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
