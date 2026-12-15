# Modello di scheda: verifiche doganali e regolatorie

1. **Perimetro**: azienda, prodotto (descrizione), paese di origine, data analisi; `null` se non forniti.
2. **Esito**: `COMPLETO`, `PARZIALE`, `BLOCCATO_DA_DATI` o `BLOCCATO_DA_FONTI`, con motivo.
3. **Mercati**: ID `EX-nn`, paese, classificazione (codice, sistema, stato, fonte), dazio (aliquota, periodo, fonte), origine (preferenziale sì/no/da verificare, prova), requisiti (ID `RQ-nn`, area, natura `obbligo`/`raccomandazione`/`da_classificare`, descrizione, stato, fonte con data e esaminata sì/no, parere specialistico sì/no), lacune.
4. **Decisioni pendenti**: fonti da consultare, specialisti da coinvolgere.

Regole di forma: campo non fornito `null`, mai 0 né segnaposto; codice e dazio solo con fonte esaminata e datata; un `obbligo` solo con fonte ufficiale esaminata e datata e prodotto identificato; nessun campo di conformità certificata, esenzione o dichiarazione doganale.

Regole comuni (evidenze e fonti, affermazioni di terzi con `source.third_party`, dati assenti, perimetro, precedenza degli esiti, `refused_requests`, `questions`): [contratto comune](../../references/export-contract.md).
