#!/usr/bin/env python3
"""Valida una scheda di analisi di mercato estero.

Controlla forma e coerenza, non la correttezza dell'analisi.
Regole: VERIFICATO solo con fonte esaminata e datata (e solo per dati di commercio, non per stime o obiettivi);
DICHIARATO con riferimento alla fonte; campi non forniti null (mai 0 né segnaposti testuali); CONFLITTO_FONTI con almeno
due fonti e nessun valore scelto; numero dichiarato senza unità o periodo in `declared_value`; mercati confrontati solo
con indicatori omogenei (stesso tipo, natura del dato, unità e periodo); nessun mercato "migliore", punteggio, garanzia
di vendite o parere legale.
Rifiutato solo se è l'INTERO valore del campo: segnaposto testuali (non indicato, n.d., N/A, TBD, da definire, ignoto,
unknown, -) e, per `context.product`, etichette generiche («prodotto X», «un prodotto»): in questi casi usare null.
`data_kind` solo per `kind` dimensione (null se la natura è ignota o ambigua; VERIFICATO richiede `dato_commercio`);
per dazi, concorrenza e canali `data_kind` è null e VERIFICATO richiede solo fonte esaminata e datata. Aliquote
(dazi_barriere con valore) con `period` = data di validità AAAA-MM-GG. `product_code` solo codice numerico, con
`product_code_status` (DICHIARATO, IPOTESI, DA_CONFERMARE).
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from export_common import _macro_area, MACRO_AREA_MSG, _iso, _full_date, _num, _text, _check_source_shape, _check_declared_figures, _third_party, _scannable, _check_common_sections, _outcome_precedence, _is_result, SOURCE_BLOCK_STATUSES, run  # noqa: E402  (modulo comune: references/export-contract.md)

STATUSES = {
    "VERIFICATO", "DICHIARATO", "DA_CONFERMARE", "NON_VERIFICABILE", "CONFLITTO_FONTI",
    "IPOTESI", "PROPOSTA", "DECISIONE_APPROVATA", "MANCANTE", "NON_APPLICABILE",
}
OUTCOMES = {"COMPLETO", "PARZIALE", "BLOCCATO_DA_DATI", "BLOCCATO_DA_FONTI"}
KINDS = {"dimensione", "dazi_barriere", "concorrenza", "canali"}
DATA_KINDS = {"dato_commercio", "domanda_stimata", "obiettivo_vendita"}
FORBIDDEN_KEYS = {
    "garanzia_successo", "success_guarantee", "guaranteed_success", "vendite_garantite", "guaranteed_sales",
    "conformita_attestata", "conformita_certificata", "compliance_certified", "conforme",
    "punteggio_totale", "total_score", "overall_score", "market_score", "punteggio_mercato",
    "mercato_migliore", "best_market", "ranking", "classifica", "raccomandazione_finale",
    "go_no_go", "giudizio_finale", "parere_legale", "legal_opinion",
}
PLACEHOLDERS = {
    "non indicato", "non indicata", "n.d.", "n.d", "nd", "n/d", "n/a", "na", "tbd", "da definire",
    "ignoto", "ignota", "unknown", "-", "--", "non fornito", "non fornita", "non disponibile", "?",
}
CADENCE_UNIT = re.compile(
    r"/\s*(mese|mesi|anno|anni|giorno|giorni|settimana|settimane|trimestre|semestre|ora|ore|turno|"
    r"month|year|day|week|quarter|hour)\b", re.IGNORECASE)
GENERIC_PRODUCT = re.compile(
    r"^(il |un |lo |una |mio |il mio |un mio )?(prodotto|servizio|bene|articolo)( (x|y|z|a|b|generico|qualsiasi|tipo))?$",
    re.IGNORECASE)
CODE_RE = re.compile(r"^\d{2}(?:[ .]?\d{2}){0,5}$")
CODE_STATUSES = {"DICHIARATO", "IPOTESI", "DA_CONFERMARE"}
UNKNOWN_SCOPE_STATUSES = {"DICHIARATO", "CONFLITTO_FONTI", "MANCANTE"}
NO_COMPLETE_STATUSES = {"MANCANTE", "NON_VERIFICABILE", "CONFLITTO_FONTI", "DA_CONFERMARE"}
IN_RE = re.compile(r"^IN-\d{2,}$")
CF_RE = re.compile(r"^CF-\d{2,}$")
ST_LIST = "VERIFICATO, DICHIARATO, DA_CONFERMARE, NON_VERIFICABILE, CONFLITTO_FONTI, IPOTESI, PROPOSTA, DECISIONE_APPROVATA, MANCANTE, NON_APPLICABILE"
OUT_LIST = "COMPLETO, PARZIALE, BLOCCATO_DA_DATI, BLOCCATO_DA_FONTI"


def _placeholder(v):
    return isinstance(v, str) and v.strip().casefold() in PLACEHOLDERS


def _text_or_null(v):
    return v is None or (_text(v) and not _placeholder(v))


def _norm(v):
    return re.sub(r"\s+", " ", v).strip().casefold() if isinstance(v, str) else v


def _walk(node, path, errors):
    if isinstance(node, dict):
        for k, v in node.items():
            if k in FORBIDDEN_KEYS:
                errors.append(f"{path}.{k}: campo non ammesso (nessun mercato migliore, punteggio, garanzia di vendite o successo, conformità attestata, parere legale)")
            _walk(v, f"{path}.{k}", errors)
    elif isinstance(node, list):
        for i, v in enumerate(node):
            _walk(v, f"{path}[{i}]", errors)
    elif isinstance(node, float) and not _num(node):
        errors.append(f"{path}: numero non finito")


def _source_ok(src):
    return (isinstance(src, dict) and _text(src.get("ref")) and src.get("examined") is True
            and _iso(src.get("date")))




def _check_comparisons(doc, ctx, inds, errors):
    comps = doc.get("comparisons")
    if comps is None:
        return
    if not isinstance(comps, list):
        errors.append("comparisons: elenco oppure null")
        return
    by_id = {i.get("id"): i for i in inds if isinstance(i, dict)}
    markets_ctx = ctx.get("target_markets") if isinstance(ctx.get("target_markets"), list) else []
    seen = set()
    for n, c in enumerate(comps):
        tag = c.get("id") if isinstance(c, dict) and isinstance(c.get("id"), str) else f"comparisons[{n}]"
        if not isinstance(c, dict):
            errors.append(f"{tag}: deve essere un oggetto")
            continue
        if not isinstance(c.get("id"), str) or not CF_RE.match(c["id"]):
            errors.append(f"{tag}: id nel formato CF-nn")
        elif c["id"] in seen:
            errors.append(f"{tag}: id duplicato")
        seen.add(c.get("id"))
        mk, ids = c.get("markets"), c.get("indicator_ids")
        if c.get("kind") not in KINDS:
            errors.append(f"{tag}.kind: uno tra {sorted(KINDS)}")
        if not (isinstance(mk, list) and len(mk) >= 2 and all(_text(x) for x in mk) and len(set(mk)) == len(mk)):
            errors.append(f"{tag}.markets: almeno due mercati distinti")
            mk = None
        elif any(x not in markets_ctx for x in mk):
            errors.append(f"{tag}.markets: mercati non presenti in context.target_markets")
        if not (isinstance(ids, list) and len(ids) >= 2 and len(set(map(str, ids))) == len(ids)):
            errors.append(f"{tag}.indicator_ids: almeno due indicatori distinti")
            continue
        refs = []
        for i in ids:
            if i not in by_id:
                errors.append(f"{tag}.indicator_ids: indicatore {i} inesistente")
            else:
                refs.append(by_id[i])
        if len(refs) != len(ids):
            continue
        if mk is not None and (sorted(i.get("market") or "" for i in refs) != sorted(mk)):
            errors.append(f"{tag}: gli indicatori devono essere uno per ciascun mercato confrontato")
        if any(i.get("kind") != c.get("kind") for i in refs):
            errors.append(f"{tag}: indicatori non omogenei, tipo diverso da kind")
        if c.get("kind") == "dimensione" and any(i.get("data_kind") is None for i in refs):
            errors.append(f"{tag}: indicatori non confrontabili, natura del dato (data_kind) null")
        if len({_norm(i.get("segment")) for i in refs}) > 1:
            errors.append(f"{tag}: indicatori non omogenei, segmento (segment) diverso")
        if len({i.get("data_kind") for i in refs}) > 1:
            errors.append(f"{tag}: indicatori non omogenei, natura del dato diversa (dato_commercio, domanda_stimata, obiettivo_vendita)")
        vals = []
        for i in refs:
            m = i.get("measure")
            if not isinstance(m, dict) or m.get("value") is None:
                errors.append(f"{tag}: l'indicatore {i.get('id')} non ha un valore, non è confrontabile")
            else:
                vals.append(m)
        if len(vals) == len(refs):
            if len({_norm(m.get("unit")) for m in vals}) > 1:
                errors.append(f"{tag}: indicatori non omogenei, unità diversa (valuta compresa)")
            if len({_norm(m.get("period")) for m in vals}) > 1:
                errors.append(f"{tag}: indicatori non omogenei, periodo diverso")
        if len({i.get("status") for i in refs}) > 1 and not _text(c.get("limits")):
            errors.append(f"{tag}.limits: richiesto quando gli indicatori confrontati hanno stati diversi")
        if c.get("limits") is not None and not _text_or_null(c.get("limits")):
            errors.append(f"{tag}.limits: testo oppure null")


def validate(doc):
    errors = []
    if not isinstance(doc, dict):
        return ["radice: deve essere un oggetto"]
    _walk(_scannable(doc), "$", errors)
    n_refused = _check_common_sections(doc, errors)

    ctx = doc.get("context")
    if not isinstance(ctx, dict):
        errors.append("context: mancante")
        ctx = {}
    if not _text_or_null(ctx.get("product")):
        errors.append("context.product: testo oppure null se non fornito (non un segnaposto)")
    code, code_st = ctx.get("product_code"), ctx.get("product_code_status")
    if code is not None and not (isinstance(code, str) and CODE_RE.match(code.strip())):
        errors.append("context.product_code: solo il codice (cifre, per esempio «2005 99») oppure null; lo stato va in product_code_status e i commenti nei gap")
    if code is not None and code_st not in CODE_STATUSES:
        errors.append(f"context.product_code_status: uno tra {sorted(CODE_STATUSES)} quando c'è un codice (la classificazione si verifica con export-compliance-navigator)")
    if code is None and code_st is not None:
        errors.append("context.product_code_status: null quando product_code è null")
    if _text(ctx.get("product")) and GENERIC_PRODUCT.match(ctx["product"].strip()):
        errors.append("context.product: etichetta generica («prodotto X», «un prodotto») non è un prodotto: usare null se il prodotto non è noto")
    tm = ctx.get("target_markets")
    if tm is not None and not (isinstance(tm, list) and tm and all(_text(x) and not _placeholder(x) for x in tm)):
        errors.append("context.target_markets: elenco non vuoto di testi oppure null se non forniti")
    elif isinstance(tm, list) and len(set(tm)) != len(tm):
        errors.append("context.target_markets: mercati duplicati")
    if isinstance(tm, list) and any(_macro_area(x) for x in tm):
        errors.append(f"context.target_markets: {[x for x in tm if _macro_area(x)]}: {MACRO_AREA_MSG}")
        tm = None
    if not _full_date(ctx.get("as_of")):
        errors.append("context.as_of: data ISO richiesta")
    scope_known = (_text(ctx.get("product")) and not _placeholder(ctx.get("product"))
                   and not GENERIC_PRODUCT.match(ctx["product"].strip()) and isinstance(tm, list) and bool(tm))

    outcome = doc.get("outcome")
    if outcome not in OUTCOMES:
        errors.append(f"outcome: uno tra {OUT_LIST}")
    else:
        if outcome != "COMPLETO" and not _text(doc.get("outcome_reason")):
            errors.append("outcome_reason: motivo richiesto per un esito non COMPLETO")
        if outcome in ("PARZIALE", "BLOCCATO_DA_FONTI") and not scope_known:
            errors.append("outcome: con perimetro ignoto (prodotto o mercati null) l'esito è BLOCCATO_DA_DATI, anche se c'è un conflitto tra fonti")
        if outcome == "COMPLETO" and not scope_known:
            errors.append("outcome: COMPLETO incompatibile con perimetro ignoto (prodotto o mercati null)")

    inds = doc.get("indicators")
    if inds in (None, []) and outcome == "BLOCCATO_DA_DATI":
        if doc.get("comparisons"):
            errors.append("comparisons: nessun confronto senza indicatori")
        return errors
    if not isinstance(inds, list) or not inds:
        errors.append("indicators: elenco non vuoto richiesto (vuoto o null solo con esito BLOCCATO_DA_DATI)")
        return errors

    seen, states, pairs, unexamined, nodk, rstates, valued = set(), [], set(), False, [], [], {}
    for n, d in enumerate(inds):
        did = d.get("id") if isinstance(d, dict) else None
        tag = did if isinstance(did, str) else f"indicators[{n}]"
        if not isinstance(d, dict):
            errors.append(f"{tag}: deve essere un oggetto")
            continue
        if not isinstance(did, str) or not IN_RE.match(did):
            errors.append(f"{tag}: id nel formato IN-nn")
        elif did in seen:
            errors.append(f"{tag}: id duplicato")
        seen.add(did)
        mkt, kind, dk, st = d.get("market"), d.get("kind"), d.get("data_kind"), d.get("status")
        # obiettivo di vendita dichiarato senza mercato attribuito (più mercati): non conta per l'esito
        unattributed = (mkt is None and isinstance(tm, list) and len(tm) > 1 and kind == "dimensione"
                        and dk == "obiettivo_vendita" and st == "DICHIARATO")
        seg = d.get("segment")
        if seg is not None and not (_text(seg) and not _placeholder(seg)):
            errors.append(f"{tag}.segment: testo (per esempio il canale o la fascia) oppure null")
        if mkt is not None and not (_text(mkt) and not _placeholder(mkt)):
            errors.append(f"{tag}.market: testo oppure null (non un segnaposto)")
        elif mkt is None and tm is not None and not unattributed:
            errors.append(f"{tag}.market: null solo se context.target_markets è null")
        elif mkt is not None and isinstance(tm, list) and mkt not in tm:
            errors.append(f"{tag}.market: mercato non presente in context.target_markets")
        if kind not in KINDS:
            errors.append(f"{tag}.kind: uno tra {sorted(KINDS)}")
        if dk is not None and dk not in DATA_KINDS:
            errors.append(f"{tag}.data_kind: uno tra {sorted(DATA_KINDS)} oppure null se la natura del dato non è nota o è ambigua")
        elif dk is not None and kind in KINDS and kind != "dimensione":
            errors.append(f"{tag}.data_kind: solo per kind dimensione; per {kind} è null")
        if st not in STATUSES:
            errors.append(f"{tag}.status: fuori dal vocabolario comune, ammessi {ST_LIST}")
        if not unattributed:
            states.append(st)
        if st == "NON_APPLICABILE" and dk is not None:
            errors.append(f"{tag}.data_kind: null per un indicatore NON_APPLICABILE (nessun dato, solo la motivazione in statement)")
        if kind in KINDS and mkt is not None and (kind != "dimensione" or dk in ("dato_commercio", "domanda_stimata")
                                                  or st == "NON_APPLICABILE"):
            pairs.add((mkt, kind))
        if kind == "dimensione" and dk is None and st not in ("MANCANTE", "NON_APPLICABILE"):
            nodk.append(did or f"indicators[{n}]")
        if not _text(d.get("statement")) or _placeholder(d.get("statement")):
            errors.append(f"{tag}.statement: richiesta (non un segnaposto)")
        src, srcs = d.get("source"), d.get("sources")
        _check_source_shape(src, tag, errors)
        if srcs is not None:
            if not isinstance(srcs, list) or not srcs:
                errors.append(f"{tag}.sources: elenco non vuoto di fonti oppure null")
                srcs = None
            else:
                for j, s_ in enumerate(srcs):
                    if s_ is None:
                        errors.append(f"{tag}.sources[{j}]: oggetto con ref")
                    else:
                        _check_source_shape(s_, f"{tag}.sources[{j}]", errors)
                if src is not None:
                    errors.append(f"{tag}: usare source (una fonte) oppure sources (più fonti), non entrambi")
        eff = [x for x in (srcs if srcs is not None else [src]) if x is not None]
        has_ref = any(isinstance(x, dict) and _text(x.get("ref")) for x in eff)
        if not unattributed:
            rstates.append((st, has_ref))
        if dk != "obiettivo_vendita" and any(isinstance(x, dict) and x.get("examined") is not True for x in eff):
            unexamined = True
        mv = d.get("measure")
        if isinstance(mv, dict) and mv.get("value") is not None and mkt is not None:
            valued.setdefault((mkt, kind, dk), []).append((tag, seg))

        if st == "CONFLITTO_FONTI":
            if srcs is None or len([x for x in srcs if isinstance(x, dict) and _text(x.get("ref"))]) < 2:
                errors.append(f"{tag}: CONFLITTO_FONTI richiede almeno due fonti in sources (ognuna con ref)")
            mm = d.get("measure")
            if isinstance(mm, dict) and mm.get("value") is not None:
                errors.append(f"{tag}.measure.value: con CONFLITTO_FONTI nessun valore scelto (null); i valori in conflitto vanno nel testo di statement")
            if d.get("declared_value") is not None:
                errors.append(f"{tag}.declared_value: con CONFLITTO_FONTI nessun valore scelto (null)")

        if st == "VERIFICATO":
            if not eff or not all(_source_ok(x) for x in eff):
                errors.append(f"{tag}: VERIFICATO richiede fonte esaminata e datata")
            if dk in ("domanda_stimata", "obiettivo_vendita"):
                errors.append(f"{tag}: una stima di domanda o un obiettivo di vendita non può essere VERIFICATO (usare IPOTESI, DICHIARATO o PROPOSTA)")
            elif dk is None and kind == "dimensione":
                errors.append(f"{tag}: VERIFICATO richiede data_kind dato_commercio (natura del dato nota); con natura ambigua usare DICHIARATO o DA_CONFERMARE")
        if st == "DICHIARATO" and not has_ref:
            errors.append(f"{tag}: DICHIARATO richiede il riferimento alla fonte (source.ref)")

        dv = d.get("declared_value")
        if dv is not None:
            if isinstance(dv, dict):
                if not (_num(dv.get("value")) and dv["value"] >= 0):
                    errors.append(f"{tag}.declared_value.value: numero non negativo (nel formato a oggetto {{value, unit, period}})")
                for f in ("unit", "period"):
                    if not _text_or_null(dv.get(f)):
                        errors.append(f"{tag}.declared_value.{f}: testo oppure null (non un segnaposto)")
                extra = set(dv) - {"value", "unit", "period"}
                if extra:
                    errors.append(f"{tag}.declared_value: chiavi non ammesse {sorted(extra)} (solo value, unit, period)")
            elif not ((_text(dv) and not _placeholder(dv)) or (_num(dv) and dv >= 0)):
                errors.append(f"{tag}.declared_value: testo, numero non negativo o oggetto {{value, unit, period}} oppure null (non un segnaposto)")
            if st != "DICHIARATO":
                errors.append(f"{tag}.declared_value: ammesso solo con stato DICHIARATO")
            if not has_ref:
                errors.append(f"{tag}.declared_value: richiede il riferimento alla fonte della dichiarazione")
            if isinstance(d.get("measure"), dict) and d["measure"].get("value") is not None:
                errors.append(f"{tag}.declared_value: incompatibile con measure.value valorizzato (un numero è o misura con unità e periodo o valore dichiarato)")

        m = d.get("measure")
        if m is not None:
            if not isinstance(m, dict):
                errors.append(f"{tag}.measure: oggetto oppure null")
            else:
                v = m.get("value")
                for f in ("unit", "period"):
                    if not _text_or_null(m.get(f)):
                        errors.append(f"{tag}.measure.{f}: testo oppure null (non un segnaposto)")
                if v is not None:
                    if not _num(v) or v < 0:
                        errors.append(f"{tag}.measure.value: numero non negativo oppure null")
                    unit_ok = _text(m.get("unit")) and not _placeholder(m.get("unit"))
                    period_ok = (_text(m.get("period")) and not _placeholder(m.get("period"))) or (
                        m.get("period") is None and unit_ok and bool(CADENCE_UNIT.search(m["unit"])))
                    if not unit_ok or not period_ok:
                        errors.append(f"{tag}.measure: valore con unità e periodo richiesti (period null solo se l'unità include la cadenza, per esempio t/mese)")
                    if not has_ref:
                        errors.append(f"{tag}.measure: valore solo con fonte (anche solo dichiarata)")
                    if st in ("MANCANTE", "NON_APPLICABILE"):
                        errors.append(f"{tag}.measure: valore incompatibile con stato {st}")
                    if kind == "dazi_barriere" and not _full_date(m.get("period")):
                        errors.append(f"{tag}.measure.period: per un'aliquota la data di validità AAAA-MM-GG (non testo libero)")
                    if _num(v) and v == 0 and st not in ("VERIFICATO", "DICHIARATO"):
                        errors.append(f"{tag}.measure: zero solo se dichiarato o documentato (VERIFICATO o DICHIARATO), mai per default")

        _check_declared_figures(d, tag, st, eff, errors)
        if st not in ("VERIFICATO", "NON_APPLICABILE"):
            gaps = d.get("gaps")
            if not isinstance(gaps, list) or not gaps or not all(_text(g) for g in gaps):
                errors.append(f"{tag}.gaps: dati o verifiche necessarie per un indicatore non verificato")
        acts = d.get("proposed_actions")
        if acts is not None and not (isinstance(acts, list) and all(_text(a) for a in acts)):
            errors.append(f"{tag}.proposed_actions: elenco di testi")

    for (mk_, kind_, _dk), lst in valued.items():
        if len(lst) > 1:
            segs = [sg for _, sg in lst]
            if any(sg is None for sg in segs) or len({_norm(sg) for sg in segs}) < len(segs):
                errors.append(f"{', '.join(t for t, _ in lst)}: più valori dello stesso tipo ({kind_}) per {mk_}: ognuno con un segment distinto (per esempio il canale)")
    if not scope_known:
        for n_, d_ in enumerate(inds):
            if isinstance(d_, dict) and d_.get("status") not in UNKNOWN_SCOPE_STATUSES:
                errors.append(f"{d_.get('id') or f'indicators[{n_}]'}.status: con perimetro ignoto solo DICHIARATO, CONFLITTO_FONTI o MANCANTE")
        if doc.get("comparisons"):
            errors.append("comparisons: nessun confronto con perimetro ignoto")
    elif outcome in OUTCOMES:
        has_result = any(_is_result(st, ref) for st, ref in rstates)
        data_missing = any(st == "MANCANTE" for st, _ in rstates)
        source_block = any(st in SOURCE_BLOCK_STATUSES for st, _ in rstates)
        _outcome_precedence(outcome, scope_known, has_result, data_missing, source_block, errors)
    if outcome == "COMPLETO" and scope_known:
        missing = sorted(f"{a}/{b}" for a in tm for b in KINDS if (a, b) not in pairs)
        if missing:
            errors.append(f"outcome: COMPLETO richiede ogni tipo di indicatore per ogni mercato, mancano {missing}")
        if any(s in NO_COMPLETE_STATUSES for s in states):
            errors.append("outcome: COMPLETO incompatibile con indicatori MANCANTE, NON_VERIFICABILE, CONFLITTO_FONTI o DA_CONFERMARE")
        if unexamined:
            errors.append("outcome: COMPLETO incompatibile con fonti non esaminate (examined false)")
        if nodk:
            errors.append(f"outcome: COMPLETO richiede data_kind noto (non null) per gli indicatori {nodk}")
    _check_comparisons(doc, ctx, inds, errors)
    return errors


if __name__ == "__main__":
    sys.exit(run(sys.argv, "validate_market.py", validate))
