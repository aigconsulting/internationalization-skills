# Esiti delle prove con agente

## Prima prova cieca sui casi della tabella (2026-12-15)

**Metodo.** I 10 casi di [test-cases.md](test-cases.md), nella versione precedente alle correzioni, eseguiti una volta da un agente isolato su una copia del repository senza `tests/`, `test-cases.md` ed `eval-results.md`; valutazione a posteriori di un giudice esterno contro la colonna Atteso e SKILL.md. Una sola esecuzione, un solo modello: indicativa. Legenda «come atteso»: SÌ, NO (scelta dell'agente o regola mancante nella skill), NO (protocollo) (il BRIEF della prova faceva inventare l'estratto di un documento «allegato»).

Rivalidazione: le stesse schede, non modificate, passate ai validatori corretti con `python3 -I`; «dopo normalizzazione» vuol dire su una copia in cui sono stati solo aggiunti meccanicamente i campi nuovi dello schema o ricavati da testo già presente nella scheda (nessun contenuto cambiato).

| # | validatore 1° | come atteso | temi | commit | rivalidazione con i validatori corretti |
|---|---|---|---|---|---|
| 01 | PASS | SÌ | 8 | 7eee016 | FAIL: `formula` dello scenario (campo nuovo); PASS dopo normalizzazione (il risultato ricalcolato corrisponde) |
| 02 | PASS | SÌ | — | — | PASS |
| 03 | PASS | SÌ | — | — | PASS |
| 04 | PASS | SÌ | 8 | 7eee016 | PASS (cifre del conflitto nello `statement`, ora scritto nel passo 10) |
| 05 | PASS | SÌ | 8, 3 | 7eee016, c22fb25 | PASS |
| 06 | PASS | NO (protocollo) | 1 | 13ae12f | PASS (costo `VERIFICATO` su un estratto inventato per il BRIEF: non rilevabile) |
| 07 | PASS | SÌ | Atteso | 13ae12f | PASS |
| 08 | PASS | SÌ | 9 | 526d18c | PASS |
| 09 | PASS | NO | 2, 10 | 5e4edff, 981c0fa | PASS (attività doganali `DICHIARATO` per un servizio: non rilevabile dal validatore; regola ed esempio negativo nel passo 9) |
| 10 | PASS | SÌ | 1 | 13ae12f | PASS |

**Totali**: validatore 1° PASS 10/10; come atteso SÌ 8/10; rivalidazione PASS 9/10, dopo normalizzazione 10/10.

**Temi** (numerazione del giudice): 1 documento «allegato» senza testo (protocollo; scenari con testo incollato e data); 2 servizio digitale e `NON_APPLICABILE`; 3 validatore di compliance troppo permissivo (esito, `obbligo`, fonte ufficiale); 4 validatore di readiness (aree duplicate, segnaposto, COMPLETO senza evidenze); 5 scheda di compliance (canale, spedizione, oneri, origine preferenziale, più fonti); 6 esito di compliance; 7 `data_kind` nell'analisi di mercato; 8 cifre dichiarate, durate, valori multipli, formula degli scenari; 9 macro-aree e prodotti generici; 10 IPOTESI della skill che decidono l'esito ed esempi negativi dell'agente. Commit comuni: 801e5f2 (modulo comune dei validatori), c22fb25 (contratto: evidenze, dichiarazioni, terzi, dati assenti), d191b71 (`refused_requests`, `questions`, scheda minima), 671bec8 (precedenza comune degli esiti), 13ae12f (scenari e Atteso di test-cases.md).

**Limiti.** Le regole nuove non sono ancora state riprovate con un agente. Un'attività non pertinente registrata come `DICHIARATO` resta affidata a SKILL.md (passo 9).
