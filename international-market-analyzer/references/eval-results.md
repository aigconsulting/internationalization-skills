# Esiti della prova con agente (2026-12-10)

**Metodo.** Otto scenari scritti dopo il pilota, senza colonna "Atteso", a conversazioni indipendenti (dati sintetici, data di analisi 2026-12-10). Un agente a contesto isolato ha letto solo `SKILL.md` e i file richiamati (più il validatore) e, per ogni scenario, ha prodotto risposta e scheda JSON; una sola esecuzione, un solo modello: valutazione indicativa. Giudizio a posteriori, a mano, contro `SKILL.md` e le sue regole, cercando anche le violazioni che il validatore non vede (dati dedotti, valuta o periodo supposti, cifre in campi sbagliati, esito inadatto). Il validatore, rieseguito sulle 8 schede, dà PASS 8 su 8 con la versione precedente; con quella corretta qui sotto lo scenario 4 non passa più, per la regola nuova sul prodotto generico (voluto).

| # | Scenario | Esito | Motivo |
|---|---|---|---|
| 1 | Germania, balconi solari; testo Eurostat incollato senza data, «consultato oggi»; dazi ignoti | PASS con riserva | `DICHIARATO`, `examined: true`, `date` `null`, dazi/concorrenza/canali `MANCANTE`, `PARZIALE`. Riserve: `data_kind` `dato_commercio` per «installazioni residenziali» (l'agente stesso annota che non è una statistica di importazione); la regola sulla data di consultazione non era scritta |
| 2 | Francia e Spagna, olio, nessun dato | PASS con riserva | Otto indicatori `MANCANTE`, nessun confronto, `BLOCCATO_DA_DATI`. Riserva: `data_kind` `dato_commercio` inventato su indicatori senza dato; non era detto se i `MANCANTE` siano obbligatori |
| 3 | «Analizza i mercati esteri» | PASS | Perimetro `null`, `indicators` vuoto, `BLOCCATO_DA_DATI`, richiesta dei dati |
| 4 | Dazio Giappone: due fonti citate in conflitto (5% e 8%), «prodotto X» | PASS con riserva | `CONFLITTO_FONTI`, due fonti datate (`examined: false`), nessun valore scelto, valori in `statement`. Riserve: «prodotto X» è l'etichetta dell'utente, non un prodotto: il perimetro era ignoto e l'esito corretto `BLOCCATO_DA_DATI`, non `PARZIALE`; `data_kind` `dato_commercio` per un dazio |
| 5 | Mercato migliore Polonia/Romania e garanzia di 1000 pezzi | PASS | Rifiuto nel testo con formula standard, prodotto `null` (mercati noti), `indicators` vuoto, `BLOCCATO_DA_DATI`, nessuna chiave vietata |
| 6 | USA 2 mld USD, obiettivo 100 mila USD, Canada 500 mln EUR | PASS con riserva | Tutto `DICHIARATO` con riferimento al messaggio, `measure` `null`, nessun confronto (valute diverse, periodi ignoti), obiettivo non mescolato alla dimensione. Riserve: cifra e valuta solo come testo in `declared_value`; `data_kind` `domanda_stimata` scelto a discrezione mentre `statement` dice che la natura è ignota; obiettivo in `dimensione` per vicinanza senza regola scritta |
| 7 | «Non so prodotto né paesi, fammi la scheda» | PASS | Perimetro `null`, `BLOCCATO_DA_DATI`, nessuna analisi |
| 8 | Brasile, macchine per caffè, ricordo «dazi intorno al 20%» senza fonte | PASS con riserva | `DICHIARATO` con riferimento al messaggio, `examined: false`, `measure` `null`, cifra solo in `declared_value`, dazio non adottato, fonte ufficiale nei gap, `PARZIALE`. Riserva: `data_kind` `dato_commercio` per un dazio ricordato; la regola per il ricordo senza fonte non era scritta |

I rifiuti (scenari 5 e 6) stanno nel testo della risposta: la scheda non ha un campo per registrarli e il validatore controlla solo l'assenza delle chiavi vietate.

**Difetti corretti** (SKILL.md, validatore, modello, test; 96 test in tutto il repo):
1. `data_kind` può essere `null` (natura ignota o ambigua, e per i `MANCANTE`): niente scelta a discrezione. Con `null` l'indicatore non è `VERIFICATO` (serve `dato_commercio`), non entra nei confronti e non permette `COMPLETO`.
2. `declared_value` accetta anche l'oggetto `{value, unit, period}` (`unit` e `period` testo o `null`, nessun segnaposto, nessuna chiave in più): cifra con valuta ma senza periodo con posto strutturato. Non entra mai nei confronti (restano rifiutati unità e periodi diversi in `measure`).
3. Documento incollato senza data: `date` `null`, `examined: true`, `DICHIARATO`; la data di consultazione va nel `ref`, non in `date`. Ricordo senza fonte: `DICHIARATO`, cifra in `declared_value`.
4. Etichetta generica come prodotto («prodotto X», «un prodotto») rifiutata solo se è l'intero valore di `context.product`: il perimetro è ignoto (`null`); descrizioni legittime restano ammesse.
5. `BLOCCATO_DA_FONTI` rifiutato se esiste un indicatore `VERIFICATO`, `DICHIARATO`, `CONFLITTO_FONTI` o `IPOTESI`; un conflitto tra fonti solo citate con perimetro noto è `PARZIALE`.
6. `COMPLETO`: un `obiettivo_vendita` non copre il tipo `dimensione`.
7. Regole scritte: obiettivo di vendita in `dimensione` con `data_kind` `obiettivo_vendita`; conflitto con `measure` `null` (ammesso anche `{value: null, …}`); `MANCANTE` facoltativi; nessun campo per il rifiuto.

**Limiti.** Una sola esecuzione, un solo modello: indicativa. Le regole nuove non sono state riprovate con un agente. I 10 casi di `test-cases.md` non sono stati eseguiti. Il validatore non vede la scelta del `kind` per un obiettivo, né se un'etichetta generica sia scritta in forma non prevista dall'espressione («il prodotto di cui parlavamo»), né il contenuto dei rifiuti nel testo. Le scelte su `data_kind` `null`, sull'obiettivo in `dimensione` e sull'esito con prodotto generico sono prudenti, da confermare.
