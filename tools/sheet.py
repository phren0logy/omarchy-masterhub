"""Draw every stock (or given) theme's hub colours as an SVG sheet: python3 tools/sheet.py OUT.svg [THEME_DIR...]"""
import pathlib, subprocess, sys, tomllib
from importlib.machinery import SourceFileLoader
here = pathlib.Path(__file__).resolve().parent.parent
m = SourceFileLoader('apply', str(here / 'bin/omarchy-masterhub-apply')).load_module()
fam = subprocess.run(['omarchy', 'font', 'current'], capture_output=True, text=True).stdout.strip()
themes = [pathlib.Path(a) for a in sys.argv[2:]] or sorted(pathlib.Path('/usr/share/omarchy/themes').iterdir())
K, G, RH = 72, 6, 86
labels = {"media": "Media", "audio": "Volume", "obs": "OBS", "sessions": "Claude", "profiles": "Profile", "navigation": "Page", "general": "Cmd"}
W = 170 + 7 * (K + G) + 80
out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{len(themes) * RH + 10}" font-family="{fam}" font-weight="bold">']
for row, t in enumerate(themes):
    plan = tomllib.loads(m.render(m.template_text(), tomllib.loads((t / 'colors.toml').read_text())))
    roles, texts, fb, _ = m.key_colours(plan)
    led = m.led_colour(t, plan)
    y = 6 + row * RH
    out.append(f'<rect x="0" y="{y - 4}" width="{W}" height="{RH}" fill="{plan["palette"]["background"]}"/>')
    out.append(f'<text x="8" y="{y + K / 2 + 5}" font-size="14" fill="{plan["palette"]["foreground"]}">{t.name}</text>')
    for i, r in enumerate(m.ROLES):
        x = 170 + i * (K + G)
        out.append(f'<rect x="{x}" y="{y}" width="{K}" height="{K}" rx="8" fill="{roles[r]}"/>')
        out.append(f'<text x="{x + K / 2}" y="{y + K / 2 + 5}" font-size="14" text-anchor="middle" fill="{texts[r]}">{labels[r]}</text>')
        if r in fb:
            out.append(f'<text x="{x + 5}" y="{y + 14}" font-size="13" fill="{texts[r]}">*</text>')
    out.append(f'<circle cx="{170 + 7 * (K + G) + 36}" cy="{y + K / 2}" r="22" fill="{led}"/>')
out.append('</svg>')
pathlib.Path(sys.argv[1]).write_text('\n'.join(out))
