#!/bin/bash
set -euo pipefail
test "$(uname -s)" = Darwin
: "${RUNNER_TEMP:?Use a disposable Apple CI runner}"
: "${IOS_EVIDENCE:?Evidence directory required}"
mkdir -p "$IOS_EVIDENCE"
work=$(mktemp -d "$RUNNER_TEMP/plainnvr-swift-tests.XXXXXX")
fixture_pid=""
cleanup() {
  result=$?
  if [[ -n "$fixture_pid" ]]; then kill "$fixture_pid" 2>/dev/null || true; fi
  python3 - "$IOS_EVIDENCE/host-swift-result.json" "$result" <<'PY'
import json,sys
from pathlib import Path
Path(sys.argv[1]).write_text(json.dumps({'exit_code':int(sys.argv[2]),'passed':sys.argv[2]=='0',
    'scope':'macOS-host Swift model/client tests and loopback API; not physical PTZ'},indent=2)+'\n')
PY
}
trap cleanup EXIT
run() { python3 ios/ci/run-command.py "$IOS_EVIDENCE/$1.log" "$2" "${@:3}"; }
source=ios/PlainNVRiPhone/PlainNVRiPhone
run zoom-compile 120 xcrun swiftc "$source/Models.swift" ios/tests/CameraZoomPolicyTests.swift -o "$work/zoom-tests"
run zoom-tests 30 "$work/zoom-tests"
run ptz-compile 180 xcrun swiftc -swift-version 5 -target "$(uname -m)-apple-macosx14.0" \
  "$source/Models.swift" "$source/PlainNVRClient.swift" "$source/PlainNVRViewModel.swift" \
  ios/tests/PTZClientTests.swift -o "$work/ptz-tests"
python3 ios/tests/ptz_fixture.py --address-file "$work/fixture-address" > "$IOS_EVIDENCE/ptz-fixture.log" 2>&1 &
fixture_pid=$!
for attempt in {1..100}; do
  [[ -f "$work/fixture-address" ]] && break
  kill -0 "$fixture_pid"
  sleep 0.1
done
test -f "$work/fixture-address"
run ptz-tests 90 "$work/ptz-tests" "$(cat "$work/fixture-address")"
