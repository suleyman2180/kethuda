#!/usr/bin/env bash
# Removes only the installation owned by install.sh. No system paths touched.
set -euo pipefail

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

if [[ -e "$INSTALL_ROOT" || -L "$INSTALL_ROOT" ]]; then
    owned_root || fail "Mevcut $INSTALL_ROOT başka kuruluma ait; korunuyor."
fi
if [[ -e "$LAUNCHER" || -L "$LAUNCHER" ]]; then
    if ! owned_root || [[ ! -L "$LAUNCHER" || "$(readlink "$LAUNCHER")" != "$ENTRY" ]]; then
        fail "Mevcut $LAUNCHER bu kurulumun bağlantısı değil; korunuyor."
    fi
fi
[[ ! -L "$VENV" ]] || fail "Sanal ortam sembolik bağlantı; korunuyor."

if [[ -L "$LAUNCHER" ]]; then
    rm -- "$LAUNCHER" || fail "Komut bağlantısı kaldırılamadı."
fi
if owned_root; then
    if [[ -d "$VENV" ]]; then
        rm -rf -- "$VENV" || fail "Sanal ortam kaldırılamadı."
    fi
    rm -- "$MARKER" || fail "Kurulum kaydı kaldırılamadı."
    # Preserve files not created by this installer.
    rmdir -- "$INSTALL_ROOT" 2>/dev/null || echo "Dizindeki diğer dosyalar korundu."
fi

echo "Kullanıcı kurulumu kaldırıldı (veya zaten yok). Sistem bağlantıları değiştirilmedi."
echo "Yapılandırma, geçmiş ve günlükler varsayılan olarak korunur."
SIL_VERI=""
read -r -p "KETHUDA kullanıcı verileri de kalıcı olarak silinsin mi? [e/H]: " SIL_VERI || true
if [[ "$SIL_VERI" =~ ^[eE]$ ]]; then
    for path in "$HOME/.config/kethuda" "$HOME/.local/share/kethuda" "$HOME/.local/state/kethuda"; do
        if [[ -L "$path" ]]; then
            echo "Sembolik bağlantı korunuyor: $path"
        elif [[ -d "$path" ]]; then
            rm -rf -- "$path" || fail "Veri silinemedi: $path"
        fi
    done
    echo "Onaylanan kullanıcı verileri temizlendi."
else
    echo "Kullanıcı verileri korundu."
fi
