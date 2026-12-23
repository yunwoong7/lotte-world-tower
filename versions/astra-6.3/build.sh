#!/bin/bash
set -eu
cd "$(dirname "$0")"
mkdir -p work
for i in {0..17};do
 PLAN="{\"master\":true,\"width\":3840,\"offset\":$i,\"save\":true,\"skip\":true}" blender -b --factory-startup --python-exit-code 1 -P site.py > work/set-$i.log 2>&1
done
if test -f edit.py;then blender -b --factory-startup --python-exit-code 1 -P edit.py >work/assembly.log 2>&1;fi
