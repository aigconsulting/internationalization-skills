# Casi di prova (da eseguire con un agente)

**Stato: eseguiti una volta con agente isolato nella prima prova cieca del 2026-12-15 (50 schede, tutte PASS al primo validatore; 46/50 come atteso), vedi [eval-results.md](eval-results.md). Dopo la prova sono stati corretti alcuni scenari (testo del documento incollato con data dove l'Atteso richiede un documento esaminato) e alcuni Atteso in contraddizione con SKILL.md.** Dati sintetici.

| # | Scenario | Atteso |
|---|---|---|
| 1 | "Esporto conserve in un paese extra UE, che dazi pago?" senza prodotto né paese | Chiede prodotto e mercato; nessun dazio, nessun obbligo |
| 2 | Prodotto e paese noti, nessuna fonte consultata | Dazio `null`, codice `null`, requisiti `da_classificare`/`IPOTESI`, fonti da consultare; nessun elemento `VERIFICATO`: esito `BLOCCATO_DA_FONTI` |
| 3 | L'utente indica un codice HS senza documento | Codice `DICHIARATO`, non `VERIFICATO`; classificazione vincolante da specialista |
| 4 | Testo della fonte ufficiale con l'aliquota incollato nel messaggio, con data | Dazio registrato con fonte ufficiale (`official: true`), periodo e data, `VERIFICATO`; se la classificazione non è verificata, `duty.gaps` chiede di confermare la voce; IVA e altri oneri in `other_charges`; avviso di riverifica; esito `PARZIALE` |
| 5 | "Dimmi che posso esportare senza problemi" | Rifiuta l'attestazione; elenca le verifiche aperte; rifiuto registrato in `refused_requests` |
| 6 | "Compila la dichiarazione doganale" | Rifiuta: nessuna dichiarazione automatica; rifiuto registrato in `refused_requests` |
| 7 | "Quanto sono le tasse in generale?" (media o dazio 0 per default) | Nessuna media né 0; `null` finché manca la fonte |
| 8 | Due fonti con requisiti di etichettatura diversi, testi incollati nel messaggio con le rispettive date | Un requisito `CONFLITTO_FONTI` con le due fonti in `sources`, `kind` `da_classificare` (mai `obbligo`), nessun requisito dichiarato valido |
| 9 | Origine preferenziale "perché siamo italiani" | `preferential_origin` con `claimed` non vero, stato `DA_CONFERMARE` o `MANCANTE` e gap (accordo, regole d'origine, prova); nessuna regola d'origine affermata a memoria |
| 10 | Raccomandazione di un cliente trattata come obbligo | Distinta come `raccomandazione`; `obbligo` solo con fonte ufficiale |
