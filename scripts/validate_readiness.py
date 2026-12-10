#!/usr/bin/env python3
"""Valida una scheda di prontezza all'export.

Controlla forma e coerenza, non la correttezza della valutazione.
Regole: VERIFICATO solo con fonte esaminata e datata; DICHIARATO con riferimento alla fonte;
un'autovalutazione non è VERIFICATO; campi non forniti null (mai 0 né segnaposti); CONFLITTO_FONTI con almeno due fonti e nessun valore scelto;
numero dichiarato senza unità o periodo in `declared_value` (stato DICHIARATO), distinto da `measure`; nessun punteggio
totale, giudizio definitivo, garanzia di successo o conformità attestata.
"""
import json
import re
import sys
from datetime import date

STATUSES = {
    "VERIFICATO", "DICHIARATO", "DA_CONFERMARE", "NON_VERIFICABILE", "CONFLITTO_FONTI",
    "IPOTESI", "PROPOSTA", "DECISIONE_APPROVATA", "MANCANTE", "NON_APPLICABILE",
}
OUTCOMES = {"COMPLETO", "PARZIALE", "BLOCCATO_DA_DATI", "BLOCCATO_DA_FONTI"}
AREAS = {
    "capacita_produttiva", "organizzazione_commerciale", "risorse", "competenze_linguistiche",
    "prodotti", "mercati_serviti", "vincoli_logistici",
}
EVIDENCE_KINDS = {"evidenza", "autovalutazione"}
FORBIDDEN_KEYS = {
    "garanzia_successo", "success_guarantee", "guaranteed_success", "conformita_attestata",
    "conformita_certificata", "compliance_certified", "conforme", "punteggio_totale",
    "total_score", "overall_score", "readiness_score", "punteggio_complessivo",
    "pronto", "non_pronto", "ready", "not_ready", "giudizio_finale",
}
# unità che includono già la cadenza (es. "t/mese", "vasetti/anno"): in tal caso period può essere null
CADENCE_UNIT = re.compile(
    r"/\s*(mese|mesi|anno|anni|giorno|giorni|settimana|settimane|trimestre|semestre|ora|ore|turno|"
    r"month|year|day|week|quarter|hour)\b", re.IGNORECASE)
UNKNOWN_SCOPE_STATUSES = {"DICHIARATO", "CONFLITTO_FONTI", "MANCANTE"}
DM_RE = re.compile(r"^DM-\d{2,}$")
PARTIAL_DATE = re.compile(r"^\d{4}(-\d{2}(-\d{2})?)?$")
ST_LIST = "VERIFICATO, DICHIARATO, DA_CONFERMARE, NON_VERIFICABILE, CONFLITTO_FONTI, IPOTESI, PROPOSTA, DECISIONE_APPROVATA, MANCANTE, NON_APPLICABILE"
OUT_LIST = "COMPLETO, PARZIALE, BLOCCATO_DA_DATI, BLOCCATO_DA_FONTI"


def _iso(v):
    if not isinstance(v, str) or not PARTIAL_DATE.match(v):
        return False
    try:
        date.fromisoformat(v if len(v) == 10 else v + ("-01" if len(v) == 7 else "-01-01"))
        return True
    except ValueError:
        return False


def _full_date(v):
    try:
        date.fromisoformat(v)
        return True
    except (TypeError, ValueError):
        return False


def _text(v):
    return isinstance(v, str) and v.strip() != ""


def _text_or_null(v):
    return v is None or _text(v)


def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and v == v and v not in (float("inf"), float("-inf"))


def _walk(node, path, errors):
    if isinstance(node, dict):
        for k, v in node.items():
            if k in FORBIDDEN_KEYS:
                errors.append(f"{path}.{k}: campo non ammesso (nessuna garanzia di successo, conformità attestata, punteggio totale non derivato o giudizio pronto/non pronto)")
            _walk(v, f"{path}.{k}", errors)
    elif isinstance(node, list):
        for i, v in enumerate(node):
            _walk(v, f"{path}[{i}]", errors)
    elif isinstance(node, float) and not _num(node):
        errors.append(f"{path}: numero non finito")


def _source_ok(src):
    """Fonte esaminata e datata."""
    return (isinstance(src, dict) and _text(src.get("ref")) and src.get("examined") is True
            and _iso(src.get("date")))


def _check_source_shape(src, tag, errors):
    if src is None:
        return
    if not isinstance(src, dict) or not _text(src.get("ref")):
        errors.append(f"{tag}.source: oggetto con ref oppure null")
        return
    if src.get("date") is not None and not _iso(src.get("date")):
        errors.append(f"{tag}.source.date: data AAAA, AAAA-MM o AAAA-MM-GG oppure null se non nota")
    if not isinstance(src.get("examined"), bool):
        errors.append(f"{tag}.source.examined: true o false (esaminata o solo citata)")


def validate(doc):
    errors = []
    if not isinstance(doc, dict):
        return ["radice: deve essere un oggetto"]
    _walk(doc, "$", errors)

    ctx = doc.get("context")
    if not isinstance(ctx, dict):
        errors.append("context: mancante")
        ctx = {}
    for f in ("company", "product"):
        if not _text_or_null(ctx.get(f)):
            errors.append(f"context.{f}: testo oppure null se non fornito (non un segnaposto)")
    tm = ctx.get("target_markets")
    if tm is not None and not (isinstance(tm, list) and tm and all(_text(x) for x in tm)):
        errors.append("context.target_markets: elenco non vuoto di testi oppure null se non forniti")
    if not _full_date(ctx.get("as_of")):
        errors.append("context.as_of: data ISO richiesta")
    scope_known = _text(ctx.get("product")) and isinstance(tm, list) and bool(tm)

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

    dims = doc.get("dimensions")
    if dims in (None, []) and outcome == "BLOCCATO_DA_DATI":
        return errors  # perimetro non noto: nessuna dimensione da valutare
    if not isinstance(dims, list) or not dims:
        errors.append("dimensions: elenco non vuoto richiesto (vuoto o null solo con esito BLOCCATO_DA_DATI)")
        return errors

    seen, areas = set(), {}
    for n, d in enumerate(dims):
        did = d.get("id") if isinstance(d, dict) else None
        tag = did if isinstance(did, str) else f"dimensions[{n}]"
        if not isinstance(d, dict):
            errors.append(f"{tag}: deve essere un oggetto")
            continue
        if not isinstance(did, str) or not DM_RE.match(did):
            errors.append(f"{tag}: id nel formato DM-nn")
        elif did in seen:
            errors.append(f"{tag}: id duplicato")
        seen.add(did)
        area, kind, st = d.get("area"), d.get("evidence_kind"), d.get("status")
        if area not in AREAS:
            errors.append(f"{tag}.area: una tra {sorted(AREAS)}")
        else:
            areas[area] = st
        if kind not in EVIDENCE_KINDS:
            errors.append(f"{tag}.evidence_kind: uno tra {sorted(EVIDENCE_KINDS)}")
        if st not in STATUSES:
            errors.append(f"{tag}.status: fuori dal vocabolario comune, ammessi {ST_LIST}")
        if not _text(d.get("statement")):
            errors.append(f"{tag}.statement: richiesta")
        src = d.get("source")
        srcs = d.get("sources")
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
        # fonti effettive: `sources` se presente, altrimenti `source`
        eff = [x for x in (srcs if srcs is not None else [src]) if x is not None]
        has_ref = any(isinstance(x, dict) and _text(x.get("ref")) for x in eff)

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
            if kind == "autovalutazione":
                errors.append(f"{tag}: un'autovalutazione non può essere VERIFICATO (stati ammessi: {ST_LIST})")
        if st == "DICHIARATO" and not has_ref:
            errors.append(f"{tag}: DICHIARATO richiede il riferimento alla fonte (source.ref)")

        dv = d.get("declared_value")
        if dv is not None:
            if not (_text(dv) or (_num(dv) and dv >= 0)):
                errors.append(f"{tag}.declared_value: testo o numero non negativo oppure null")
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
                if v is not None:
                    if not _num(v) or v < 0:
                        errors.append(f"{tag}.measure.value: numero non negativo oppure null")
                    unit_ok = _text(m.get("unit"))
                    period_ok = _text(m.get("period")) or (
                        m.get("period") is None and unit_ok and bool(CADENCE_UNIT.search(m["unit"])))
                    if not unit_ok or not period_ok:
                        errors.append(f"{tag}.measure: valore con unità e periodo richiesti (period null solo se l'unità include la cadenza, per esempio t/mese)")
                    if not has_ref:
                        errors.append(f"{tag}.measure: valore solo con fonte (anche solo dichiarata)")
                    if st in ("MANCANTE", "NON_APPLICABILE"):
                        errors.append(f"{tag}.measure: valore incompatibile con stato {st}")
                for f in ("unit", "period"):
                    if not _text_or_null(m.get(f)):
                        errors.append(f"{tag}.measure.{f}: testo oppure null")

        if st != "VERIFICATO" and st != "NON_APPLICABILE":
            gaps = d.get("gaps")
            if not isinstance(gaps, list) or not gaps or not all(_text(g) for g in gaps):
                errors.append(f"{tag}.gaps: dati o verifiche necessarie per una dimensione non verificata")
        acts = d.get("proposed_actions")
        if acts is not None and not (isinstance(acts, list) and all(_text(a) for a in acts)):
            errors.append(f"{tag}.proposed_actions: elenco di testi")

    if not scope_known:
        for n_, d_ in enumerate(dims):
            if isinstance(d_, dict) and d_.get("status") not in UNKNOWN_SCOPE_STATUSES:
                errors.append(f"{d_.get('id') or f'dimensions[{n_}]'}.status: con perimetro ignoto solo DICHIARATO, CONFLITTO_FONTI o MANCANTE")
    elif outcome == "BLOCCATO_DA_DATI" and any(s_ != "MANCANTE" for s_ in areas.values()):
        errors.append("outcome: BLOCCATO_DA_DATI con perimetro noto solo se tutte le dimensioni sono MANCANTE; con almeno un risultato (anche dichiarato o in conflitto) l'esito è PARZIALE")
    if outcome == "COMPLETO":
        missing = sorted(AREAS - set(areas))
        if missing:
            errors.append(f"outcome: COMPLETO richiede tutte le dimensioni, mancano {missing}")
        if any(s in ("MANCANTE", "NON_VERIFICABILE", "CONFLITTO_FONTI") for s in areas.values()):
            errors.append("outcome: COMPLETO incompatibile con dimensioni MANCANTE, NON_VERIFICABILE o CONFLITTO_FONTI")
    return errors


def main(argv):
    if len(argv) != 2:
        print("uso: validate_readiness.py <scheda.json>", file=sys.stderr)
        return 2
    try:
        with open(argv[1], encoding="utf-8") as fh:
            doc = json.load(fh)
    except (OSError, json.JSONDecodeError) as exc:
        print(f"FAIL: {exc}")
        return 1
    errors = validate(doc)
    for e in errors:
        print("ERRORE:", e)
    print("PASS" if not errors else f"FAIL: {len(errors)} errori")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
