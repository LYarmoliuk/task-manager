# Changelog

Формат: [Keep a Changelog](https://keepachangelog.com/uk/1.1.0/); версії API — SemVer.

## [Unreleased]

### Added

- CAPA-1: `app/ops_guard.py`, стримування відмов залежностей `app/main.py`; RB-002; алерт A-005; `docs/maintenance-plan.md`.

- Інцидент INC-001 (симуляція): документація legacy-компонента, fault-injection, тест відмов.

- Управління змінами: `RFC-001`, Impact Analysis (7 рівнів), протокол й регламент CCB, Release Checklist.

- Експлуатаційний пакет: runbook `RB-001`, розділ ISD «Експлуатаційна документація», `docs/slo.yaml`.

- Документація як код: база знань MkDocs Material, OpenAPI-контракт `docs/api/openapi.yaml`, CI-конвеєр `docs.yml`.
- Ендпоінт `GET /api/v2/stats` (краш-тест ЛР№10) описано в контракті.

### Changed

- Документи ЛР№10 перенесено в `docs/architecture/`, додано front matter-паспорти й CODEOWNERS.
