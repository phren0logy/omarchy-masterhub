#!/bin/bash
# Install omarchy-masterhub for this user (no root needed).
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"

command -v masterhubd >/dev/null || echo "note: OpenMasterHUB (masterhubd) is not installed" >&2
python3 -c 'import tomlkit' 2>/dev/null || { echo "needs python-tomlkit: omarchy pkg add python-tomlkit" >&2; exit 1; }

mkdir -p ~/.local/bin ~/.config/omarchy/themed
ln -sfn "$here/bin/omarchy-masterhub-apply" ~/.local/bin/omarchy-masterhub-apply
for t in openmasterhub.toml.tpl openmasterhub-app.json.tpl; do ln -sfn "$here/themed/$t" ~/.config/omarchy/themed/$t; done
for hook in theme-set font-set; do
  mkdir -p ~/.config/omarchy/hooks/$hook.d
  ln -sfn "$here/hooks/$hook.d/50-openmasterhub" ~/.config/omarchy/hooks/$hook.d/50-openmasterhub
done
echo "installed; it applies on the next theme or font switch, or now with: omarchy-masterhub-apply"
