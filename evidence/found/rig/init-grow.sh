#!/bin/sh
export PATH=/bin
mount -t proc p /proc; mount -t sysfs s /sys; mount -t devtmpfs d /dev
echo "virtax-guest: up"
n=0
while true; do n=$((n + 1)); echo "guest: size $n $(cat /sys/block/vda/size)"; sleep 1; done
