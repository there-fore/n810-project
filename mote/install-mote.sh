#!/bin/sh
# Installs Mote on the N810 so it starts from its menu icon, laptop or not.
# Run as root on the N810, after copying the files into /tmp/mote-install:
#   mote.py mote-launch.sh mote.desktop mote-26.png mote-40.png mote-64.png
# Puts Mote in /home/user/mote (kept across restarts, unlike /tmp), adds
# Menu > Extras > Mote, and the `mote` command for X Terminal.
# Running it again updates Mote with the files in /tmp/mote-install.
set -e
S=/tmp/mote-install
D=/home/user/mote
I=/usr/share/icons/hicolor

mkdir -p $D/logs
cp $S/mote.py $S/mote-launch.sh $D/
chmod 755 $D/mote-launch.sh
chown -R user:users $D
echo "Mote files in $D"

cp $S/mote.desktop /usr/share/applications/hildon/mote.desktop
for s in 26 40 64; do
  mkdir -p $I/${s}x${s}/hildon
  cp $S/mote-$s.png $I/${s}x${s}/hildon/mote.png
done
gtk-update-icon-cache -f $I >/dev/null 2>&1 || true
echo "menu entry and icons added"

ln -sf $D/mote-launch.sh /usr/bin/mote
echo "command: mote"
