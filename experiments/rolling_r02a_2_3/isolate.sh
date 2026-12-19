#!/bin/bash
set -euo pipefail
umask 077
d=experiments/rolling_r02a_2_3
[[ $# == 5 && $1 =~ ^[0-9a-f]{64}$ && $2 =~ ^[a-z]$ && $3 =~ ^[0-9]+$ && $5 =~ ^[a-f0-9]{32}$ ]]
[[ $(uname -m) == x86_64 && $(id -u) != 0 ]]
printf '%s  %s\n' "$1" "$d/remediation.sha256" | sha256sum --check --status
sha256sum --check --strict --status "$d/remediation.sha256"
safe() { /usr/bin/perl "$d/safe.pl" "$@"; }
case "$4" in recover) safe recover "$5"; exit ;; verify|suite|check|tamper|fault) ;; *) exit 64 ;; esac
# WSL supplies a control terminal on 7. Do not pass it into the sandbox.
/usr/bin/perl -e '
    my $path="/proc/".getppid()."/fd";
    opendir my $h,$path or die;
    while(1) {
        $!=0; my $n=readdir $h;
        die if !defined($n) && $!;
        last unless defined $n;
        next if $n eq "." || $n eq "..";
        die "unexpected launcher descriptor\n" unless $n =~ /^(0|1|2|7|255)$/;
    }
    closedir $h or die;
'
for entry in /proc/$$/fd/{7,255}; do
    [[ -L $entry ]] || continue
    case "$entry" in
        */0|*/1|*/2) ;;
        */7) [[ $(readlink "$entry") == /dev/ptmx || $(readlink "$entry") == /dev/pts/ptmx ]]; exec 7>&- ;;
        */255) [[ $(readlink "$entry") == "$PWD/$d/isolate.sh" ]] ;;
        *) echo 'unexpected launcher descriptor' >&2; exit 66 ;;
    esac
done
root=/var/tmp/r02a23-$UID
id=$5
safe init "$id"
echo "RUN $id"
work="$root/$id"
exec 8<>"$work/lease"
flock -n 8
cleanup() {
    code=$?
    trap - EXIT
    exec 8>&-
    if ((code)); then safe failed "$id"; else safe finish "$id"; fi
    exit "$code"
}
trap cleanup EXIT
mkdir "$work"/{public,scratch,private,deps}
base=$(dirname "$(dirname "$(realpath -e .venv/bin/python)")")
deps="$work/deps"
host=$R02_EMPTY
[[ $host == /mnt/$2/* && $R02_TAR == "$host.tar" && -f $R02_TAR && ! -L $R02_TAR ]]
safe host "$host"
safe empty "$work/scratch"
if [[ $4 == verify ]]; then safe tests "$id"; fi
cp -- "$R02_TAR" "$work/runtime.tar"
tar --no-same-owner -xf "$work/runtime.tar" -C "$deps"
rm -- "$work/runtime.tar"
runtime() {
    perl "$d/runtime.pl" "$deps" > "$work/runtime.tsv" || return 71
    cmp -s "$d/runtime.tsv" "$work/runtime.tsv" || return 72
}
runtime
echo 'PASS runtime inventory'
if [[ $4 == verify ]]; then
    begin=$EPOCHREALTIME
    printf 'fixture' > "$deps/artificial-drift"
    status=0
    runtime || status=$?
    [[ $status == 72 ]]
    rm "$deps/artificial-drift"
    runtime
    awk -v b="$begin" -v e="$EPOCHREALTIME" 'BEGIN{print "CASE dependency_drift PASS",e-b}'
fi
echo harmless > "$work/private/artificial.parquet"
test -r "$work/private/artificial.parquet"
# Only regular public files. Recheck the snapshot rather than mounting the checkout.
while read -r digest path; do
    [[ $(realpath -e -- "$path") == "$PWD/$path" && -f $path && $path != *.parquet ]]
    cp --parents --no-dereference -- "$path" "$work/public"
    [[ -f $work/public/$path && ! -L $work/public/$path ]]
done < "experiments/rolling_r02a_2_1/public.sha256"
(cd "$work/public"; sha256sum --check --strict --status "$OLDPWD/experiments/rolling_r02a_2_1/public.sha256")
cp "$d"/{sitecustomize.py,probe.py,network.hex} "$work/"

verify_policy() {
for file in sitecustomize.py probe.py network.hex; do
    hash=$(awk -v key="$d/$file" '$2==key{print $1}' "$d/remediation.sha256")
    printf '%s  %s\n' "$hash" "$work/$file" | sha256sum --check --strict --status || {
        echo 'STOP configuration mismatch' >&2; return 65;
    }
done
}
verify_policy
xxd -r -p "$work/network.hex" > "$work/filter"
printf '%s\n' "$work/private" > "$work/denied"
printf 'home = /runtime/bin\ninclude-system-site-packages = false\nversion = 3.12.9\n' > "$work/pyvenv.cfg"
opts=(--sync-fd 8 --unshare-user --disable-userns --unshare-pid --unshare-net --unshare-ipc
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
     --symlink var/tmp /tmp
    --chdir /project --setenv R02_HOST "$2" --setenv R02_FREE "$3"
    --setenv PATH /venv/bin --setenv LC_ALL C.UTF-8 --seccomp 9)
for k in OPENBLAS_NUM_THREADS OMP_NUM_THREADS MKL_NUM_THREADS ARROW_NUM_THREADS NUMEXPR_NUM_THREADS BLIS_NUM_THREADS; do
    opts+=(--setenv "$k" 1)
done
run_mode() {
    local mode=$1 scratch=$2
    local -a args=("${opts[@]}" --bind "$scratch" /var/tmp --remount-ro /)
    safe host "$host" || return 74
    safe empty "$scratch" || return 74
    if [[ $mode == fault ]]; then args+=(--ro-bind "$work/missing" /missing); fi
    if [[ $mode == tamper ]]; then
        printf '00\n' >> "$work/network.hex" || return 74
        verify_policy || return 65
        return 75
    fi
    verify_policy || return 65
    /usr/bin/bwrap "${args[@]}" -- /venv/bin/python -I -B /probe.py "$mode" 9<"$work/filter" </dev/null || return $?
    safe empty "$scratch" || return 74
    echo 'PASS scratch empty'
}
elapsed() { awk -v name="$1" -v b="$begin" -v e="$EPOCHREALTIME" 'BEGIN{print "CASE",name,"PASS",e-b}'; }
if [[ $4 == verify ]]; then
    begin=$EPOCHREALTIME
    other=$(tr -d '-' </proc/sys/kernel/random/uuid)
    safe init "$other"
    orphan="$root/$other"
    mkdir "$orphan/scratch"
    # A disposable launcher's own lease is held by Bubblewrap through --sync-fd.
    (
        trap - EXIT
        exec 8<>"$orphan/lease"
        flock -n 8
        run_mode interrupt "$orphan/scratch"
        exit 77
    ) &
    launcher=$!
    for i in {1..300}; do
        [[ ! -f $orphan/scratch/ready ]] || break
        if ! kill -0 "$launcher" 2>/dev/null; then safe recover "$other"; exit 77; fi
        sleep .05
    done
    [[ -f $orphan/scratch/ready ]]
    if safe recover "$other" 2>"$work/tests/refusal"; then exit 76; fi
    grep -qx active "$work/tests/refusal"
    kill -KILL "$launcher"
    status=0
    wait "$launcher" 2>/dev/null || status=$?
    [[ $status == 137 ]]
    # Never signal a stale PID. Wait for namespace shutdown and lease release.
    for i in {1..200}; do
        if flock -n "$orphan/lease" true; then break; fi
        sleep .05
    done
    flock -n "$orphan/lease" true
    [[ -f $orphan/scratch/ready ]]
    touch "$orphan/unrelated"
    if safe recover "$other" 2>"$work/tests/refusal"; then exit 76; fi
    grep -qx 'foreign entry' "$work/tests/refusal"
    [[ -f $orphan/unrelated ]]
    rm "$orphan/unrelated"
    safe recover "$other"
    [[ ! -e $orphan && -s $orphan.recover ]]
    elapsed abrupt_recovery
    begin=$EPOCHREALTIME
    run_mode check "$work/scratch"
    elapsed check
    for mode in fault tamper; do
        begin=$EPOCHREALTIME
        status=0
        run_mode "$mode" "$work/scratch" > "$work/tests/$mode" 2>&1 || status=$?
        if [[ $mode == fault ]]; then
            [[ $status == 1 ]]
            grep -q 'missing: No such file' "$work/tests/$mode"
        else
            [[ $status == 65 ]]
            grep -q 'STOP configuration mismatch' "$work/tests/$mode"
        fi
        if grep -q 'PASS startup' "$work/tests/$mode"; then exit 79; fi
        echo "EXPECTED $mode $status"
        elapsed "$mode"
    done
else
    begin=$EPOCHREALTIME
    run_mode "$4" "$work/scratch"
    elapsed "$4"
fi
