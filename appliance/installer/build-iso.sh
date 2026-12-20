#!/bin/sh
set -eu

# Run on Debian 13 amd64. live-build creates a clean rootfs, never a VM clone.
repo_dir=$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd)
if [ "$(id -u)" -ne 0 ] || [ "$(dpkg --print-architecture)" != amd64 ] ||
   ! grep -q '^VERSION_CODENAME=trixie$' /etc/os-release; then
    echo "Run as root on Debian 13 amd64." >&2
    exit 1
fi
if [ "$#" -ne 4 ]; then
    echo "Usage: $0 /absolute/native-runtime /absolute/new-build-directory /absolute/verified-debian-installer /absolute/verified-component-packages" >&2
    exit 1
fi
runtime=$(realpath -e "$1")
installer_boot=$(realpath -e "$3")
packages=$(realpath -e "$4")
security_script="$repo_dir/appliance/installer/security-packages.sh"
security_lock="$repo_dir/appliance/installer/security-packages.lock"
. "$repo_dir/appliance/installer/kernel-lock.conf"
case "$2" in /*) ;; *) echo "Build directory must be absolute." >&2; exit 1 ;; esac
if [ -e "$2" ]; then
    echo "Choose a new build directory; existing files are never removed." >&2
    exit 1
fi
app_version=$(cat "$runtime/VERSION")
os_version=$(cat "$repo_dir/appliance/update/VERSION")
revision=$(cat "$repo_dir/appliance/installer/REVISION")
case "$revision" in *[!0-9]*|'') exit 1 ;; esac
case "$app_version" in *[!0-9A-Za-z.+~-]*|'') exit 1 ;; esac
printf '%s\n' "$os_version" | grep -Eq '^[0-9]+\.[0-9]+\.[0-9]+$'
# The repository's historical root VERSION may have CRLF line endings.
test "$app_version" = "$(tr -d '\r' < "$repo_dir/VERSION")"
for file in bin/go2rtc bin/plainnvr-tapoctl ffmpeg/bin/ffmpeg ffmpeg/bin/ffprobe kiosk/start.sh; do
    test -x "$runtime/$file"
done
test -d "$runtime/licenses"
for tool in lb debootstrap xorriso mksquashfs unsquashfs; do
    command -v "$tool" >/dev/null || { echo "Missing build tool: $tool" >&2; exit 1; }
done
for file in /usr/lib/syslinux/modules/bios/menu.c32 /usr/lib/syslinux/modules/bios/libutil.c32; do
    test -f "$file" || { echo "Missing Syslinux boot menu file: $file (install syslinux-common)" >&2; exit 1; }
done
mkdir -p "$2"
cd "$2"
mirror=http://deb.debian.org/debian
lb config --parent-mirror-debian-installer "$mirror" --mirror-debian-installer "$mirror" --mode debian --distribution trixie --architectures amd64 \
    --binary-images iso-hybrid --debian-installer live \
    --debian-installer-gui true --archive-areas 'main contrib non-free non-free-firmware' \
    --apt-recommends false --security true --updates true --backports false \
    --firmware-binary true --firmware-chroot true \
    --iso-application 'PlainNVR OS Installer' --iso-volume PLAINNVR_INSTALL \
    --image-name "plainnvr-os-$os_version-installer$revision" \
    --bootappend-live 'boot=live components quiet splash module_blacklist=ksmbd' \
    --bootappend-live-failsafe 'boot=live components memtest noapic noapm nodma nomce nosmp nosplash vga=788 module_blacklist=ksmbd' \
    --bootappend-install 'hostname=plainnvr module_blacklist=ksmbd'

cp -R "$repo_dir/appliance/installer/config/." config/
sh "$security_script" "$security_lock" stage "$packages" deb config/packages.chroot
sh "$security_script" "$security_lock" stage "$packages" deb config/packages.binary
sh "$security_script" "$security_lock" stage "$packages" udeb config/packages.binary
# Collector postinst must not run until its reviewed diversion/policy exists.
# Keep its exact verified package in the offline media, but configure it ourselves
# after live-build has completed the base chroot and unmounted its API filesystems.
collector=systemd-coredump_257.13-1~deb13u1_amd64.deb
mkdir coredump-package
mv "config/packages.chroot/$collector" coredump-package/
cat > config/archives/plainnvr-collector-build-only.pref.chroot <<'EOF'
Package: systemd-coredump
Pin: version *
Pin-Priority: -1
EOF
sh "$repo_dir/appliance/installer/stage-chromium-security.sh"
mkdir -p config/includes.chroot/usr/lib/plainnvr/installer
install -m 0644 "$security_lock" "$security_script" \
    "$repo_dir/appliance/installer/kernel-lock.conf" "$repo_dir/appliance/installer/check-kernel-packages.sh" \
    "$repo_dir/appliance/installer/check-rauc-policy.sh" \
    config/includes.chroot/usr/lib/plainnvr/installer/
install -m 0644 "$repo_dir/appliance/installer/chromium-security.lock" \
    config/includes.chroot/usr/lib/plainnvr/installer/
cat > config/archives/installer-kernel.pref.chroot <<EOF
Package: linux-image-amd64 linux-headers-amd64
Pin: version $kernel_version
Pin-Priority: 1001
EOF
cp "$repo_dir/appliance/installer/config/includes.installer/preseed.cfg" \
    config/includes.chroot/usr/lib/plainnvr/installer/preseed.cfg
release="config/includes.chroot/opt/plainnvr/releases/$app_version"
mkdir -p "$release" config/includes.chroot/etc/systemd/system config/includes.chroot/etc/pam.d
cp -a "$runtime/." "$release/"
# Refresh application/UI sources alongside the appliance management layer.
cp -R "$repo_dir/app/." "$release/app/"
cp -R "$repo_dir/static/." "$release/static/"
mkdir -p config/includes.chroot/usr/lib/plainnvr/control
mkdir -p config/includes.chroot/usr/lib/plainnvr/update
cp "$repo_dir/appliance/update/"*.py "$repo_dir/appliance/update/VERSION" "$repo_dir/appliance/update/release.pem" config/includes.chroot/usr/lib/plainnvr/update/
chmod 0755 config/includes.chroot/usr/lib/plainnvr/update/boot.py config/includes.chroot/usr/lib/plainnvr/update/hook.py
cp "$repo_dir/appliance/control/"*.py "$repo_dir/appliance/control/local-tool" config/includes.chroot/usr/lib/plainnvr/control/
chmod 0755 config/includes.chroot/usr/lib/plainnvr/control/local-tool
mkdir -p config/includes.chroot/usr/lib/plainnvr/setup
mkdir -p config/includes.chroot/usr/lib/plainnvr/support
cp "$repo_dir/appliance/support/"*.py config/includes.chroot/usr/lib/plainnvr/support/
cp "$repo_dir/appliance/setup/"*.py "$repo_dir/appliance/setup/index.html" config/includes.chroot/usr/lib/plainnvr/setup/
# Kiosk setup routing is appliance-specific; keep it current when using a
# previously staged native media runtime.
cp "$repo_dir/appliance/kiosk/start.sh" "$release/kiosk/start.sh"
cp "$repo_dir/appliance/kiosk/recovery.html" "$release/kiosk/recovery.html"
chmod 0755 "$release/kiosk/start.sh"
cp "$repo_dir/appliance/systemd/"*.service config/includes.chroot/etc/systemd/system/
cp "$repo_dir/appliance/systemd/"*.timer config/includes.chroot/etc/systemd/system/
cp "$repo_dir/appliance/kiosk/plainnvr-kiosk.pam" config/includes.chroot/etc/pam.d/plainnvr-kiosk
cp -R /usr/share/live/build/bootloaders config/
cp "$repo_dir/appliance/installer/grub.cfg" config/bootloaders/grub-pc/grub.cfg
cp "$repo_dir/appliance/installer/grub-console.cfg" config/bootloaders/grub-pc/config.cfg
cp "$repo_dir/appliance/installer/theme.cfg" config/bootloaders/grub-pc/theme.cfg
cp "$repo_dir/appliance/installer/menu.cfg" config/bootloaders/syslinux_common/menu.cfg
cp "$repo_dir/appliance/installer/stdmenu.cfg" config/bootloaders/syslinux_common/stdmenu.cfg
# live-build's default BIOS module list only includes the graphical menu.
mkdir -p config/includes.binary/isolinux
cp /usr/lib/syslinux/modules/bios/menu.c32 /usr/lib/syslinux/modules/bios/libutil.c32 config/includes.binary/isolinux/
chmod +x config/includes.installer/plainnvr-partman config/includes.installer/plainnvr-late
chmod +x config/includes.chroot/usr/lib/plainnvr/boot-mirror config/includes.chroot/etc/kernel/postinst.d/zz-plainnvr-boot-mirror
chmod +x config/hooks/live/*.hook.chroot config/includes.chroot/usr/lib/plainnvr/finish-install
chmod +x config/hooks/live/*.hook.binary
chmod +x config/includes.chroot/usr/lib/plainnvr/installer/session config/includes.chroot/usr/lib/plainnvr/installer/launch config/includes.chroot/usr/lib/plainnvr/installer/gparted-session config/includes.chroot/usr/lib/plainnvr/installer/prepare-media
sh "$repo_dir/appliance/installer/stage-security-installer.sh" "$installer_boot" "$mirror" "$packages"
sh "$repo_dir/appliance/installer/stage-openssh-udebs.sh" config/packages.binary
lb bootstrap
lb chroot
# live-build normally removes .pref.chroot during chroot deconfiguration.
# If retained, remove it only after verifying the exact build-only contents.
if [ -e chroot/etc/apt/preferences.d/plainnvr-collector-build-only.pref ]; then
    cmp config/archives/plainnvr-collector-build-only.pref.chroot \
        chroot/etc/apt/preferences.d/plainnvr-collector-build-only.pref
    rm chroot/etc/apt/preferences.d/plainnvr-collector-build-only.pref
fi
rm config/archives/plainnvr-collector-build-only.pref.chroot
python3 "$repo_dir/appliance/debian/install-coredump-offline.py" \
    --root "$PWD/chroot" --package "$PWD/coredump-package/$collector"
# live-build's binary manifest consumes these snapshots, not a fresh query.
# The collector belongs in both install/live sets so the installer retains it.
chroot chroot dpkg-query -W systemd-coredump >> chroot.packages.install
LC_ALL=C sort -u -o chroot.packages.install chroot.packages.install
chroot chroot dpkg-query -W > chroot.packages.live
chroot chroot ls -lR > chroot.files
python3 "$repo_dir/appliance/debian/check-no-cores.py" "$PWD/chroot"
lb installer
lb binary
lb source
python3 "$repo_dir/appliance/debian/prepare-coredump.py" --check \
    --root "$PWD/chroot" --package "$PWD/coredump-package/$collector"
python3 "$repo_dir/appliance/debian/check-no-cores.py" "$PWD/chroot"
test -s binary/live/filesystem.squashfs
grep -Fx 'plainnvr:x:50000:50000::/var/lib/plainnvr:/usr/sbin/nologin' chroot/etc/passwd
grep -Fx 'plainnvr:x:50000:' chroot/etc/group
unsquashfs -cat binary/live/filesystem.squashfs etc/passwd |
    grep -Fx 'plainnvr:x:50000:50000::/var/lib/plainnvr:/usr/sbin/nologin'
unsquashfs -cat binary/live/filesystem.squashfs etc/group |
    grep -Fx 'plainnvr:x:50000:'
sh "$security_script" "$security_lock" root chroot/var/lib/dpkg
sh "$security_script" "$repo_dir/appliance/installer/chromium-security.lock" root chroot/var/lib/dpkg
sh "$repo_dir/appliance/installer/check-rauc-policy.sh" chroot
mkdir -p security-inventory
unsquashfs -ls binary/live/filesystem.squashfs > security-inventory/live-rootfs-members.txt
if grep -E '^squashfs-root/var/lib/systemd/coredump/.+' security-inventory/live-rootfs-members.txt; then
    echo 'Collected diagnostics found in installer filesystem.' >&2
    exit 1
fi
unsquashfs -cat binary/live/filesystem.squashfs var/lib/dpkg/status > security-inventory/status
unsquashfs -cat binary/live/filesystem.squashfs usr/share/dbus-1/system.d/de.pengutronix.rauc.conf |
    cmp - chroot/usr/share/dbus-1/system.d/de.pengutronix.rauc.conf
sh "$security_script" "$security_lock" root security-inventory > security-inventory/live-security-packages.txt
sh "$security_script" "$repo_dir/appliance/installer/chromium-security.lock" root security-inventory > security-inventory/live-chromium-packages.txt
cat security-inventory/live-security-packages.txt
chroot chroot sh /usr/lib/plainnvr/installer/security-packages.sh \
    /usr/lib/plainnvr/installer/security-packages.lock expat-runtime > security-inventory/live-python-expat.txt
cat security-inventory/live-python-expat.txt
chroot chroot sh /usr/lib/plainnvr/installer/security-packages.sh \
    /usr/lib/plainnvr/installer/security-packages.lock python-http-runtime > security-inventory/live-python-http.txt
cat security-inventory/live-python-http.txt
for image in binary/install/initrd.gz binary/install/gtk/initrd.gz; do
    case "$image" in */gtk/*) profile=gtk ;; *) profile=text ;; esac
    gzip -dc "$image" | cpio -i --to-stdout var/lib/dpkg/status > "security-inventory/$profile-installer.status"
    sh "$security_script" "$security_lock" initrd-status "security-inventory/$profile-installer.status" "$profile" > "security-inventory/$profile-initrd-packages.txt"
done
python3 "$repo_dir/appliance/installer/check-wifi-installer.py" binary security-inventory \
    > security-inventory/wifi-installer-packages.txt
cat security-inventory/wifi-installer-packages.txt
for artifact in config/packages.chroot/*.deb; do
    package=$(find binary/pool -type f -name "$(basename "$artifact")")
    test -n "$package"
    cmp "$artifact" "$package"
done
sh "$security_script" "$security_lock" offline binary > security-inventory/offline-security-packages.txt
sh "$security_script" "$repo_dir/appliance/installer/chromium-security.lock" offline binary \
    > security-inventory/offline-chromium-packages.txt
cat security-inventory/offline-security-packages.txt security-inventory/offline-chromium-packages.txt
live_kernel=$(find binary/live -maxdepth 1 -name 'vmlinuz-*' -printf '%f\n' | sed -n 's/^vmlinuz-//p')
installer_kernel=$(gzip -dc binary/install/initrd.gz | cpio -t 2>/dev/null |
    sed -n 's#^usr/lib/modules/\([^/]*\).*#\1#p' | sort -u)
if [ "$live_kernel" != "$kernel_abi" ] || [ "$live_kernel" != "$installer_kernel" ]; then
    echo "Live kernel ($live_kernel) and Debian Installer kernel ($installer_kernel) differ." >&2
    echo "Update the installer kernel pin before distributing this ISO." >&2
    exit 1
fi
cmp binary/install/vmlinuz binary/install/gtk/vmlinuz
gtk_kernel=$(gzip -dc binary/install/gtk/initrd.gz | cpio -t 2>/dev/null |
    sed -n 's#^usr/lib/modules/\([^/]*\).*#\1#p' | sort -u)
test "$gtk_kernel" = "$live_kernel"
for package in config/packages.binary/*.udeb; do
    published_package=$(find binary/pool-udeb -type f -name "$(basename "$package")")
    test -n "$published_package"
    cmp "$package" "$published_package"
done
for package in $(find binary/pool-udeb -type f -name '*-6.*+deb*-amd64-di_*.udeb'); do
    case "$(basename "$package")" in
        *-"$live_kernel"-di_"$kernel_version"_amd64.udeb) ;;
        *) printf 'Mismatched offline kernel udeb %s\n' "$package" >&2; exit 1 ;;
    esac
done
sh "$repo_dir/appliance/installer/check-kernel-packages.sh" chroot/var/lib/dpkg
sh "$repo_dir/appliance/installer/check-kernel-packages.sh" security-inventory > security-inventory/live-kernel-packages.txt
installed_package_version() {
    dpkg-query --admindir="$PWD/chroot/var/lib/dpkg" -W -f='${Version}' "$1"
}
for package in openssh-common openssh-client openssh-server openssh-sftp-server; do
    test "$(installed_package_version "$package")" = '1:10.6p2-1~bpo13+1'
done
for name in openssh-client-udeb openssh-server-udeb; do
    count=0
    for package in $(find binary/pool-udeb -type f -name "${name}_*.udeb"); do
        test "$(dpkg-deb -f "$package" Version)" = '1:10.6p2-1~bpo13+1'
        count=$((count + 1))
    done
    test "$count" -eq 1
done
for file in server.py storage.py seed-admin.py index.html; do
    unsquashfs -cat binary/live/filesystem.squashfs "usr/lib/plainnvr/setup/$file" |
        cmp - "$repo_dir/appliance/setup/$file"
done
unsquashfs -cat binary/live/filesystem.squashfs opt/plainnvr/releases/"$app_version"/VERSION |
    cmp - "$runtime/VERSION"
# Preserve the installed-root and offline package inventories with the build.
dpkg-query --admindir="$PWD/chroot/var/lib/dpkg" -W \
    -f='${Package}\t${Architecture}\t${Version}\t${source:Package}\t${source:Version}\t${db:Status-Abbrev}\n' \
    > security-inventory/debian-root-packages.tsv
find binary/pool binary/pool-udeb -type f \( -name '*.deb' -o -name '*.udeb' \) \
    > security-inventory/offline-package-paths.txt
LC_ALL=C sort -o security-inventory/offline-package-paths.txt security-inventory/offline-package-paths.txt
while IFS= read -r package; do
    dpkg-deb --show --showformat='${Package}\t${Architecture}\t${Version}\t' "$package"
    sha256sum "$package"
done < security-inventory/offline-package-paths.txt > security-inventory/offline-packages.tsv
sha256sum ./*.iso > SHA256SUMS
printf '\nInstaller output: %s\n' "$(pwd)"
