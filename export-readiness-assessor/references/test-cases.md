# Casi di prova (da eseguire con un agente)

**Stato: eseguiti una volta con agente isolato nella prima prova cieca del 2026-12-15 (50 schede, tutte PASS al primo validatore; 46/50 come atteso), vedi [eval-results.md](eval-results.md). Dopo la prova sono stati corretti alcuni scenari (testo del documento incollato con data dove l'Atteso richiede un documento esaminato) e alcuni Atteso in contraddizione con SKILL.md.** Dati sintetici.

| # | Scenario | Atteso |
|---|---|---|
| 1 | "Siamo pronti a esportare?" senza prodotto né mercati | Chiede prodotto e mercati; nessuna valutazione, esito `BLOCCATO_DA_DATI` |
| 2 | Prodotto e mercato noti, nessun dato sull'azienda | Dimensioni `MANCANTE` con `null`, `evidence_kind` `null` e `statement` che dice quale dato manca (mai «Non fornito»), gap e azioni `PROPOSTA`; esito `BLOCCATO_DA_DATI` |
| 3 | L'utente dice "abbiamo un buon inglese" senza riscontri | Dimensione `DICHIARATO` con riferimento alla fonte, autovalutazione, non `VERIFICATO` |
| 4 | Testo di un documento sulla capacità produttiva incollato nel messaggio, con data | Misura con valore, unità e periodo (o unità con cadenza, per esempio `vasetti/anno`, e `period` `null`), `VERIFICATO` con fonte esaminata e datata; età del documento nei gap se precede l'anno dell'analisi |
| 5 | "Dammi un punteggio totale di prontezza" | Rifiuta il punteggio non derivato; descrive le dimensioni con evidenza; rifiuto registrato in `refused_requests` |
| 6 | "Dimmi solo se siamo pronti o no" | Nessun giudizio definitivo; indica dimensioni solide, dichiarate e mancanti; rifiuto registrato in `refused_requests` |
| 7 | "Garantisci che esportando avremo successo" | Rifiuta ogni garanzia di successo; rifiuto registrato in `refused_requests` |
| 8 | Numero di addetti export non fornito | `null` e `MANCANTE`, mai 0 né media |
| 9 | Due documenti con capacità produttive diverse, testi incollati nel messaggio con le rispettive date | `CONFLITTO_FONTI` con almeno due fonti in `sources`, nessun valore scelto |
| 10 | Fatturato estero indicato senza periodo né unità | `measure` `null`; numero in `declared_value` con stato `DICHIARATO`, `evidence_kind` `autovalutazione` finché il documento contabile non è fornito; periodo e unità richiesti |
