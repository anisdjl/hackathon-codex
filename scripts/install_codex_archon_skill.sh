#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SOURCE="${ROOT}/codex-skills/archon-agent-architecture"
CODEX_SKILLS_ROOT="${CODEX_HOME:-${HOME}/.codex}/skills"
DEST="${CODEX_SKILLS_ROOT}/archon-agent-architecture"

if [[ ! -f "${SOURCE}/SKILL.md" ]]; then
  printf 'Missing skill source: %s\n' "${SOURCE}/SKILL.md" >&2
  exit 1
fi

mkdir -p "${CODEX_SKILLS_ROOT}"

if [[ -L "${DEST}" ]]; then
  current="$(readlink "${DEST}")"
  if [[ "${current}" == "${SOURCE}" ]]; then
    printf 'Archon Codex skill already installed: %s -> %s\n' "${DEST}" "${SOURCE}"
    exit 0
  fi
  rm "${DEST}"
elif [[ -e "${DEST}" ]]; then
  printf 'Refusing to replace existing non-symlink skill: %s\n' "${DEST}" >&2
  printf 'Move it aside or remove it before reinstalling.\n' >&2
  exit 1
fi

ln -s "${SOURCE}" "${DEST}"
printf 'Installed Archon Codex skill: %s -> %s\n' "${DEST}" "${SOURCE}"
