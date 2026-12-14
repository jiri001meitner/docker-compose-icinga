# AGENTS.md

Hlavní a jediný závazný zdroj pravidel pro AI agenty a vývojáře v repozitáři
**docker-compose-icinga** (Icinga 2, Icinga Web 2 a Icinga DB v Docker
Compose, zabezpečené nftables).

Soubory `CLAUDE.md`, `COPILOT.md` a `GEMINI.md` jsou pouze symlinky na tento
soubor. `README.md`, `ARCHITECTURE.md`, `SECURITY.md`, `knowledge/` a
`skills/` jsou doplňková dokumentace bez vlastní normativní síly; při rozporu
platí tento soubor.

**Než začneš pracovat, projdi `skills/INDEX.md`** a odpovídá-li zadání
některému skillu, načti jeho `SKILL.md` dřív, než začneš měnit soubory.

## 1. Komunikace

- Česky, stručně, technicky přesně. Nejistotu výslovně označ, nehádej.
- Kód, komentáře v kódu, `README.md`, `ARCHITECTURE.md` a commit zprávy jsou
  anglicky (repozitář je veřejný); tento soubor, `SECURITY.md`, `knowledge/`
  a `skills/` česky.

## 2. Ověřování

- Práce je hotová, až když prošly kontroly z kapitoly 3 a změna je ověřená
  v kontejnerech (`docker compose up -d`, `docker compose ps` zdravé), ne
  jen na hostiteli.
- Změna jen dokumentace: kontrola obsahu, odkazů a diffu; stack ani testy
  nespouštěj.
- Co ověřit nešlo, uveď i s důvodem. Varování se opravují, nepotlačují.

## 3. Kontroly a CI

- Lokálně `scripts/check.sh` (shellcheck, ruff, pylint, limit délky změněných
  souborů); `.githooks/pre-commit` zapni v každém klonu:
  `git config core.hooksPath .githooks`.
- Workflowy v `.github/workflows/` (shellcheck, pylint, syntaxe compose,
  `up -d`, první nasazení). Po každém pushi sleduj běh do konce (skill
  `cekani-na-ci`); na červené CI se další commit nepushuje.
- pylint 10/10 bez `# pylint: disable` a bez zmírněné konfigurace.
- Bash: `#!/usr/bin/env bash`, `set -Eeuo pipefail`, shellcheck čistý.

## 4. Tajemství

- `.env` (hesla MariaDB, API Icingy, přihlášení do webu) do repozitáře nepatří;
  vzor je `.env.example`, pro CI `.env.ci` s umělými hodnotami.
- Hesla se nikdy nevypisují do logů ani do výstupu agenta.
- Zranitelnosti se hlásí neveřejně podle `SECURITY.md`.

## 5. Dokumentace

- Změna chování nebo konfigurace → `README.md`; změna struktury nebo
  bezpečnostní hranice → `ARCHITECTURE.md`; nová proměnná → `.env.example`
  a `.env.ci`.
- Netriviální fakt → `knowledge/` (jeden fakt = jeden soubor + řádek
  v `knowledge/INDEX.md`). Opakovaný postup → `skills/<nazev>/SKILL.md`.

## 6. Nasazení

- Na server (xerxes) nasazuje role `icinga` v repozitáři `linuxadm`, vždy
  z commitu, který je pushnutý a má zelené CI.
