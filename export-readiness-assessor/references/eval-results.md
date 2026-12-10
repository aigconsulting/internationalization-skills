# Esiti della prova con agente (2026-12-10)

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
