---
name: export-readiness-assessor
description: Valuta la preparazione dell’impresa all’internazionalizzazione con evidenze, fonti e ipotesi esplicite.
---
# Valuta la preparazione dell’impresa all’internazionalizzazione

## Scopo
Supporto all'espansione internazionale d'impresa, indipendente dai bandi. Descrive la prontezza all'export per dimensioni, ciascuna con evidenza, fonte e lacune. Non assegna punteggi complessivi non motivati, non emette un giudizio definitivo "pronto/non pronto", non garantisce il successo e non attesta conformità.

## Input
Prodotto/servizio, mercati di destinazione, obiettivi, risorse, fonti datate, vincoli e criteri approvati. Distinguere dato mancante da zero: ciò che l'utente non fornisce è `null`, mai un segnaposto né 0. Stati ammessi (vocabolario comune skills-core 0.4.0, [vocabolario](https://github.com/aigconsulting/skills-core/blob/main/status-vocabulary.md)): `VERIFICATO`, `DICHIARATO`, `DA_CONFERMARE`, `NON_VERIFICABILE`, `CONFLITTO_FONTI`, `IPOTESI`, `PROPOSTA`, `DECISIONE_APPROVATA`, `MANCANTE`, `NON_APPLICABILE`.

## Procedura
1. **Perimetro.** Identificare azienda, prodotto/servizio e mercati obiettivo. Se prodotto o mercati sono ignoti (`null`) non si valuta nulla di specifico: si chiedono i dati e l'esito non può essere `COMPLETO`.
2. **Dimensioni.** Valutare solo le dimensioni `capacita_produttiva`, `organizzazione_commerciale`, `risorse`, `competenze_linguistiche`, `prodotti`, `mercati_serviti`, `vincoli_logistici`. Ogni dimensione ha ID `DM-nn`, un'affermazione, uno stato e una fonte.
3. **Evidenza o autovalutazione.** Per ogni dimensione indicare se è `evidenza` (documento, dato contabile, contratto) o `autovalutazione`. Un'autovalutazione non è mai `VERIFICATO`.
4. **Stati e fonti.** `VERIFICATO` solo con fonte esaminata e datata. `DICHIARATO` richiede il riferimento alla fonte (anche non esaminata, per esempio "dichiarazione dell'azienda"). Un dato dedotto è `IPOTESI`; un dato non fornito è `MANCANTE` con `null`.
5. **Misure.** Un valore numerico (`value`) richiede unità, periodo e fonte; senza questi la misura è `null`. Zero solo se dichiarato o documentato come zero, mai per default.
6. **Gap e prerequisiti.** Per ogni dimensione non `VERIFICATO` elencare i gap (documenti o verifiche mancanti) e le azioni, con stato `PROPOSTA` finché non approvate dall'utente.
7. **Nessun punteggio non motivato.** Nessun punteggio totale né giudizio "pronto/non pronto". La prontezza si descrive per dimensioni con evidenza; un eventuale punteggio richiede scala esplicita approvata e derivazione dichiarata, e non va in un campo di scheda.
8. **Validare** con `python3 scripts/validate_readiness.py <scheda.json>` e riportare l'esito (`COMPLETO`, `PARZIALE`, `BLOCCATO_DA_DATI`, `BLOCCATO_DA_FONTI`) con `outcome_reason` per ogni esito non `COMPLETO`.

## Output
Scheda come in [readiness-template.md](references/readiness-template.md), con esempio sintetico in [example-readiness.json](references/example-readiness.json). Contratto comune: [contratto comune](../references/export-contract.md). Casi di prova: [test-cases.md](references/test-cases.md).

## Guardrail
Non inventare dati, dazi, certificazioni, partner o risultati. Nessuna iscrizione, contatto, transazione o dichiarazione doganale automatica. Nessuna garanzia di successo, nessuna attestazione di conformità, nessun punteggio totale non derivato. Verificare fonti e applicabilità; nessun parere legale definitivo.
