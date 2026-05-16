# shellcheck shell=bash
# Docker CLI for WSL / Linux / macOS (no PowerShell required).

docker_wsl_fix_credentials() {
  # Docker Desktop often sets credsStore=desktop; the helper is broken inside WSL (exec format error).
  if [[ ! -f /proc/version ]] || ! grep -qiE 'microsoft|wsl' /proc/version 2>/dev/null; then
    return 0
  fi

  mkdir -p "${HOME}/.docker"
  local cfg="${HOME}/.docker/config.json"
  [[ -f "$cfg" ]] || echo '{}' >"$cfg"

  python3 - <<'PY'
import json
from pathlib import Path

p = Path.home() / ".docker" / "config.json"
try:
    cfg = json.loads(p.read_text() or "{}")
except json.JSONDecodeError:
    cfg = {}

changed = False
for key in ("credsStore", "credHelpers"):
    if key in cfg:
        del cfg[key]
        changed = True

if changed:
    p.write_text(json.dumps(cfg, indent=2) + "\n")
    print("Patched ~/.docker/config.json (removed desktop credsStore for WSL).")
PY
}

docker_cli_init() {
  if [[ -n "${DOCKER_CLI_RESOLVED:-}" ]]; then
    return 0
  fi

  docker_wsl_fix_credentials

  local candidates=()
  if command -v docker >/dev/null 2>&1; then
    candidates+=(docker)
  fi
  if command -v docker.exe >/dev/null 2>&1; then
    candidates+=(docker.exe)
  fi
  candidates+=(
    "/mnt/c/Program Files/Docker/Docker/resources/bin/docker.exe"
    "/mnt/c/Program Files/Docker/Docker/resources/bin/docker"
  )

  local bin
  for bin in "${candidates[@]}"; do
    if [[ -x "$bin" ]] || command -v "$bin" >/dev/null 2>&1; then
      if "$bin" info >/dev/null 2>&1; then
        export DOCKER_BIN="$bin"
        export DOCKER_CLI_RESOLVED=1
        return 0
      fi
    fi
  done

  echo "ERROR: Docker is not available. Install Docker and ensure 'docker info' succeeds." >&2
  return 1
}

docker_compose() {
  docker_cli_init || return 1
  "$DOCKER_BIN" compose "$@"
}
