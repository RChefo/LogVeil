#!/bin/sh
# Alternate local packaging for daemons whose legacy builder only supports the host CPU.
# Run after prepare.py --arch arm64. Never writes an existing tag.
set -eu
tag=${1:-logveil:arm64}
if docker image inspect "$tag" >/dev/null 2>&1; then
  echo "Choose an unused image tag" >&2
  exit 1
fi
folder=$(mktemp -d)
trap 'rm -f "$folder/files.tar" "$folder/logveil" "$folder/licenses/PROVISIONAL-MIT" "$folder/licenses/THIRD-PARTY.txt" "$folder/presets/"*.json
rmdir "$folder/licenses" "$folder/presets" "$folder"' EXIT
mkdir "$folder/licenses" "$folder/presets"
cp target/docker-context/bin/arm64/logveil "$folder/"
chmod 755 "$folder/logveil"
cp target/docker-context/bin/arm64/THIRD-PARTY.txt "$folder/licenses/"
cp target/docker-context/LICENSE "$folder/licenses/PROVISIONAL-MIT"
cp target/docker-context/presets/*.json "$folder/presets/"
tar -cf "$folder/files.tar" -C "$folder" logveil licenses presets
docker import --platform linux/arm64 \
  --change 'USER 65532:65532' \
  --change 'LABEL org.opencontainers.image.title="LogVeil" org.opencontainers.image.version="0.1.0-rc.3"' \
  --change 'ENTRYPOINT ["/logveil"]' \
  --change 'CMD ["redact","--profile","strict"]' "$folder/files.tar" "$tag"
test "$(docker image inspect --format '{{.Architecture}}' "$tag")" = arm64
