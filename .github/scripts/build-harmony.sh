#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$root"
version="$(python3 -c 'import json; print(json.load(open("AppScope/app.json5"))["app"]["versionName"])')"
code="$(python3 -c 'import json; print(json.load(open("AppScope/app.json5"))["app"]["versionCode"])')"
[[ "$version" =~ ^(0|[1-9][0-9]*)(\.(0|[1-9][0-9]*)){2,3}$ && "$code" =~ ^[1-9][0-9]*$ ]]
export HDC_HOME="$DEVECO_SDK_HOME/default/openharmony/toolchains"
export PATH="$HDC_HOME:$PATH"
npm config set registry https://repo.huaweicloud.com/repository/npm/
npm config set '@ohos:registry' https://repo.harmonyos.com/npm/
ohpm config set registry https://ohpm.openharmony.cn/ohpm/
hvigorw -v
ohpm install --all
ts="$DEVECO_SDK_HOME/default/openharmony/ets/build-tools/ets-loader/node_modules/typescript/lib/typescript.js"
test -f "$ts"
tests=(tests/*.test.cjs)
[[ "${#tests[@]}" -ge 8 ]]
node --test "${tests[@]}"
hvigorw --mode module -p module=entry@default -p product=default -p buildMode=debug --no-daemon assembleHap
hap=entry/build/default/outputs/default/entry-default-unsigned.hap
test -s "$hap"
python3 - "$hap" "$version" "$code" <<'PY'
import json, sys, zipfile
with zipfile.ZipFile(sys.argv[1]) as z:
    assert z.testzip() is None
    app = json.loads(z.read("pack.info"))["summary"]["app"]
    assert app["bundleName"] == "com.lshai.shiguangcinema"
    assert app["version"]["name"] == sys.argv[2] and app["version"]["code"] == int(sys.argv[3])
    assert "module.json" in z.namelist()
print("HAP metadata and CRC verified")
PY
mkdir -p "$root/ci-output"
cp "$hap" "$root/ci-output/ShiguangCinema-HarmonyOS-v$version-unsigned.hap"
sha256sum "$root/ci-output/"*.hap
echo "version=$version" >> "$GITHUB_OUTPUT"
