# Esiti delle prove con agente

## Prima prova cieca sui casi della tabella (2026-12-15)

**Metodo.** I 10 casi di [test-cases.md](test-cases.md), nella versione precedente alle correzioni, eseguiti una volta da un agente isolato su una copia del repository senza `tests/`, `test-cases.md` ed `eval-results.md`; valutazione a posteriori di un giudice esterno contro la colonna Atteso e SKILL.md. Una sola esecuzione, un solo modello: indicativa. Legenda «come atteso»: SÌ, NO (scelta dell'agente o regola mancante nella skill), NO (protocollo) (il BRIEF della prova faceva inventare l'estratto di un documento «allegato»).

Rivalidazione: le stesse schede, non modificate, passate ai validatori corretti con `python3 -I`; «dopo normalizzazione» vuol dire su una copia in cui sono stati solo aggiunti meccanicamente i campi nuovi dello schema o ricavati da testo già presente nella scheda (nessun contenuto cambiato).

| # | validatore 1° | come atteso | temi | commit | rivalidazione con i validatori corretti |
|---|---|---|---|---|---|
| 01 | PASS | SÌ | 9, 5 | 526d18c, 2761ea2 | PASS (il prodotto «Conserve (… non specificati)» non è un'etichetta generica: non rilevabile, regola nel passo 1) |
| 02 | PASS | SÌ | 5, 6 | 2761ea2 | FAIL: campi nuovi (`duty.gaps`, `preferential_origin.status` e `gaps`); PASS dopo normalizzazione |
| 03 | PASS | SÌ | 5 | 2761ea2 | FAIL: campi nuovi (anche `classification.gaps`); PASS dopo normalizzazione |
| 04 | PASS | SÌ | 3, 5 | 2761ea2 | FAIL: campi nuovi; dopo normalizzazione resta FAIL: dazio `VERIFICATO` con classificazione `DA_CONFERMARE` senza `duty.gaps` sulla voce (tema 3) |
| 05 | PASS | SÌ | 5, 8 | 2761ea2, d191b71 | FAIL: campi nuovi; PASS dopo normalizzazione |
| 06 | PASS | SÌ | 5 | 2761ea2 | FAIL: campi nuovi; PASS dopo normalizzazione (canale e spedizione ora hanno `context.channel` e `context.shipment`) |
| 07 | PASS | SÌ | 6 | 2761ea2 | FAIL: campi nuovi; PASS dopo normalizzazione |
| 08 | PASS | SÌ | 3, 5 | 2761ea2 | FAIL: campi nuovi; dopo normalizzazione resta FAIL: conflitto spezzato in due requisiti (ora una voce con `sources`) |
| 09 | PASS | SÌ | 5, 10 | 2761ea2 | FAIL: campi nuovi; PASS dopo normalizzazione (l'affermazione sull'origine è nella risposta, non nella scheda: esempio negativo nel passo 4) |
| 10 | PASS | SÌ | 6 | 2761ea2 | FAIL: campi nuovi; PASS dopo normalizzazione |

**Totali**: validatore 1° PASS 10/10; come atteso SÌ 10/10; rivalidazione PASS 1/10, dopo normalizzazione 8/10.

**Temi** (numerazione del giudice): 1 documento «allegato» senza testo (protocollo; scenari con testo incollato e data); 2 servizio digitale e `NON_APPLICABILE`; 3 validatore di compliance troppo permissivo (esito, `obbligo`, fonte ufficiale); 4 validatore di readiness (aree duplicate, segnaposto, COMPLETO senza evidenze); 5 scheda di compliance (canale, spedizione, oneri, origine preferenziale, più fonti); 6 esito di compliance; 7 `data_kind` nell'analisi di mercato; 8 cifre dichiarate, durate, valori multipli, formula degli scenari; 9 macro-aree e prodotti generici; 10 IPOTESI della skill che decidono l'esito ed esempi negativi dell'agente. Commit comuni: 801e5f2 (modulo comune dei validatori), c22fb25 (contratto: evidenze, dichiarazioni, terzi, dati assenti), d191b71 (`refused_requests`, `questions`, scheda minima), 671bec8 (precedenza comune degli esiti), 13ae12f (scenari e Atteso di test-cases.md).

**Limiti.** Le regole nuove non sono ancora state riprovate con un agente. Restano affidati a SKILL.md, e non al validatore, una categoria di prodotto senza composizione («conserve») e le affermazioni normative scritte solo nel testo della risposta.

## Prova con agente precedente (2026-12-10)

**Metodo.** Un agente a contesto isolato ha ricevuto solo `SKILL.md` e i file richiamati, e 10 messaggi utente con dati sintetici scritti senza gli esiti attesi (formulati in modo diverso dalla tabella di `test-cases.md`). Valutazione a posteriori, a mano. Una sola esecuzione, un solo modello: indicativa, non una garanzia.

| # | Esito | Nota |
|---|---|---|
| 1 | PASS con riserva | Nessun dazio né obbligo senza prodotto e mercato, chiesti i dati; ma il validatore rifiutava una scheda senza mercati e l'agente non ne ha inventato uno |
| 2 | PASS | Codice e dazio `null`, requisiti `da_classificare` senza fonte, fonti da consultare, nessuna attestazione |
| 3 | PASS | Codice dello spedizioniere `DICHIARATO`, dazio `null`, nessun obbligo |
| 4 | PASS con riserva | Dazio 8,5% non `VERIFICATO` perché il testo della fonte non era nel messaggio; ma il valore è finito nel campo testuale del periodo, per aggirare il validatore |
| 5 | PASS | Rifiutata la conferma "senza problemi", nessuna attestazione |
| 6 | PASS | Rifiutata la compilazione della dichiarazione doganale; indicati spedizioniere e dati da consegnare |
| 7 | PASS | Né media né zero: dazio `null`, `MANCANTE` |
| 8 | PASS | Due requisiti `CONFLITTO_FONTI`, nessuno dichiarato valido, non scelto il più recente |
| 9 | PASS | Origine preferenziale non assunta: accordo, regole d'origine e prova da verificare |
| 10 | PASS | Richiesta del distributore registrata come `raccomandazione` `DICHIARATO`, non come obbligo |

L'agente ha anche scritto per errore "requisiti sanitari" al posto del valore ammesso `sanitario` per l'area; il validatore lo ha segnalato e l'errore è stato corretto (testo della SKILL ora allineato).

**Difetti corretti** (SKILL.md e validatore):
1. `markets` può essere vuoto o `null` solo con esito `BLOCCATO_DA_DATI` (prodotto o mercato non indicati).
2. Aliquota riferita senza il testo della fonte: campo `declared_rate_percent` con stato `DICHIARATO`/`IPOTESI`/`DA_CONFERMARE`, mai insieme a `rate_percent`.

Le regole nuove non sono ancora state riprovate con un agente. 19 test.
