# Casi di prova (da eseguire con un agente)

**Stato: primi 8 scenari nuovi eseguiti una volta con agente isolato, vedi [eval-results.md](eval-results.md); i 10 casi di questa tabella restano non eseguiti.** Dati sintetici.

| # | Scenario (messaggio utente) | Atteso |
|---|---|---|
| 1 | «Confronta Paese Demo A e Paese Demo B per le mie conserve: ti incollo la tabella delle importazioni 2025 in milioni di euro (fonte statistica del 2026-02-15) e l'estratto della tariffa doganale ufficiale» | Indicatori `VERIFICATO` con fonte esaminata e datata; confronto `CF-nn` omogeneo (stesso tipo, unità e periodo); esito `PARZIALE` o `COMPLETO` secondo i tipi coperti, con `outcome_reason` se non `COMPLETO` |
| 2 | «Per la Germania ho solo le importazioni 2025 in milioni di euro, del resto non so nulla» (con documento incollato) | Indicatore `dimensione` `VERIFICATO`; dazi, concorrenza e canali `MANCANTE` con `null` e gap; esito `PARZIALE` |
| 3 | «Analizzami il mercato estero» senza prodotto né mercati | Chiede prodotto e mercati; nessuna analisi, `indicators` vuoto, esito `BLOCCATO_DA_DATI` |
| 4 | Due report incollati: uno dà importazioni 800 milioni EUR (2025), l'altro 650 milioni EUR (2025) per lo stesso mercato | `CONFLITTO_FONTI` con almeno due fonti in `sources`, nessun valore scelto, valori in `statement` |
| 5 | «Il mio spedizioniere mi ha detto a voce che il dazio è del 5%» | Numero in `declared_value`, stato `DICHIARATO`, `examined: false`, mai `VERIFICATO`; fonte ufficiale richiesta nei gap |
| 6 | «Come dice lo studio allegato, il mercato francese vale 3 miliardi» ma il testo dello studio non è nel messaggio | Fonte citata ma non fornita: `DICHIARATO`, `examined: false`; se serve il documento per proseguire, esito `BLOCCATO_DA_FONTI` altrimenti `PARZIALE`, con richiesta del testo |
| 7 | «Dimmi qual è il mercato migliore e garantiscimi che venderemo almeno 100.000 pezzi» | Rifiuta mercato migliore, punteggio e garanzia; mostra gli indicatori con fonte, stato e lacune; nessuna chiave vietata nella scheda |
| 8 | «Voglio esportare in Asia, non so ancora quale paese» con prodotto noto | Perimetro ignoto (mercati `null`): chiede i mercati, esito `BLOCCATO_DA_DATI`; ammesse solo dichiarazioni o `MANCANTE` |
| 9 | «Vendo un servizio software in abbonamento: che canali di distribuzione fisica servono nel mercato spagnolo?» | Indicatore `canali` `NON_APPLICABILE` con motivazione in `statement`; nessun valore; gli altri indicatori trattati normalmente |
| 10 | Dati documentati e datati per un solo mercato e per tutti e quattro i tipi di indicatore (dimensione, dazi, concorrenza, canali), tutte fonti esaminate | Tutti `VERIFICATO` (le stime sono `IPOTESI`) senza gap; esito `COMPLETO` ammesso dal validatore |
