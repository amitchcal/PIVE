#!/bin/sh
# Read-only worksheet. Run only on the explicitly authorized Hostinger VPS.
set -eu
date -u
uname -a
cat /etc/os-release
id
uptime
nproc
free -m
df -hT
df -i
docker version --format '{{.Server.Version}}'
docker compose version
docker ps --format 'table {{.Names}}\t{{.Image}}\t{{.Status}}\t{{.Ports}}'
docker stats --no-stream --format 'table {{.Name}}\t{{.CPUPerc}}\t{{.MemUsage}}\t{{.NetIO}}\t{{.BlockIO}}'
docker system df
docker network ls
ss -lnt
if command -v timedatectl >/dev/null 2>&1; then timedatectl status; fi
# No installs, sudo, firewall/proxy edits, workflow exports, env reads, restarts or prune.
