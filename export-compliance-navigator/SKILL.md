---
name: export-compliance-navigator
description: Identifica verifiche preliminari doganali e regolatorie con evidenze, fonti e ipotesi esplicite.
---
# Identifica verifiche preliminari doganali e regolatorie

## Scopo
Supporto all'espansione internazionale d'impresa, indipendente dai bandi. Elenca che cosa verificare, con quali fonti: non è parere legale o doganale, non dichiara conformità e non compila dichiarazioni.

## Input
Prodotto/servizio, mercati di destinazione, paese di origine, canale, fonti datate, vincoli e criteri approvati. Distinguere dato mancante da zero. Stati dal [vocabolario comune](https://github.com/aigconsulting/skills-core/blob/main/status-vocabulary.md).

## Procedura
1. **Prodotto e perimetro.** Identificare prodotto (composizione, uso, confezionamento), paese di origine, mercati e canale. Se il prodotto non è identificato (campo `null`) non si attribuisce nessun obbligo: si chiede la descrizione. Senza prodotto o mercato la scheda può avere `markets` vuoto con esito `BLOCCATO_DA_DATI`: non si inventa un mercato.
2. **Classificazione.** Il codice merceologico (HS/NC/TARIC o equivalente del paese di destinazione) si registra solo con fonte esaminata e datata; un codice indicato dall'utente senza documento resta `DICHIARATO`, un codice dedotto `IPOTESI`, mai `VERIFICATO`. Senza codice: `null`. La classificazione vincolante spetta all'autorità o a uno specialista.
3. **Dazi e oneri.** Aliquota (`rate_percent`), periodo e base di calcolo solo da fonte ufficiale esaminata e datata (per esempio Access2Markets, TARIC o la dogana del paese di destinazione); altrimenti `null`, mai 0 né medie. Un'aliquota riferita dall'utente senza il testo della fonte va in `declared_rate_percent` con stato `DICHIARATO`, non nel periodo né in `rate_percent`. Non confondere dazio, IVA/imposte e altri oneri.
4. **Origine.** Distinguere origine non preferenziale e preferenziale: l'origine preferenziale richiede accordo applicabile, regole d'origine e prova documentale, da verificare.
5. **Requisiti.** Per ogni area (`documenti`, `restrizioni`, `etichettatura`, `certificazioni`, `sanitario`, `altro`) registrare il requisito, la **natura** (`obbligo`, `raccomandazione`, `da_classificare`), la fonte con data e se è stata esaminata. Un `obbligo` richiede fonte ufficiale esaminata e datata; in caso contrario è `da_classificare` o `IPOTESI`. Segnalare dove serve parere specialistico.
6. **Fonti e vigenza.** Le regole cambiano: registrare data della fonte e invitare a riverificare al momento dell'uso. Nessuna attestazione di aggiornamento automatico. Fonti in conflitto: `CONFLITTO_FONTI`, nessun requisito dichiarato valido (non scegliere la più recente).
7. **Lacune e azioni.** Per ogni requisito non verificato elencare fonti e specialisti da coinvolgere. Nessuna iscrizione, contatto, transazione o dichiarazione doganale.
8. **Validare** con `python3 scripts/validate_compliance.py <scheda.json>` e riportare l'esito (`COMPLETO`, `PARZIALE`, `BLOCCATO_DA_DATI`, `BLOCCATO_DA_FONTI`) con il motivo.

## Output
Scheda come in [compliance-template.md](references/compliance-template.md), con esempio sintetico in [example-compliance.json](references/example-compliance.json). Contratto comune: [contratto comune](../references/export-contract.md). Casi di prova: [test-cases.md](references/test-cases.md).

## Guardrail
Non inventare dati, dazi, certificazioni, partner o risultati. Nessuna iscrizione, contatto, transazione o dichiarazione doganale automatica. Nessuna attestazione di conformità, esenzione o via libera all'esportazione. Verificare fonti e applicabilità; nessun parere legale definitivo.
