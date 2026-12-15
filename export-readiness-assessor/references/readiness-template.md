# Modello di scheda: prontezza all'export

1. **Perimetro**: azienda (anche `null`), prodotto/servizio, mercati obiettivo (elenco), data analisi; `null` se non forniti.
2. **Esito**: `COMPLETO`, `PARZIALE`, `BLOCCATO_DA_DATI` o `BLOCCATO_DA_FONTI`, con `outcome_reason` se non `COMPLETO`.
3. **Dimensioni**: ID `DM-nn`, area (`capacita_produttiva`, `organizzazione_commerciale`, `risorse`, `competenze_linguistiche`, `prodotti`, `mercati_serviti`, `vincoli_logistici`), tipo (`evidenza`/`autovalutazione`; `null` per una voce `MANCANTE`; un dato contabile solo dichiarato è `autovalutazione`), affermazione (per una voce `MANCANTE` dire quale dato manca, mai «Non fornito»), misura (valore, unità, periodo; `null` se ignota; `period` `null` solo se l'unità include la cadenza, per esempio `t/mese`), valore dichiarato (`declared_value`, solo `DICHIARATO`, per numeri senza unità o periodo), stato, fonte (riferimento, data, esaminata sì/no) oppure `sources` (elenco, almeno due per `CONFLITTO_FONTI`), gap (età del documento se la sua data precede l'anno dell'analisi), azioni proposte. Ogni voce conta, anche due nella stessa area.
4. **Decisioni pendenti**: dati e documenti da raccogliere.
5. **Richieste rifiutate e domande**: `refused_requests` (`{request, category, reason, redirect}`, esclusa dalla scansione delle chiavi vietate; scheda minima per un rifiuto senza altri dati) e `questions` (al massimo 3 domande all'utente).

Regole di forma: campo non fornito `null`, mai 0 né segnaposto; `VERIFICATO` solo con fonte esaminata e datata; `DICHIARATO` con riferimento alla fonte; un'autovalutazione non è `VERIFICATO`; nessun punteggio totale, nessun "pronto/non pronto", nessuna garanzia di successo né conformità attestata.

Regole comuni (evidenze e fonti, affermazioni di terzi con `source.third_party`, dati assenti, perimetro, precedenza degli esiti, `refused_requests`, `questions`): [contratto comune](../../references/export-contract.md).
