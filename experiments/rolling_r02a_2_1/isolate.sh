#!/bin/bash
# Trusted staging only. Never start an interpreter outside the namespace.
set -euo pipefail
umask 077
d=experiments/rolling_r02a_2_1
[[ $# == 4 && $1 =~ ^[0-9a-f]{64}$ && $2 =~ ^[a-z]$ && $3 =~ ^[0-9]+$ ]]
[[ $(uname -m) == x86_64 && $(id -u) != 0 ]]
printf '%s  %s\n' "$1" "$d/remediation.sha256" | sha256sum --check --status
sha256sum --check --strict --status "$d/remediation.sha256"
case "$4" in check|suite|fault|tamper) ;; *) exit 64 ;; esac
base=$(dirname "$(dirname "$(realpath -e .venv/bin/python)")")
deps=.venv/lib/python3.12/site-packages
[[ $(realpath -e "$deps") == "$PWD/$deps" ]]
work=$(mktemp -d /var/tmp/r02a-isolation.XXXXXXXX)
trap 'rm -rf -- "$work"' EXIT
mkdir "$work"/{public,scratch,private}
echo harmless > "$work/private/artificial.parquet"
test -r "$work/private/artificial.parquet"
# Only regular public files. Recheck the snapshot rather than mounting the checkout.
while read -r digest path; do
    [[ $(realpath -e -- "$path") == "$PWD/$path" && -f $path && $path != *.parquet ]]
    cp --parents --no-dereference -- "$path" "$work/public"
    [[ -f $work/public/$path && ! -L $work/public/$path ]]
done < "$d/public.sha256"
(cd "$work/public"; sha256sum --check --strict --status "$OLDPWD/$d/public.sha256")
cp "$d"/{sitecustomize.py,probe.py,network.hex} "$work/"
if [[ $4 == tamper ]]; then echo 00 >> "$work/network.hex"; fi
for file in sitecustomize.py probe.py network.hex; do
    hash=$(awk -v key="$d/$file" '$2==key{print $1}' "$d/remediation.sha256")
    printf '%s  %s\n' "$hash" "$work/$file" | sha256sum --check --strict --status || {
        echo 'STOP configuration mismatch' >&2; exit 65;
    }
done
xxd -r -p "$work/network.hex" > "$work/filter"
printf '%s\n' "$work/private" > "$work/denied"
printf 'home = /runtime/bin\ninclude-system-site-packages = false\nversion = 3.12.9\n' > "$work/pyvenv.cfg"
# Mount only an empty host-volume directory for statvfs. No host tree is exposed.
host=$R02_EMPTY
[[ $host == /mnt/$2/* && $(realpath -e "$host") == "$host" && -d $host && -z $(ls -A "$host") ]]
opts=(--unshare-user --disable-userns --unshare-pid --unshare-net --unshare-ipc
    --unshare-uts --cap-drop ALL --new-session --die-with-parent --clearenv
    --proc /proc --dev /dev --symlink usr/lib /lib --symlink usr/lib64 /lib64
    --ro-bind /usr/lib/x86_64-linux-gnu /usr/lib/x86_64-linux-gnu
    --ro-bind /usr/lib64 /usr/lib64
    --ro-bind "$base/bin/python3.12" /runtime/bin/python3.12
    --ro-bind "$base/lib" /runtime/lib
    --symlink /runtime/bin/python3.12 /venv/bin/python
    --ro-bind "$work/pyvenv.cfg" /venv/pyvenv.cfg
    --ro-bind "$deps" /deps
    --ro-bind "$work/sitecustomize.py" /venv/lib/python3.12/site-packages/sitecustomize.py
    --ro-bind "$work/denied" /denied --ro-bind "$work/probe.py" /probe.py
    --ro-bind "$work/public" /project --ro-bind "$host" "/mnt/$2"
    --bind "$work/scratch" /var/tmp --symlink var/tmp /tmp
    --chdir /project --remount-ro / --setenv R02_HOST "$2" --setenv R02_FREE "$3"
    --setenv PATH /venv/bin --setenv LC_ALL C.UTF-8 --seccomp 9)
for k in OPENBLAS_NUM_THREADS OMP_NUM_THREADS MKL_NUM_THREADS ARROW_NUM_THREADS NUMEXPR_NUM_THREADS BLIS_NUM_THREADS; do
    opts+=(--setenv "$k" 1)
done
if [[ $4 == fault ]]; then opts+=(--ro-bind "$work/missing" /missing); fi
/usr/bin/bwrap "${opts[@]}" -- /venv/bin/python -I -B /probe.py "$4" 9<"$work/filter" </dev/null
[[ -z $(ls -A "$work/scratch") ]]
echo 'PASS scratch empty'
