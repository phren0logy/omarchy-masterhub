#!/bin/bash
# Install omarchy-masterhub for this user. The fan part needs root: see --fan.
#   ./install.sh         user part: command, template, hooks (no root)
#   ./install.sh --fan   print the two root commands for the fan, to run yourself
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"

if [[ ${1:-} == --fan ]]; then
  cat <<CMD
sudo install -m 0644 "$here/system/omarchy-masterhub-fan@.service" /etc/systemd/system/
sed "s/@USER@/$USER/g" "$here/system/50-omarchy-masterhub-fan.rules.in" | sudo tee /etc/polkit-1/rules.d/50-omarchy-masterhub-fan.rules >/dev/null
sudo systemctl daemon-reload
CMD
  exit 0
fi

command -v masterhubd >/dev/null || echo "note: OpenMasterHUB (masterhubd) is not installed" >&2
python3 -c 'import tomlkit' 2>/dev/null || { echo "needs python-tomlkit: omarchy pkg add python-tomlkit" >&2; exit 1; }

mkdir -p ~/.local/bin ~/.config/omarchy/themed
ln -sfn "$here/bin/omarchy-masterhub-apply" ~/.local/bin/omarchy-masterhub-apply
ln -sfn "$here/themed/openmasterhub.toml.tpl" ~/.config/omarchy/themed/openmasterhub.toml.tpl
for hook in theme-set font-set post-boot; do
  mkdir -p ~/.config/omarchy/hooks/$hook.d
  ln -sfn "$here/hooks/$hook.d/50-openmasterhub" ~/.config/omarchy/hooks/$hook.d/50-openmasterhub
done
echo "installed; it applies on the next theme or font switch, or now with: omarchy-masterhub-apply"
