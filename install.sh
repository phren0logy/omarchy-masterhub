#!/bin/bash
# Manage only links belonging to this checkout. The hub and its config stay installed.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
case "${1:-install}" in
  install)
    command -v masterhubd >/dev/null || echo "note: OpenMasterHUB (masterhubd) is not installed" >&2
    python3 -c 'import tomlkit' 2>/dev/null || { echo "needs python-tomlkit: omarchy pkg add python-tomlkit" >&2; exit 1; }
    remove=false ;;
  --remove) remove=true ;;
  *) echo "usage: ./install.sh [--remove]" >&2; exit 2 ;;
esac
manage_link() {
  local src="$here/$1" dest="$HOME/$2"
  if [[ -L "$dest" && "$(readlink "$dest")" == "$src" ]]; then
    if $remove; then rm -- "$dest"; fi
  elif ! $remove; then
    mkdir -p "$(dirname "$dest")"
    ln -sT "$src" "$dest"
  fi
}
for cmd in omarchy-masterhub-apply omarchy-masterhub-t3 omarchy-masterhub-desktop omarchy-masterhub-omatags; do
  manage_link "bin/$cmd" ".local/bin/$cmd"
done
manage_link "systemd/omarchy-masterhub-desktop.service" ".config/systemd/user/omarchy-masterhub-desktop.service"
for t in openmasterhub.toml.tpl openmasterhub-app.json.tpl; do
  manage_link "themed/$t" ".config/omarchy/themed/$t"
done
for hook in theme-set font-set; do
  manage_link "hooks/$hook.d/50-openmasterhub" ".config/omarchy/hooks/$hook.d/50-openmasterhub"
done
if ! $remove; then echo "Installed. Run omarchy-masterhub-apply or switch theme/font."; fi
