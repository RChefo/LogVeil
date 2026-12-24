#!/bin/sh
# Invoke only under a fresh, private X server with no clipboard bridge.
set -eu
test "${LOGVEIL_PRIVATE_DESKTOP:-}" = 1
: "${DISPLAY:?Use a private X server}"
: "${CODE_ROOT:?Set CODE_ROOT to a trusted unpacked VS Code installation}"
work=$(mktemp -d)
user="$work/user"
extensions="$work/extensions"
mkdir -p "$user/User" "$extensions"
printf '%s\n' '{"telemetry.telemetryLevel":"off","update.mode":"none","extensions.autoUpdate":false,"extensions.autoCheckUpdates":false,"workbench.startupEditor":"none","workbench.enableExperiments":false,"chat.disableAIFeatures":true,"files.hotExit":"off","workbench.localHistory.enabled":false}' >"$user/User/settings.json"
export LOGVEIL_EDITOR_RESULT="$work/result.json"
"$CODE_ROOT/bin/code" --no-sandbox --user-data-dir "$user" --extensions-dir "$extensions" --disable-telemetry --install-extension "$PWD/target/logveil.vsix"
set -- "$extensions"/rchefo.logveil-*
test "$#" = 1
test -d "$1"
timeout 120 "$CODE_ROOT/code" --no-sandbox --disable-gpu --disable-dev-shm-usage --disable-telemetry --new-window --skip-welcome --skip-release-notes --disable-updates --disable-workspace-trust --disable-extensions --user-data-dir="$user" --extensions-dir="$extensions" --extensionDevelopmentPath="$1" --extensionTestsPath="$PWD/extensions/vscode/tests/host.cjs"
test -s "$LOGVEIL_EDITOR_RESULT"
cat "$LOGVEIL_EDITOR_RESULT"
printf '\n'
