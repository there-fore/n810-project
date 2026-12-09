#!/bin/sh
# Starts Mote on the N810's screen, with no laptop needed. Run by the Mote
# icon (Menu > Extras), by `mote` in X Terminal, or over SSH.
# Usage: mote [test|touch|door|clap|mind|...] [nomind] [secs]   (see mote.py)
# Each run's log is saved in /home/user/mote/logs (the last 20 are kept).
D=/home/user/mote
L=$D/logs

# Mote runs as `user` (root's SSH session switches to it).
if [ "$(id -u)" = 0 ]; then
  exec su user -c "$D/mote-launch.sh $*"
fi
export DISPLAY=${DISPLAY:-:0}

mkdir -p $L
# The clock reads 1970 after a restart, so runs are numbered too.
N=$(( $(cat $L/.count 2>/dev/null || echo 0) + 1 ))
echo $N > $L/.count
F=$L/run-$(printf %03d $N)-$(date +%Y%m%d-%H%M).log
ls -t $L/run-*.log 2>/dev/null | sed 1,19d | xargs rm -f

cd /tmp
echo "Mote run $N, $(date), args: $*" > "$F"
python2.5 -u $D/mote.py "$@" 2>&1 | tee -a "$F"
