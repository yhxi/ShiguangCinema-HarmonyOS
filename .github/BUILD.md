# GitHub Actions cloud builds

The HarmonyOS workflow uses the official Huawei Linux x64 Command Line Tools 26.0.0.865 and verifies the archive SHA-256 before use. Set repository Actions secret HARMONY_SDK_URL to an authorized official download URL and repository variable HARMONY_SDK_SHA256 to the corresponding official 64-character digest. No credentials or signing keys are committed; do not print the URL.

Run Actions > HarmonyOS build and release > Run workflow (main). Default publish=false builds the existing AppScope/app.json5 version, runs all Node tests, checks the generated unsigned HAP metadata and CRC, and uploads a seven-day artifact. The preexisting phone bundle ID and vX.Y.Z[.W] release/tag/file naming stay unchanged. Existing Windows build-hap.cmd remains available.

For an explicitly requested publication, first commit and push the intended versionName and increased versionCode. Set publish=true and optionally notes. The workflow rejects an existing tag/release or non-increasing release version and only publishes a draft after the uploaded digest matches the artifact. The unsigned HAP must be signed as before prior to installation. Device testing remains separate.
