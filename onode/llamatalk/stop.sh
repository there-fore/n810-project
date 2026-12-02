#!/bin/sh
# Stops llamatalk on onode until the next start.sh or the next boot
# (it runs as llamatalk.service, which starts at boot).
# Installed as /home/ubuntu/llamatalk/stop.sh (copy in n810-project/onode/llamatalk).
sudo systemctl stop llamatalk && echo "stopped (starts again at boot; start.sh to start now)"
