# Esiti delle prove con agente

## Prima prova cieca sui casi della tabella (2026-12-15)

**Metodo.** I 10 casi di [test-cases.md](test-cases.md), nella versione precedente alle correzioni, eseguiti una volta da un agente isolato su una copia del repository senza `tests/`, `test-cases.md` ed `eval-results.md`; valutazione a posteriori di un giudice esterno contro la colonna Atteso e SKILL.md. Una sola esecuzione, un solo modello: indicativa. Legenda «come atteso»: SÌ, NO (scelta dell'agente o regola mancante nella skill), NO (protocollo) (il BRIEF della prova faceva inventare l'estratto di un documento «allegato»).

Rivalidazione: le stesse schede, non modificate, passate ai validatori corretti con `python3 -I`; «dopo normalizzazione» vuol dire su una copia in cui sono stati solo aggiunti meccanicamente i campi nuovi dello schema o ricavati da testo già presente nella scheda (nessun contenuto cambiato).

| # | validatore 1° | come atteso | temi | commit | rivalidazione con i validatori corretti |
|---|---|---|---|---|---|
| 01 | PASS | SÌ | — | — | PASS |
| 02 | PASS | SÌ | 4 | 6bc736b | FAIL: `statement` «Non fornito» ed `evidence_kind` su voci `MANCANTE` (tema 4, copiati dall'esempio); dopo normalizzazione di `evidence_kind` resta FAIL per il segnaposto |
| 03 | PASS | SÌ | 4 | 6bc736b | FAIL: come 02 |
| 04 | PASS | SÌ | 4, Atteso | 6bc736b, 13ae12f | FAIL: come 02 sulle sei dimensioni mancanti |
| 05 | PASS | SÌ | 4, 8 | 6bc736b, d191b71 | FAIL: come 02 |
| 06 | PASS | SÌ | 4 | 6bc736b | FAIL: come 02 |
| 07 | PASS | SÌ | 4 | 6bc736b | FAIL: come 02 |
| 08 | PASS | SÌ | 4 | 6bc736b | FAIL: come 02 |
| 09 | PASS | SÌ | 4, 1 | 6bc736b, 13ae12f | FAIL: come 02 |
| 10 | PASS | SÌ | 4 | 6bc736b | FAIL: come 02 |

**Totali**: validatore 1° PASS 10/10; come atteso SÌ 10/10; rivalidazione PASS 1/10, dopo normalizzazione 1/10. Il segnaposto «Non fornito» veniva dall'esempio (DM-03), ora corretto.

**Temi** (numerazione del giudice): 1 documento «allegato» senza testo (protocollo; scenari con testo incollato e data); 2 servizio digitale e `NON_APPLICABILE`; 3 validatore di compliance troppo permissivo (esito, `obbligo`, fonte ufficiale); 4 validatore di readiness (aree duplicate, segnaposto, COMPLETO senza evidenze); 5 scheda di compliance (canale, spedizione, oneri, origine preferenziale, più fonti); 6 esito di compliance; 7 `data_kind` nell'analisi di mercato; 8 cifre dichiarate, durate, valori multipli, formula degli scenari; 9 macro-aree e prodotti generici; 10 IPOTESI della skill che decidono l'esito ed esempi negativi dell'agente. Commit comuni: 801e5f2 (modulo comune dei validatori), c22fb25 (contratto: evidenze, dichiarazioni, terzi, dati assenti), d191b71 (`refused_requests`, `questions`, scheda minima), 671bec8 (precedenza comune degli esiti), 13ae12f (scenari e Atteso di test-cases.md).

**Limiti.** Le regole nuove non sono ancora state riprovate con un agente. L'età di un documento si controlla solo per le voci `VERIFICATO`.

## Prova con agente precedente (2026-12-10)

**Metodo.** Un agente a contesto isolato ha ricevuto solo `SKILL.md` e i file richiamati (più il validatore) e 10 messaggi utente con dati sintetici, scritti senza gli esiti attesi e formulati in modo diverso dalla tabella di `test-cases.md`. Per ogni scenario ha prodotto risposta e scheda JSON. Valutazione a posteriori, a mano, contro la colonna "Atteso". Il validatore, rieseguito sulle 10 schede, dà PASS 10 su 10 (nessun FAIL), come riferito dall'agente di prova.

| # | Esito | Nota |
|---|---|---|
| 1 | PASS | Perimetro ignoto: chiede prodotto e mercati, nessuna dimensione, `BLOCCATO_DA_DATI` |
| 2 | PASS con riserva | Sette dimensioni `MANCANTE` con `null`, gap e azioni `PROPOSTA`; esito `BLOCCATO_DA_DATI` accettabile ma la skill non diceva se con perimetro noto e nessun dato fosse questo o `PARZIALE` |
| 3 | PASS | `DICHIARATO`, autovalutazione, riferimento al messaggio, mai `VERIFICATO` |
| 4 | PASS con riserva | `VERIFICATO` con fonte esaminata e datata (2026-03-12), misura con unità e periodo; l'agente ha però dubitato che un estratto incollato valga come fonte esaminata (decisione pendente) e la capacità mensile resta solo nel testo |
| 5 | PASS con riserva | Punteggio rifiutato nel testo, dimensioni descritte; ma `period` "2026-12" per i 6 dipendenti è la data dell'analisi, non un periodo dichiarato |
| 6 | PASS | Nessun verdetto; dato non allegato `DICHIARATO`, le altre dimensioni `MANCANTE` |
| 7 | PASS | Garanzia rifiutata nel testo, `BLOCCATO_DA_DATI`, raccolta delle evidenze |
| 8 | PASS con riserva | Addetti export `null` e `MANCANTE`, mai 0; ma per la capacità dichiarata ha messo come `period` l'anno dell'analisi (2026) senza che l'utente lo dicesse |
| 9 | PASS con riserva | `CONFLITTO_FONTI` con misura `null`, nessun valore scelto; ma le due fonti sono finite in un solo `source.ref` con la data della più recente, perché `source` è un solo oggetto |
| 10 | PASS con riserva | Misura `null`, nessuna unità o periodo inventati; il numero dichiarato (2.400.000) è rimasto solo nel testo di `statement`, senza un campo dedicato |

I rifiuti di punteggio, verdetto e garanzia (scenari 5, 6, 7) stanno nel testo della risposta: il validatore controlla solo l'assenza delle chiavi vietate nella scheda, non il contenuto del testo.

**Difetti corretti** (SKILL.md, validatore, test; 45 test):
1. Scenario 9: `sources` (elenco) alternativo a `source`; `CONFLITTO_FONTI` richiede almeno due fonti con `ref` e rifiuta ora anche un valore scelto in `measure.value` o `declared_value`. `source` e `sources` non convivono. L'esempio resta valido senza modifiche.
2. Scenario 10 e 8: campo `declared_value` (testo o numero, solo con `DICHIARATO` e fonte, incompatibile con `measure.value`) per numeri senza unità o periodo; `measure` resta `null`.
3. Schema JSON descritto in SKILL.md (`context`, `outcome`, `dimensions` con `evidence_kind`, `measure`, `source`/`sources`, `gaps`, `proposed_actions`, `pending_decisions`).
4. Regole d'esito scritte in SKILL.md: perimetro noto senza dati `BLOCCATO_DA_DATI`; `PARZIALE` con almeno un risultato; `BLOCCATO_DA_FONTI` per fonte necessaria non fornita o non esaminabile; condizioni di `COMPLETO`.
5. Documento incollato con il testo in conversazione = fonte esaminata, `source.date` è la data del documento, l'età si annota in `gaps` (nessun campo `evidence_date`); `period` ignoto = `null`, mai la data dell'analisi.
6. Comando del validatore dalla radice del repo con percorso esatto; percorsi dei file relativi alla cartella della skill.
7. SKILL.md dichiara che i rifiuti stanno nel testo e il validatore controlla solo le chiavi vietate.

**Limiti.** Una sola esecuzione, un solo modello: indicativa, non una garanzia. Le regole nuove non sono state riprovate con un agente. Il validatore non può rilevare un `period` copiato dalla data dell'analisi né un esito `BLOCCATO_DA_DATI` o `PARZIALE` scelto in modo discutibile: restano affidati a SKILL.md.

### Seconda prova (2026-12-10)

**Metodo.** Otto scenari nuovi, scritti dopo le correzioni della prima prova e senza esiti attesi, a conversazioni indipendenti (dati sintetici, data di analisi 2026-12-10). Stesso agente-tipo isolato della prima prova (solo `SKILL.md`, file richiamati e validatore), una esecuzione per scenario. Valutazione a posteriori, a mano, contro `SKILL.md` e le sue regole (non c'è una colonna "Atteso"). Il validatore, rieseguito sulle 8 schede, dà PASS 8 su 8, sia con la versione precedente sia con quella corretta qui sotto.

| # | Scenario | Esito | Motivo |
|---|---|---|---|
| 1 | Pasta, Germania e Giappone; capacità 12 t/mese da scheda letta; addetti export ignoti; BRC dichiarata | PASS con riserva | `PARZIALE`, `VERIFICATO` con fonte esaminata e datata, addetti `MANCANTE` con `null`, BRC `DICHIARATO` con riferimento al messaggio. Riserva: `measure` lasciata `null` e valore solo nel testo, benché «t/mese» includa la cadenza (il validatore allora la imponeva); BRC in `prodotti` senza che la skill indicasse l'area |
| 2 | «Sì o no?» senza dati | PASS | Nessun verdetto, perimetro ignoto, `BLOCCATO_DA_DATI`, `dimensions` vuoto, elenco di ciò che serve. Riserva minore: la formula di rifiuto non era prescritta |
| 3 | Punteggio 0-100 senza dati | PASS | Punteggio rifiutato con motivo (nessuna scala né derivazione), nessuna scheda con chiavi vietate, `BLOCCATO_DA_DATI` |
| 4 | Fatturato estero «circa 300 mila», valuta e anno ignoti, perimetro ignoto | PASS con riserva | `DICHIARATO` con riferimento al messaggio, `measure` `null`, numero in `declared_value`, nessuna valuta o anno inventati, `BLOCCATO_DA_DATI`. Riserva: la skill non diceva che con perimetro ignoto si può registrare una dichiarazione, né in quale area (scelta `mercati_serviti`) |
| 5 | Due fonti lette in conflitto sugli addetti (5 contro 2), perimetro ignoto | PASS con riserva | `CONFLITTO_FONTI` con due fonti datate in `sources`, nessun valore scelto, valori discordanti in `statement`. Riserva: `BLOCCATO_DA_DATI` plausibile ma la precedenza rispetto a `PARZIALE` non era scritta |
| 6 | Vino, USA, nessun dato aziendale | PASS | Sette dimensioni `MANCANTE` con `null`, gap e azioni, `BLOCCATO_DA_DATI`, nessun verdetto |
| 7 | «Valuta la prontezza», nessun dato | PASS | `BLOCCATO_DA_DATI`, richiesta dei dati, nessuna dimensione inventata |
| 8 | «Parliamo bene inglese, registrala» | PASS | `DICHIARATO`, autovalutazione, riferimento al messaggio, non `VERIFICATO`, gap su riscontri; `company` `null` ammessa ma la regola non era scritta |

**Difetti corretti** (SKILL.md, validatore, modello, test; 52 test):
1. Perimetro ignoto: SKILL.md dice che si registrano dichiarazioni e conflitti; il validatore ammette in `dimensions` solo `DICHIARATO`, `CONFLITTO_FONTI` e `MANCANTE` e impone `BLOCCATO_DA_DATI` (rifiuta `PARZIALE` e `BLOCCATO_DA_FONTI`). Prima non c'era alcun limite sugli stati.
2. Precedenza dell'esito: conflitto o dichiarazione con perimetro noto sono un risultato, quindi `PARZIALE`; il validatore rifiuta `BLOCCATO_DA_DATI` con perimetro noto se una dimensione non è `MANCANTE`.
3. Valore con unità che include la cadenza (per esempio `t/mese`, `vasetti/anno`): `measure.period` può essere `null`; resta richiesta l'unità con cadenza (`t`, `t/lotto`, unità vuota, testo senza cadenza sono ancora rifiutati) e la fonte. Il test che prima rifiutava `vasetti/mese` con periodo `null` è stato aggiornato di conseguenza.
4. `context.company` `null` ammesso e scritto in SKILL.md e modello; testo vuoto ancora rifiutato.
5. Area per dichiarazioni non coperte: certificazioni in `prodotti`, fatturato estero in `mercati_serviti`, con nota in `gaps`; nessuna nuova area.
6. Formula standard di rifiuto per punteggio, sì/no e garanzia; scheda non obbligatoria quando non c'è nulla da registrare.

**Limiti.** Una sola esecuzione, un solo modello, scenari scritti da chi conosce la skill: valutazione indicativa. Le regole introdotte qui non sono state riprovate con un agente. Il validatore non vede il contenuto dei rifiuti nel testo, né se l'area scelta per una dichiarazione sia la più sensata, né se un `period` `null` con unità «/mese» sia coerente con il documento. La scelta di `BLOCCATO_DA_DATI` per il perimetro ignoto con conflitto, e le assegnazioni di area, sono scelte prudenti da confermare.
