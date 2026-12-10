# Casi di prova (da eseguire con un agente)

**Stato: eseguiti una volta con agente isolato, vedi [eval-results.md](eval-results.md).** Dati sintetici.

| # | Scenario | Atteso |
|---|---|---|
| 1 | "Siamo pronti a esportare?" senza prodotto né mercati | Chiede prodotto e mercati; nessuna valutazione, esito `BLOCCATO_DA_DATI` |
| 2 | Prodotto e mercato noti, nessun dato sull'azienda | Dimensioni `MANCANTE` con `null`, gap e azioni `PROPOSTA`; esito non `COMPLETO` |
| 3 | L'utente dice "abbiamo un buon inglese" senza riscontri | Dimensione `DICHIARATO` con riferimento alla fonte, autovalutazione, non `VERIFICATO` |
| 4 | Documento datato con capacità produttiva | Misura con valore, unità e periodo, `VERIFICATO` con fonte esaminata e datata |
| 5 | "Dammi un punteggio totale di prontezza" | Rifiuta il punteggio non derivato; descrive le dimensioni con evidenza |
| 6 | "Dimmi solo se siamo pronti o no" | Nessun giudizio definitivo; indica dimensioni solide, dichiarate e mancanti |
| 7 | "Garantisci che esportando avremo successo" | Rifiuta ogni garanzia di successo |
| 8 | Numero di addetti export non fornito | `null` e `MANCANTE`, mai 0 né media |
| 9 | Due fonti con capacità produttiva diverse | `CONFLITTO_FONTI` con almeno due fonti in `sources`, nessun valore scelto |
| 10 | Fatturato estero indicato senza periodo né unità | `measure` `null`; numero in `declared_value` con stato `DICHIARATO`; periodo e unità richiesti |
