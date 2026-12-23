#!/bin/bash
for shot in "$@"; do
 PLAN="{\"offset\":$shot,\"width\":800,\"samples\":5}" blender -b --factory-startup --python-exit-code 1 -P site.py >work/$shot.txt 2>&1 || tail -12 work/$shot.txt
done
