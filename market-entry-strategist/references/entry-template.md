# Modello di scheda: strategie di ingresso e canali

1. **Perimetro**: prodotto, mercati (elenco), data della scheda; `null` se non forniti.
2. **Esito**: `COMPLETO`, `PARZIALE`, `BLOCCATO_DA_DATI` o `BLOCCATO_DA_FONTI`, con `outcome_reason` se non `COMPLETO`.
3. **Opzioni** (`OP-nn`): mercato e modalità (`vendita_diretta`, `distributore`, `agente`, `ecommerce`, `presenza_locale`), mai `VERIFICATO`.
4. **Valutazioni** (`EV-nn`): per opzione e dimensione (`costi`, `controllo`, `margini`, `rischi`, `tempi`, `vincoli`); misura con unità, periodo e fonte solo se `VERIFICATO`, `DICHIARATO` o `DECISIONE_APPROVATA`; controllo e rischi senza misura; vincoli rinviati per nome a `export-compliance-navigator`.
5. **Partner e disponibilità** (`PA-nn`): solo con evidenza (fonte con riferimento); altrimenti `partner` `null`.
6. **Responsabilità contrattuali** (`CT-nn`): temi da verificare, `DA_CONFERMARE` finché non c'è un documento esaminato o una dichiarazione.
7. **Confronti** (`CF-nn`): stessa dimensione, stesso mercato, modalità diverse; unità e periodo omogenei; `limits` se gli stati differiscono. Nessun vincitore.
8. **Decisioni pendenti**: dati, preventivi e documenti da raccogliere.
9. **Richieste rifiutate e domande**: `refused_requests` (`{request, category, reason, redirect}`, esclusa dalla scansione delle chiavi vietate; scheda minima per un rifiuto senza altri dati) e `questions` (al massimo 3 domande all'utente).

Per ogni voce: stato, fonte (riferimento, data, esaminata sì/no), gap, azioni `PROPOSTA`.
Regole di forma: campo non fornito `null`, mai 0 né segnaposto; periodi strutturati (`2027`, `2027-Q2`, `2027-01/2027-06`); cifre solo nei campi numerici; `VERIFICATO` solo con fonte esaminata e datata; nessuna modalità migliore, punteggio, previsione, garanzia, raccomandazione di scelta o parere.

Regole comuni (evidenze e fonti, affermazioni di terzi con `source.third_party`, dati assenti, perimetro, precedenza degli esiti, `refused_requests`, `questions`): [contratto comune](../../references/export-contract.md).
