# Esiti della prova con agente (2026-12-10)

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
