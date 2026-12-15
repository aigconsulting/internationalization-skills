# Modello di scheda: piano export

1. **Perimetro**: prodotto, mercati (elenco), orizzonte (`horizon`), data della scheda; `null` se non forniti.
2. **Esito**: `COMPLETO`, `PARZIALE`, `BLOCCATO_DA_DATI` o `BLOCCATO_DA_FONTI`, con `outcome_reason` se non `COMPLETO`.
3. **Criteri** (`CR-nn`) e **priorità dei mercati** (`PM-nn`): ordine solo con criteri e priorità `DECISIONE_APPROVATA`; altrimenti `priority_order` `null`.
4. **Obiettivi** (`OB-nn`): valore, unità e periodo in `measure`; `DICHIARATO` o `DECISIONE_APPROVATA`, mai `VERIFICATO`.
5. **Ipotesi di calcolo** (`AS-nn`): valore solo da fonte, dichiarazione o decisione.
6. **Attività** (`AT-nn`): mercato, canale, date parziali, obiettivi collegati, dipendenze senza cicli.
7. **Costi** (`CS-nn`): per attività; valore con unità, periodo e fonte oppure `MANCANTE` con `null`.
8. **Scenari** (`SC-nn`): calcolo condizionato dalle ipotesi dichiarate (`IPOTESI`), con metodo; nessuna previsione.
9. **Indicatori** (`KP-nn`): per obiettivo, con soglia dichiarata o approvata.
10. **Prerequisiti** (`PR-nn`) e rinvii per nome (`export-compliance-navigator`, `investment-simulation-skills`, `business-funding-skills`).
11. **Decisioni pendenti**: dati, documenti e approvazioni da raccogliere.
12. **Richieste rifiutate e domande**: `refused_requests` (`{request, category, reason, redirect}`, esclusa dalla scansione delle chiavi vietate; scheda minima per un rifiuto senza altri dati) e `questions` (al massimo 3 domande all'utente).

Per ogni voce: stato, fonte (riferimento, data, esaminata sì/no), gap, azioni `PROPOSTA`.
Regole di forma: campo non fornito `null`, mai 0 né segnaposto; periodi strutturati (`2027`, `2027-Q2`, `2027-01/2027-06`); cifre solo nei campi numerici; `VERIFICATO` solo con fonte esaminata e datata; nessuna previsione, punteggio, classifica, garanzia, raccomandazione di scelta o parere.

Regole comuni (evidenze e fonti, affermazioni di terzi con `source.third_party`, dati assenti, perimetro, precedenza degli esiti, `refused_requests`, `questions`): [contratto comune](../../references/export-contract.md).
