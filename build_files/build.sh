#!/bin/bash

set -ouex pipefail

# Copy the contents of system_files/ of the git repo to /
cp -avf "/ctx/system_files"/. /

### Roxyna OS branding (working look, not final brand assets)

# os-release: change what users see, but keep ID / ID_LIKE / VARIANT_ID
# unchanged, because many Bazzite scripts depend on them.
sed -i \
    -e 's|^NAME=.*|NAME="Roxyna OS"|' \
    -e 's|^PRETTY_NAME=.*|PRETTY_NAME="Roxyna OS"|' \
    -e 's|^LOGO=.*|LOGO=roxyna-logo|' \
    -e 's|^ANSI_COLOR=.*|ANSI_COLOR="0;38;2;0;200;255"|' \
    -e 's|^DEFAULT_HOSTNAME=.*|DEFAULT_HOSTNAME="roxyna"|' \
    -e 's|^HOME_URL=.*|HOME_URL="https://github.com/KastrolCZ/roxyna-os"|' \
    -e 's|^DOCUMENTATION_URL=.*|DOCUMENTATION_URL="https://github.com/KastrolCZ/roxyna-os"|' \
    -e 's|^SUPPORT_URL=.*|SUPPORT_URL="https://github.com/KastrolCZ/roxyna-os/issues"|' \
    -e 's|^BUG_REPORT_URL=.*|BUG_REPORT_URL="https://github.com/KastrolCZ/roxyna-os/issues"|' \
    -e 's|^BOOTLOADER_NAME=.*|BOOTLOADER_NAME="Roxyna OS"|' \
    /usr/lib/os-release
echo "Roxyna OS" > /etc/system-release || true

# Default Plasma look & feel (new users get the Roxyna layout)
kwriteconfig6 --file /etc/xdg/kdeglobals --group KDE --key LookAndFeelPackage org.roxyna.desktop

# User-facing texts: welcome app and login banner
YAFTI=/usr/share/yafti/yafti.yml
if [[ -f "${YAFTI}" ]]; then
    sed -i -e 's/^title: .*/title: Roxyna Portal/' -e '/xdg-open/!s/Bazzite/Roxyna OS/g' "${YAFTI}"
fi
MOTD=/usr/share/ublue-os/motd
if [[ -d "${MOTD}" ]]; then
    find "${MOTD}" -type f \( -name 'template*.md' -o -name '*.md' \) \
        -exec sed -i -e '/bazzite\.gg/d' -e 's/Bazzite/Roxyna OS/g' {} +
fi

# fastfetch logo
FF=/usr/share/ublue-os/bazzite/fastfetch.jsonc
if [[ -f "${FF}" ]]; then
    sed -i -e 's|/usr/share/ublue-os/bazzite/logo.txt|/usr/share/ublue-os/roxyna/logo.txt|' "${FF}"
fi

# Icon cache + Plymouth (watermark lives inside the initramfs)
gtk-update-icon-cache -f -t /usr/share/icons/hicolor || true

KVER="$(rpm -q kernel-core --qf '%{VERSION}-%{RELEASE}.%{ARCH}\n' | tail -n1)"
if [[ -n "${KVER}" && -d "/usr/lib/modules/${KVER}" ]]; then
    TMP_OSR="$(mktemp)"
    cp /usr/lib/os-release "${TMP_OSR}"
    sed -Ei -e '/^((OSTREE_)?(IMAGE_)?VERSION|PRETTY_NAME|BUILD_ID|BOOTLOADER_NAME|IMAGE_ID)=/d' /usr/lib/os-release
    DRACUT_NO_XATTR=1 dracut --no-hostonly --kver "${KVER}" --reproducible --add fido2 -f "/usr/lib/modules/${KVER}/initramfs.img" || echo "WARNING: initramfs rebuild failed, boot logo stays as before"
    cp "${TMP_OSR}" /usr/lib/os-release; rm -f "${TMP_OSR}"
    chmod 0600 "/usr/lib/modules/${KVER}/initramfs.img"
fi

### Install packages

# Packages can be installed from any enabled yum repo on the image.
# RPMfusion repos are available by default in ublue main images
# List of rpmfusion packages can be found here:
# https://mirrors.rpmfusion.org/mirrorlist?path=free/fedora/updates/43/x86_64/repoview/index.html&protocol=https&redirect=1

# this installs a package from fedora repos
dnf5 install -y tmux

# Use a COPR Example:
#
# dnf5 -y copr enable ublue-os/staging
# dnf5 -y install package
# Disable COPRs so they don't end up enabled on the final image:
# dnf5 -y copr disable ublue-os/staging

#### Example for enabling a System Unit File

systemctl enable podman.socket
