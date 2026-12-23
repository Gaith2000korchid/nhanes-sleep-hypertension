#!/bin/sh
# Candidate only: signed Ubuntu archive snapshot, no third-party package repositories.
set -eu
snapshot=20261223T000000Z
test -r /usr/share/keyrings/ubuntu-archive-keyring.gpg
mkdir -p /tmp/ubuntu-snapshot-sources
cat > /tmp/ubuntu-snapshot-sources/ubuntu.sources <<EOF
Types: deb
URIs: https://archive.ubuntu.com/ubuntu
Suites: noble noble-updates noble-security
Components: main restricted universe multiverse
Signed-By: /usr/share/keyrings/ubuntu-archive-keyring.gpg
Snapshot: $snapshot
EOF
apt-get -o Dir::Etc::sourcelist=/dev/null -o Dir::Etc::sourceparts=/tmp/ubuntu-snapshot-sources update
DEBIAN_FRONTEND=noninteractive apt-get -y --with-new-pkgs \
  -o Dir::Etc::sourcelist=/dev/null -o Dir::Etc::sourceparts=/tmp/ubuntu-snapshot-sources \
  upgrade
dpkg-query -W | LC_ALL=C sort > /opt/packaging/ubuntu-packages-before-prune.tsv
printf '%s  %s\n' 192535c00d91a67464ef46056dae98e5930b06b5ad8068f4af3a1b9297b4dbd6 /opt/packaging/ubuntu-packages-before-prune.tsv | sha256sum -c -
# R and its extensions were compiled already. Remove unused kernel headers and the
# development-only packages that require them; no autoremove of runtime libraries.
apt-get -s purge linux-libc-dev
DEBIAN_FRONTEND=noninteractive apt-get -y purge linux-libc-dev
if dpkg-query -W -f='${db:Status-Status}' linux-libc-dev 2>/dev/null | grep -qx installed; then
    echo "Kernel headers still installed" >&2
    exit 1
fi
dpkg-query -W | LC_ALL=C sort > /opt/packaging/ubuntu-packages.tsv
rm -rf /var/lib/apt/lists/* /tmp/ubuntu-snapshot-sources
