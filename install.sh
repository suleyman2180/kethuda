#!/usr/bin/env bash
# KETHUDA: user-scoped installation; never modifies system Python or launchers.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
INSTALL_ROOT="$HOME/.local/lib/kethuda"
VENV="$INSTALL_ROOT/venv"
MARKER="$INSTALL_ROOT/.kethuda-install"
MARKER_VALUE="kethuda-user-install-v1"
LAUNCHER="$HOME/.local/bin/kethuda"
ENTRY="$VENV/bin/kethuda"

fail() { printf 'HATA: %s\n' "$*" >&2; exit 1; }
owned_root() {
    [[ -d "$INSTALL_ROOT" && ! -L "$INSTALL_ROOT" && -f "$MARKER" && ! -L "$MARKER" ]] &&
        [[ "$(cat "$MARKER")" == "$MARKER_VALUE" ]]
}
owned_launcher() {
    owned_root && [[ -L "$LAUNCHER" && "$(readlink "$LAUNCHER")" == "$ENTRY" ]]
}

echo "KETHUDA kullanıcı kurulumu"
command -v python3 >/dev/null 2>&1 || fail "Python 3.8+ gerekli."
PY_VER="$(python3 -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')"
[[ "$PY_VER" =~ ^([0-9]+)\.([0-9]+)$ ]] || fail "Python sürümü okunamadı."
(( BASH_REMATCH[1] > 3 || (BASH_REMATCH[1] == 3 && BASH_REMATCH[2] >= 8) )) ||
    fail "Python 3.8 veya üstü gerekli: $PY_VER"

# Refuse foreign files, symlinks, or installation directories before writes.
if [[ -e "$LAUNCHER" || -L "$LAUNCHER" ]]; then
    owned_launcher || fail "Mevcut $LAUNCHER bu kurulumun bağlantısı değil; korunuyor."
fi
if [[ -e "$INSTALL_ROOT" || -L "$INSTALL_ROOT" ]]; then
    owned_root || fail "Mevcut $INSTALL_ROOT bu kurulum tarafından oluşturulmadı."
else
    mkdir -p "$(dirname "$INSTALL_ROOT")"
    mkdir "$INSTALL_ROOT"
    printf '%s\n' "$MARKER_VALUE" > "$MARKER"
fi
[[ ! -L "$VENV" ]] || fail "Sanal ortam sembolik bağlantı; korunuyor."
if [[ ! -x "$VENV/bin/python" ]]; then
    python3 -m venv "$VENV" || fail "Sanal ortam oluşturulamadı. Dağıtımınızda python3-venv gerektiğini kontrol edin."
fi

# Package metadata is the single dependency/version source.
"$VENV/bin/python" -m pip install --upgrade "$SCRIPT_DIR" ||
    fail "İzole paket kurulumu başarısız; sistem Python'una dokunulmadı."
"$VENV/bin/python" -m pip check || fail "Bağımlılık doğrulaması başarısız."
[[ -x "$ENTRY" ]] || fail "Paket giriş noktası oluşmadı."
"$ENTRY" surum || fail "KETHUDA sürüm doğrulaması başarısız."

mkdir -p "$(dirname "$LAUNCHER")"
if [[ -e "$LAUNCHER" || -L "$LAUNCHER" ]]; then
    owned_launcher || fail "Mevcut komut bağlantısı değişti; üzerine yazılmadı."
else
    ln -s "$ENTRY" "$LAUNCHER"
fi

echo "KETHUDA başarıyla kullanıcıya kuruldu: $LAUNCHER"
if [[ ":$PATH:" != *":$HOME/.local/bin:"* ]]; then
    echo 'PATH için: export PATH="$HOME/.local/bin:$PATH"'
fi
echo "Çalıştırmak için: kethuda surum"
