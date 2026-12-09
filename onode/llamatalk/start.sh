#!/bin/sh
# Starts llamatalk on onode. It now runs as a service (llamatalk.service),
# which also starts it at boot; this is a shortcut for the service.
# Installed as /home/ubuntu/llamatalk/start.sh (copy in n810-project/onode/llamatalk).
sudo systemctl start llamatalk && systemctl --no-pager --lines=0 status llamatalk
