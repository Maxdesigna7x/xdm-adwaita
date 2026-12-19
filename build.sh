#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
if [[ -z ${ECJ_JAR:-} ]]; then
  ECJ_JAR="$tmp/ecj.jar"
  curl -fL --retry 3 -o "$ECJ_JAR" https://repo.maven.apache.org/maven2/org/eclipse/jdt/ecj/3.41.0/ecj-3.41.0.jar
fi
echo "47bda183cd94a8bdb704f5b35690224f75b7d2fb563c8b8f9bbcfab987c3029b  $ECJ_JAR" | sha256sum -c -
"${JAVA:-java}" -jar "$ECJ_JAR" -17 -proc:none --system "$HOME/.local/opt/xdm-app-9.0.13/lib/runtime" --add-modules xdm.app --add-exports xdm.app/xdm.app.ui.components=ALL-UNNAMED --add-exports xdm.app/xdm.app.ui.screens=ALL-UNNAMED --add-exports xdm.app/xdm.manager=ALL-UNNAMED --add-exports xdm.app/xdm.core.downloaders=ALL-UNNAMED --add-exports xdm.app/xdm.core.downloaders.web=ALL-UNNAMED --add-exports xdm.app/xdm.core.downloaders.web.http=ALL-UNNAMED --add-exports xdm.app/xdm.app.ytdlp=ALL-UNNAMED -d app/bridge src/Bridge.java
