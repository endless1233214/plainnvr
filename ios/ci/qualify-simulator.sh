#!/bin/bash
set -euo pipefail
test "$(uname -s)" = Darwin
: "${RUNNER_TEMP:?Use a disposable Apple CI runner}"
: "${IOS_EVIDENCE:?Evidence directory required}"
mkdir -p "$IOS_EVIDENCE"
work=$(mktemp -d "$RUNNER_TEMP/plainnvr-simulator.XXXXXX")
simulator=""
cleanup() {
  result=$?
  if [[ -n "$simulator" ]]; then
    xcrun simctl shutdown "$simulator" >/dev/null 2>&1 || true
    xcrun simctl delete "$simulator" >/dev/null 2>&1 || true
  fi
  python3 - "$IOS_EVIDENCE/simulator-result.json" "$result" <<'PY'
import json,sys
from pathlib import Path
Path(sys.argv[1]).write_text(json.dumps({"exit_code":int(sys.argv[2]), "passed":sys.argv[2]=="0",
    "scope":"unsigned simulator compile/install/launch only", "official_signing":False,
    "production_access":False, "physical_camera_qualified":False},indent=2)+"\n")
PY
}
trap cleanup EXIT
run() { python3 ios/ci/run-command.py "$IOS_EVIDENCE/$1.log" "$2" "${@:3}"; }
run xcode-version 30 xcodebuild -version
run swift-version 30 xcrun swift --version
xcrun simctl list --json > "$work/simulators.json"
python3 - "$work/simulators.json" "$work/selection.json" <<'PY'
import json,sys
from pathlib import Path
data=json.loads(Path(sys.argv[1]).read_text())
runtimes=sorted((r for r in data['runtimes'] if r.get('isAvailable') and r['name'].startswith('iOS ')),
    key=lambda r:tuple(map(int,r['version'].split('.'))),reverse=True)
for runtime in runtimes:
    phones=[d for d in data['devices'].get(runtime['identifier'],[]) if d.get('isAvailable')
            and d['name'].startswith('iPhone') and d.get('deviceTypeIdentifier')]
    if phones:
        Path(sys.argv[2]).write_text(json.dumps({'runtime':runtime['identifier'],
            'device_type':phones[0]['deviceTypeIdentifier'], 'runtime_version':runtime['version']},indent=2)+'\n')
        break
else: raise SystemExit('No installed available iPhone simulator runtime; no runtime downloads or device fallback.')
PY
cp "$work/selection.json" "$IOS_EVIDENCE/simulator-selection.json"
runtime=$(python3 -c 'import json,sys;print(json.load(open(sys.argv[1]))["runtime"])' "$work/selection.json")
device=$(python3 -c 'import json,sys;print(json.load(open(sys.argv[1]))["device_type"])' "$work/selection.json")
simulator=$(xcrun simctl create PlainNVR-CI-Disposable "$device" "$runtime")
project=ios/PlainNVRiPhone/PlainNVRiPhone.xcodeproj
lock="$project/project.xcworkspace/xcshareddata/swiftpm/Package.resolved"
cp "$lock" "$work/Package.resolved.before"
run simulator-build 1500 xcodebuild -project "$project" -scheme PlainNVRiPhone \
  -configuration Debug -sdk iphonesimulator -destination "platform=iOS Simulator,id=$simulator" \
  -derivedDataPath "$work/DerivedData" -clonedSourcePackagesDirPath "$work/SourcePackages" \
  -disableAutomaticPackageResolution CODE_SIGNING_ALLOWED=NO CODE_SIGNING_REQUIRED=NO \
  CODE_SIGN_IDENTITY= DEVELOPMENT_TEAM= build
cmp "$work/Package.resolved.before" "$lock"
app="$work/DerivedData/Build/Products/Debug-iphonesimulator/PlainNVRiPhone.app"
test -d "$app"
python3 - "$app" "$lock" "$IOS_EVIDENCE/simulator-build-identity.json" <<'PY'
import hashlib,json,plistlib,subprocess,sys
from pathlib import Path
app=Path(sys.argv[1]); info=plistlib.loads((app/'Info.plist').read_bytes())
assert info['CFBundleSupportedPlatforms']==['iPhoneSimulator'], 'Refusing non-simulator product'
exe=app/info['CFBundleExecutable']
Path(sys.argv[3]).write_text(json.dumps({'source':subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),
 'bundle_id':info['CFBundleIdentifier'],'executable_sha256':hashlib.sha256(exe.read_bytes()).hexdigest(),
 'resolved_sha256':hashlib.sha256(Path(sys.argv[2]).read_bytes()).hexdigest(),
 'dependency_lock_unchanged':True,'app_uploaded':False},indent=2)+'\n')
PY
bundle=$(/usr/libexec/PlistBuddy -c 'Print CFBundleIdentifier' "$app/Info.plist")
run simulator-boot 45 xcrun simctl boot "$simulator"
run simulator-boot-status 240 xcrun simctl bootstatus "$simulator" -b
run simulator-install 90 xcrun simctl install "$simulator" "$app"
container=$(xcrun simctl get_app_container "$simulator" "$bundle" data)
python3 - "$container" "$bundle" "$IOS_EVIDENCE/fresh-defaults.json" <<'PY'
import json,plistlib,sys
from pathlib import Path
pref=Path(sys.argv[1])/'Library/Preferences'/(sys.argv[2]+'.plist')
values=plistlib.loads(pref.read_bytes()) if pref.exists() else {}
assert not values.get('PlainNVRServerAddress'), 'Fresh simulator unexpectedly contains a server address'
Path(sys.argv[3]).write_text(json.dumps({'fresh_disposable_simulator':True,'saved_server_address_absent':True})+'\n')
PY
run simulator-launch 60 xcrun simctl launch "$simulator" "$bundle"
sleep 5
run simulator-process 30 xcrun simctl spawn "$simulator" launchctl list
python3 - "$bundle" "$IOS_EVIDENCE/simulator-process.log" <<'PY'
import sys
from pathlib import Path
rows=[line.split() for line in Path(sys.argv[2]).read_text().splitlines() if sys.argv[1] in line]
assert any(row[0].isdigit() and int(row[0])>0 for row in rows), 'App has no live simulator PID after launch'
PY
run simulator-screenshot 30 xcrun simctl io "$simulator" screenshot "$IOS_EVIDENCE/simulator-login.png"
# Only logs, identity JSON and the fresh sign-in screenshot leave this runner.
# DerivedData, packages, app containers and simulator binaries are not uploaded.
