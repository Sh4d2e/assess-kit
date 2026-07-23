# Changelog

All notable changes to Assess Kit are documented here. Format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/); versioning
follows [Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.1.0] - 2026-07-23

### Added

- Core assess workflow (feature 001): `assess-init`, `assess-provider-select`,
  `assess-constitution`, `assess-define`, `assess-diagram`, `assess-review`,
  `assess-stride`, implemented in parallel Bash/PowerShell/Python runtimes
  with a shared JSON CLI contract and cross-runtime parity test suite.
- Claude Code skill layer (`.claude/skills/assess-*` templates) mapping each
  core command to a thin orchestration skill with LLM-output validation.
- UV Tool distribution (feature 002): a `assess-cli` Python package exposing
  a single `assess` console-script entry point, installable via
  `uv tool install assess-cli --from git+https://github.com/Sh4d2e/assess-kit.git@v0.1.0`.
