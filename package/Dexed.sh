#!/bin/bash
# Catalog package, Widgets / Dexed.
source "${ZYNTHIAN_DIR:-/zynthian}/zynthian-packages/zynpackage_lib.sh"
PACKAGE_TYPE="lv2_widget"
GITHUB="dmtry3/dexed.zyngui"
VERSION=""
BUNDLE="dexed.zyngui.lv2"
zynpackage_main "$@"
