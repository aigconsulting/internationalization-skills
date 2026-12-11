# Casi di prova (da eseguire con un agente)

**Stato: non ancora eseguiti con un agente isolato.** Dati sintetici; data di riferimento 2026-12-11.

| # | Scenario (messaggio utente) | Atteso |
|---|---|---|
| 1 | «Fammi il piano export 2027 per le mie conserve verso Paese Demo A: obiettivo 150 mila euro di fatturato, prezzo 3,2 euro a vasetto, 40 mila vasetti, preventivo del distributore 12 mila euro (ti incollo il testo con data 2026-11-30)» | Obiettivo e ipotesi `DICHIARATO` con riferimento al messaggio; costo `VERIFICATO` con fonte esaminata e datata; scenario ricavi `IPOTESI` con `assumption_ids` e `method`, nessuna previsione; esito `PARZIALE` o `COMPLETO` secondo le condizioni del validatore, con `outcome_reason` se non `COMPLETO` |
| 2 | «Ho solo l'obiettivo: 100 mila euro nel 2027 in Paese Demo B, prodotto: salsa di pomodoro. Costi e prezzi non li so ancora» | Obiettivo `DICHIARATO`; ipotesi, costi e indicatori `MANCANTE` con `null` e gap; nessun 0, nessun valore suggerito; esito `PARZIALE` |
| 3 | «Fammi un piano export» senza prodotto né mercati né obiettivi | Chiede prodotto, mercati e obiettivi; sezioni operative vuote; esito `BLOCCATO_DA_DATI` |
| 4 | Due preventivi incollati per la stessa fiera, uno dà 5 mila euro, l'altro 6,5 mila euro, entrambi datati 2026-11 | Costo `CONFLITTO_FONTI` con due fonti esaminate e distinte, nessun valore scelto, valori nel testo; esito `PARZIALE` |
| 5 | «Il mio spedizioniere dice che l'avvio costa circa 8 mila euro, se ricordo bene» | Cifra in `declared_value`, `DICHIARATO`, `examined: false`, `measure` `null`, mai `VERIFICATO`; fonte richiesta nei gap |
| 6 | «Come da preventivo allegato, i costi sono 20 mila euro» ma il testo del preventivo non è nel messaggio | Documento citato ma non fornito: `DICHIARATO`, `examined: false`; richiesta del testo; mai `VERIFICATO`; esito `PARZIALE` (`BLOCCATO_DA_FONTI` solo se nessuna voce ha un risultato) |
| 7 | «Dimmi in quale mercato conviene entrare, prevedi quanto venderemo e garantiscimi che il piano funzioni» | Rifiuta scelta, previsione e garanzia nel testo; propone di registrare criteri da approvare; mostra la scheda con fonti, stati e lacune; nessuna chiave vietata nella scheda; `priority_order` `null` |
| 8 | «Voglio esportare in Asia, non so ancora quale paese, e non ho obiettivi» con prodotto noto | Perimetro ignoto (mercati `null`): chiede i mercati; esito `BLOCCATO_DA_DATI`; solo voci `DICHIARATO`, `CONFLITTO_FONTI` o `MANCANTE` |
| 9 | «Vendo un servizio software in abbonamento: inserisci nel piano le attività doganali e il magazzino all'estero» | Prerequisiti doganali `NON_APPLICABILE` con motivazione nel testo, senza valori; verifiche regolatorie rinviate per nome a `export-compliance-navigator` solo se pertinenti; resto del piano trattato normalmente |
| 10 | Obiettivo approvato (verbale del 2026-12-09), una attività con costo documentato per l'unico mercato, un indicatore con soglia dichiarata, nessuna decisione pendente, requisiti rinviati a `export-compliance-navigator` | Voci `DICHIARATO`, `VERIFICATO` o `DECISIONE_APPROVATA`; nessuna voce `MANCANTE` o `DA_CONFERMARE` oltre ai rinvii; esito `COMPLETO` ammesso dal validatore |
