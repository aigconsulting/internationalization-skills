#!/usr/bin/env python3
"""Valida una scheda di confronto fra strategie di ingresso e canali.

Controlla forma e coerenza, non la correttezza del confronto.
Regole: modalità d'ingresso da un elenco chiuso; VERIFICATO solo con fonte esaminata e datata; DICHIARATO con
riferimento (messaggio o data); campi non forniti null (mai 0 né segnaposti testuali, rifiutati solo se sono l'INTERO
valore del campo); numeri solo con stato VERIFICATO, DICHIARATO o DECISIONE_APPROVATA, con unità, periodo strutturato e
fonte; controllo e rischi senza misura (nessun punteggio); partner, accordi o disponibilità solo con evidenza (fonte con
riferimento), mai da ipotesi; confronti sulla stessa dimensione e sullo stesso mercato fra modalità diverse, con unità
e periodo omogenei; vincoli e requisiti rinviati per nome a export-compliance-navigator (nessun esito qui);
nessuna modalità migliore, vincitore, punteggio, previsione, garanzia, raccomandazione di scelta o parere.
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
COMMON_FORBIDDEN = {
    "garanzia_successo", "success_guarantee", "guaranteed_success", "vendite_garantite", "guaranteed_sales",
    "conformita_attestata", "conformita_certificata", "compliance_certified", "conforme",
    "punteggio_totale", "total_score", "overall_score", "score", "punteggio",
    "mercato_migliore", "best_market", "ranking", "classifica", "raccomandazione_finale",
    "raccomandazione", "recommendation", "go_no_go", "giudizio_finale", "parere_legale", "legal_opinion",
    "previsione", "previsioni", "forecast", "forecast_sales", "ricavi_previsti", "expected_revenue",
    "projected_sales", "vendite_previste",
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
FIGURE_IN_TEXT = re.compile(
    r"\d[\d.,]*\s*(%|€|\$|eur\b|euro\b|usd\b|k€|mila\b|milioni\b|miliardi\b|mln\b|mld\b)", re.IGNORECASE)
PARTIAL_DATE = re.compile(r"^\d{4}(-\d{2}(-\d{2})?)?$")
PERIOD_SPAN = re.compile(r"^\d{4}-(Q[1-4]|S[12])$")
NUM_STATUSES = {"VERIFICATO", "DICHIARATO", "DECISIONE_APPROVATA"}
NO_COMPLETE_STATUSES = {"MANCANTE", "NON_VERIFICABILE", "CONFLITTO_FONTI", "DA_CONFERMARE"}
DELEGATED_STATUSES = {"DA_CONFERMARE", "MANCANTE", "NON_VERIFICABILE", "NON_APPLICABILE"}
ST_LIST = ", ".join(sorted(STATUSES))
OUT_LIST = "COMPLETO, PARZIALE, BLOCCATO_DA_DATI, BLOCCATO_DA_FONTI"


def _iso(v):
    if not isinstance(v, str) or not PARTIAL_DATE.match(v):
        return False
    try:
        date.fromisoformat(v if len(v) == 10 else v + ("-01" if len(v) == 7 else "-01-01"))
        return True
    except ValueError:
        return False


def _pad(v):
    return v if len(v) == 10 else v + ("-01" if len(v) == 7 else "-01-01")


def _full_date(v):
    try:
        date.fromisoformat(v)
        return True
    except (TypeError, ValueError):
        return False


def _period_ok(v):
    """Periodo strutturato: AAAA, AAAA-MM, AAAA-Qn, AAAA-Sn oppure intervallo A/B di date parziali."""
    if not isinstance(v, str):
        return False
    if _iso(v) and len(v) <= 7:
        return True
    if PERIOD_SPAN.match(v):
        return True
    if "/" in v:
        a, _, b = v.partition("/")
        return _iso(a) and _iso(b) and _pad(a) <= _pad(b)
    return False


def _text(v):
    return isinstance(v, str) and v.strip() != ""


def _placeholder(v):
    return isinstance(v, str) and v.strip().casefold() in PLACEHOLDERS


def _text_or_null(v):
    return v is None or (_text(v) and not _placeholder(v))


def _real_text(v):
    return _text(v) and not _placeholder(v)


def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and v == v and v not in (float("inf"), float("-inf"))


def _norm(v):
    return re.sub(r"\s+", " ", v).strip().casefold() if isinstance(v, str) else v


def _walk(node, path, errors, forbidden):
    if isinstance(node, dict):
        for k, v in node.items():
            if k in forbidden:
                errors.append(f"{path}.{k}: campo non ammesso (nessuna scelta, raccomandazione, punteggio, previsione, garanzia, conformità attestata o parere legale)")
            _walk(v, f"{path}.{k}", errors, forbidden)
    elif isinstance(node, list):
        for i, v in enumerate(node):
            _walk(v, f"{path}[{i}]", errors, forbidden)
    elif isinstance(node, float) and not _num(node):
        errors.append(f"{path}: numero non finito")


def _source_ok(src):
    return (isinstance(src, dict) and _text(src.get("ref")) and src.get("examined") is True
            and _iso(src.get("date")))


def _check_source_shape(src, tag, errors):
    if src is None:
        return
    if not isinstance(src, dict) or not _real_text(src.get("ref")):
        errors.append(f"{tag}.source: oggetto con ref (non un segnaposto) oppure null")
        return
    if src.get("date") is not None and not _iso(src.get("date")):
        errors.append(f"{tag}.source.date: data AAAA, AAAA-MM o AAAA-MM-GG oppure null se non nota")
    if not isinstance(src.get("examined"), bool):
        errors.append(f"{tag}.source.examined: true o false (esaminata o solo citata)")


def _check_measure(m, tag, st, has_ref, errors, value_statuses, need_ref=True):
    if m is None:
        return
    if not isinstance(m, dict):
        errors.append(f"{tag}.measure: oggetto oppure null")
        return
    extra = set(m) - {"value", "unit", "period"}
    if extra:
        errors.append(f"{tag}.measure: chiavi non ammesse {sorted(extra)} (solo value, unit, period)")
    v = m.get("value")
    if not _text_or_null(m.get("unit")):
        errors.append(f"{tag}.measure.unit: testo oppure null (non un segnaposto)")
    if m.get("period") is not None and not _period_ok(m.get("period")):
        errors.append(f"{tag}.measure.period: AAAA, AAAA-MM, AAAA-Qn, AAAA-Sn, intervallo A/B oppure null (mai testo libero)")
    if v is None:
        return
    if not _num(v) or v < 0:
        errors.append(f"{tag}.measure.value: numero non negativo oppure null")
    unit_ok = _real_text(m.get("unit"))
    period_ok = (m.get("period") is not None and _period_ok(m.get("period"))) or (
        m.get("period") is None and unit_ok and bool(CADENCE_UNIT.search(m["unit"])))
    if not unit_ok or not period_ok:
        errors.append(f"{tag}.measure: valore con unità e periodo richiesti (period null solo se l'unità include la cadenza, per esempio t/mese)")
    if need_ref and not has_ref:
        errors.append(f"{tag}.measure: valore solo con fonte (anche solo dichiarata)")
    if st not in value_statuses:
        errors.append(f"{tag}.measure: un valore numerico con stato {st} non è ammesso (ammessi {sorted(value_statuses)}): numeri solo da fonte, dichiarazione o decisione")
    if _num(v) and v == 0 and st not in NUM_STATUSES:
        errors.append(f"{tag}.measure: zero solo se dichiarato o documentato, mai per default")


def _check_item(d, tag, errors, *, verifiable=True, value_statuses=NUM_STATUSES, allowed=None,
                text_field="statement", need_ref=True):
    """Controlli comuni a ogni voce. Restituisce (status, effective_sources, has_ref, unexamined)."""
    st = d.get("status")
    if st not in STATUSES:
        errors.append(f"{tag}.status: fuori dal vocabolario comune, ammessi {ST_LIST}")
    elif allowed is not None and st not in allowed:
        errors.append(f"{tag}.status: per questa voce sono ammessi solo {sorted(allowed)}")
    if not _real_text(d.get(text_field)):
        errors.append(f"{tag}.{text_field}: testo richiesto (non un segnaposto)")
    elif st in {"VERIFICATO", "DICHIARATO", "DECISIONE_APPROVATA", "IPOTESI", "PROPOSTA"} and FIGURE_IN_TEXT.search(d[text_field]):
        errors.append(f"{tag}.{text_field}: cifre con unità o percentuali vanno in measure o declared_value (valore, unità, fonte separati), non nel testo")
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
    unexamined = any(isinstance(x, dict) and x.get("examined") is not True for x in eff)

    if st == "CONFLITTO_FONTI":
        docs = [x for x in (srcs or []) if isinstance(x, dict) and _text(x.get("ref"))]
        if len(docs) < 2 or len({_norm(x["ref"]) for x in docs}) < 2:
            errors.append(f"{tag}: CONFLITTO_FONTI richiede almeno due fonti documentali distinte in sources (ognuna con ref)")
        elif any(x.get("examined") is not True for x in docs):
            errors.append(f"{tag}: CONFLITTO_FONTI richiede fonti esaminate (examined true): una fonte solo citata non documenta un conflitto")
        mm = d.get("measure")
        if isinstance(mm, dict) and mm.get("value") is not None:
            errors.append(f"{tag}.measure.value: con CONFLITTO_FONTI nessun valore scelto (null); i valori in conflitto vanno nel testo")
        if d.get("declared_value") is not None:
            errors.append(f"{tag}.declared_value: con CONFLITTO_FONTI nessun valore scelto (null)")
    if st == "VERIFICATO":
        if not verifiable:
            errors.append(f"{tag}: questa voce (obiettivo, ipotesi di calcolo, priorità o stima) non può essere VERIFICATO")
        if not eff or not all(_source_ok(x) for x in eff):
            errors.append(f"{tag}: VERIFICATO richiede fonte esaminata e datata")
    if st == "DICHIARATO" and not has_ref:
        errors.append(f"{tag}: DICHIARATO richiede il riferimento alla fonte (source.ref: messaggio o data)")
    if st == "DECISIONE_APPROVATA":
        if not any(isinstance(x, dict) and _text(x.get("ref")) and _iso(x.get("date")) for x in eff):
            errors.append(f"{tag}: DECISIONE_APPROVATA richiede un riferimento all'approvazione con data (source.ref e source.date)")

    dv = d.get("declared_value")
    if dv is not None:
        if isinstance(dv, dict):
            if not (_num(dv.get("value")) and dv["value"] >= 0):
                errors.append(f"{tag}.declared_value.value: numero non negativo (formato {{value, unit, period}})")
            for f in ("unit", "period"):
                if not _text_or_null(dv.get(f)):
                    errors.append(f"{tag}.declared_value.{f}: testo oppure null (non un segnaposto)")
            if dv.get("period") is not None and _real_text(dv.get("period")) and not _period_ok(dv.get("period")):
                errors.append(f"{tag}.declared_value.period: AAAA, AAAA-MM, AAAA-Qn, AAAA-Sn, intervallo A/B oppure null")
            extra = set(dv) - {"value", "unit", "period"}
            if extra:
                errors.append(f"{tag}.declared_value: chiavi non ammesse {sorted(extra)}")
        elif not (_real_text(dv) or (_num(dv) and dv >= 0)):
            errors.append(f"{tag}.declared_value: testo, numero non negativo o oggetto {{value, unit, period}} oppure null")
        if st != "DICHIARATO":
            errors.append(f"{tag}.declared_value: ammesso solo con stato DICHIARATO")
        if not has_ref:
            errors.append(f"{tag}.declared_value: richiede il riferimento alla fonte della dichiarazione")
        if isinstance(d.get("measure"), dict) and d["measure"].get("value") is not None:
            errors.append(f"{tag}.declared_value: incompatibile con measure.value valorizzato")
    _check_measure(d.get("measure"), tag, st, has_ref, errors, value_statuses, need_ref)
    if isinstance(d.get("measure"), dict) and d["measure"].get("value") is not None and st in ("MANCANTE", "NON_APPLICABILE"):
        errors.append(f"{tag}.measure: valore incompatibile con stato {st}")

    if st not in ("VERIFICATO", "NON_APPLICABILE", "DECISIONE_APPROVATA"):
        gaps = d.get("gaps")
        if not isinstance(gaps, list) or not gaps or not all(_real_text(g) for g in gaps):
            errors.append(f"{tag}.gaps: dati o verifiche necessarie per una voce non verificata")
    elif d.get("gaps") is not None and not (isinstance(d.get("gaps"), list) and all(_text(g) for g in d["gaps"])):
        errors.append(f"{tag}.gaps: elenco di testi")
    acts = d.get("proposed_actions")
    if acts is not None and not (isinstance(acts, list) and all(_real_text(a) for a in acts)):
        errors.append(f"{tag}.proposed_actions: elenco di testi")
    return st, eff, has_ref, unexamined


def _id_check(d, n, regex, section, seen, errors):
    did = d.get("id") if isinstance(d, dict) else None
    tag = did if isinstance(did, str) else f"{section}[{n}]"
    if not isinstance(d, dict):
        errors.append(f"{tag}: deve essere un oggetto")
        return tag, False
    if not isinstance(did, str) or not regex.match(did):
        errors.append(f"{tag}: id nel formato {regex.pattern}")
    elif did in seen:
        errors.append(f"{tag}: id duplicato")
    seen.add(did)
    return tag, True


def _list_of(doc, key, errors):
    v = doc.get(key)
    if v is None:
        return []
    if not isinstance(v, list):
        errors.append(f"{key}: elenco oppure null")
        return []
    return v


def _check_context(ctx, errors):
    """Restituisce (scope_known, target_markets)."""
    if not isinstance(ctx, dict):
        errors.append("context: mancante")
        ctx = {}
    if not _text_or_null(ctx.get("product")):
        errors.append("context.product: testo oppure null se non fornito (non un segnaposto)")
    if _text(ctx.get("product")) and GENERIC_PRODUCT.match(ctx["product"].strip()):
        errors.append("context.product: etichetta generica («prodotto X», «un prodotto») non è un prodotto: usare null")
    tm = ctx.get("target_markets")
    if tm is not None and not (isinstance(tm, list) and tm and all(_real_text(x) for x in tm)):
        errors.append("context.target_markets: elenco non vuoto di testi oppure null se non forniti")
        tm = None
    elif isinstance(tm, list) and len(set(tm)) != len(tm):
        errors.append("context.target_markets: mercati duplicati")
    if not _full_date(ctx.get("as_of")):
        errors.append("context.as_of: data ISO richiesta")
    known = (_real_text(ctx.get("product")) and not GENERIC_PRODUCT.match(ctx["product"].strip())
             and isinstance(tm, list) and bool(tm))
    return known, tm


def _check_outcome(doc, scope_known, errors):
    outcome = doc.get("outcome")
    if outcome not in OUTCOMES:
        errors.append(f"outcome: uno tra {OUT_LIST}")
        return None
    if outcome != "COMPLETO" and not _real_text(doc.get("outcome_reason")):
        errors.append("outcome_reason: motivo richiesto per un esito non COMPLETO")
    if not scope_known and outcome != "BLOCCATO_DA_DATI":
        errors.append("outcome: con perimetro ignoto (prodotto o mercati null) l'esito è BLOCCATO_DA_DATI; COMPLETO, PARZIALE e BLOCCATO_DA_FONTI sono incompatibili")
    return outcome


def _check_delegation(d, tag, errors, names, st):
    dt = d.get("delegated_to")
    if dt is None:
        return False
    if dt not in names:
        errors.append(f"{tag}.delegated_to: uno tra {sorted(names)} oppure null (rinvio per nome, nessun esito)")
    if st not in DELEGATED_STATUSES:
        errors.append(f"{tag}: una voce rinviata ad altra skill resta {sorted(DELEGATED_STATUSES)}: la verifica non si svolge qui")
    if d.get("measure") is not None or d.get("declared_value") is not None:
        errors.append(f"{tag}: una voce rinviata ad altra skill non ha valori (measure e declared_value null)")
    return True


def _outcome_by_results(outcome, scope_known, states, result_statuses, errors, pending_marker=True):
    if not scope_known:
        return
    if outcome == "BLOCCATO_DA_DATI" and any(s in result_statuses for s in states):
        errors.append("outcome: BLOCCATO_DA_DATI con perimetro noto solo se nessuna voce ha un risultato; con almeno una dichiarazione, un'ipotesi, un conflitto o un dato verificato l'esito è PARZIALE")
    if outcome == "BLOCCATO_DA_FONTI":
        if any(s in result_statuses for s in states):
            errors.append("outcome: BLOCCATO_DA_FONTI solo se nessuna voce ha un risultato; con almeno un risultato l'esito è PARZIALE")
        if not any(s in ("NON_VERIFICABILE", "DA_CONFERMARE") for s in states):
            errors.append("outcome: BLOCCATO_DA_FONTI richiede almeno una voce NON_VERIFICABILE o DA_CONFERMARE (fonte necessaria non fornita o non esaminabile)")


def main(argv, name, validate):
    if len(argv) != 2:
        print(f"uso: {name} <scheda.json>", file=sys.stderr)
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


FORBIDDEN_KEYS = COMMON_FORBIDDEN | {
    "best_option", "opzione_migliore", "canale_migliore", "modalita_migliore", "best_channel", "best_mode",
    "recommended_mode", "recommended_option", "modalita_consigliata", "vincitore", "winner", "preferred_option",
    "opzione_preferita", "ammissibilita", "eligibility",
}
MODES = {"vendita_diretta", "distributore", "agente", "ecommerce", "presenza_locale"}
DIMENSIONS = ("costi", "controllo", "margini", "rischi", "tempi", "vincoli")
QUALITATIVE = {"controllo", "rischi"}
ESSENTIAL_NUMERIC = ("costi", "margini", "tempi")
EVIDENCE_KINDS = {"disponibilita", "accordo", "preventivo"}
EVIDENCE_STATUSES = {"VERIFICATO", "DICHIARATO", "DA_CONFERMARE", "NON_VERIFICABILE", "CONFLITTO_FONTI", "MANCANTE", "NON_APPLICABILE"}
CONTRACT_STATUSES = {"VERIFICATO", "DICHIARATO", "DA_CONFERMARE", "NON_VERIFICABILE", "CONFLITTO_FONTI", "MANCANTE", "NON_APPLICABILE", "IPOTESI"}
OPTION_STATUSES = {"DICHIARATO", "PROPOSTA", "DA_CONFERMARE", "NON_APPLICABILE", "MANCANTE"}
EVAL_STATUSES = STATUSES - {"PROPOSTA"}
DELEGATES = {"export-compliance-navigator"}
OP_RE, EV_RE, PA_RE = re.compile(r"^OP-\d{2,}$"), re.compile(r"^EV-\d{2,}$"), re.compile(r"^PA-\d{2,}$")
CT_RE, CF_RE = re.compile(r"^CT-\d{2,}$"), re.compile(r"^CF-\d{2,}$")
RESULT_STATUSES = {"VERIFICATO", "DICHIARATO", "CONFLITTO_FONTI", "IPOTESI", "DECISIONE_APPROVATA"}
UNKNOWN_SCOPE_STATUSES = {"DICHIARATO", "CONFLITTO_FONTI", "MANCANTE"}


def validate(doc):
    errors = []
    if not isinstance(doc, dict):
        return ["radice: deve essere un oggetto"]
    _walk(doc, "$", errors, FORBIDDEN_KEYS)
    ctx = doc.get("context") if isinstance(doc.get("context"), dict) else None
    scope_known, tm = _check_context(ctx, errors)
    outcome = _check_outcome(doc, scope_known, errors)
    options = _list_of(doc, "options", errors)
    evals = _list_of(doc, "evaluations", errors)
    partners = _list_of(doc, "partner_evidence", errors)
    contracts = _list_of(doc, "contract_points", errors)
    comps = _list_of(doc, "comparisons", errors)
    pend = doc.get("pending_decisions")
    if pend is not None and not (isinstance(pend, list) and all(_real_text(x) for x in pend)):
        errors.append("pending_decisions: elenco di testi")
    if not scope_known and (options or comps):
        errors.append("options e comparisons: con perimetro ignoto (prodotto o mercati null) restano vuote")

    ids = {"o": set(), "e": set(), "p": set(), "c": set()}
    opt_info, ev_info, states, deleg_ids, unexamined_bad = {}, {}, [], set(), []
    pairs = set()

    for n, d in enumerate(options):
        tag, ok = _id_check(d, n, OP_RE, "options", ids["o"], errors)
        if not ok:
            continue
        res = _check_item(d, tag, errors, verifiable=False, allowed=OPTION_STATUSES)
        mk, mode = d.get("market"), d.get("mode")
        if mk is None or not isinstance(tm, list) or mk not in tm:
            errors.append(f"{tag}.market: uno dei context.target_markets")
        if mode not in MODES:
            errors.append(f"{tag}.mode: uno tra {sorted(MODES)} (altre modalità vanno nei gap, non inventate)")
        if (mk, mode) in pairs:
            errors.append(f"{tag}: modalità già presente per lo stesso mercato")
        pairs.add((mk, mode))
        opt_info[d.get("id")] = d

    def option_ref(d, tag):
        oid = d.get("option_id")
        if oid is None:
            if scope_known:
                errors.append(f"{tag}.option_id: richiesto (null solo con perimetro ignoto)")
            return None
        if oid not in ids["o"]:
            errors.append(f"{tag}.option_id: opzione {oid} inesistente")
            return None
        return opt_info.get(oid)

    for n, d in enumerate(evals):
        tag, ok = _id_check(d, n, EV_RE, "evaluations", ids["e"], errors)
        if not ok:
            continue
        dim = d.get("dimension")
        if dim not in DIMENSIONS:
            errors.append(f"{tag}.dimension: una tra {list(DIMENSIONS)}")
        res = _check_item(d, tag, errors, allowed=EVAL_STATUSES)
        st = res[0]
        states.append(st)
        if res[3] and st not in ("DICHIARATO", "DECISIONE_APPROVATA"):
            unexamined_bad.append(tag)
        option_ref(d, tag)
        if dim in QUALITATIVE and (d.get("measure") is not None or d.get("declared_value") is not None):
            errors.append(f"{tag}: la dimensione {dim} è qualitativa: nessuna misura né valore dichiarato (niente punteggi)")
        if not scope_known and st not in UNKNOWN_SCOPE_STATUSES:
            errors.append(f"{tag}.status: con perimetro ignoto solo DICHIARATO, CONFLITTO_FONTI o MANCANTE")
        if _check_delegation(d, tag, errors, DELEGATES, st):
            deleg_ids.add(d.get("id"))
            if dim != "vincoli":
                errors.append(f"{tag}.delegated_to: il rinvio a export-compliance-navigator vale solo per la dimensione vincoli")
        ev_info[d.get("id")] = d

    for n, d in enumerate(partners):
        tag, ok = _id_check(d, n, PA_RE, "partner_evidence", ids["p"], errors)
        if not ok:
            continue
        res = _check_item(d, tag, errors, allowed=EVIDENCE_STATUSES)
        states.append(res[0])
        if res[3] and res[0] not in ("DICHIARATO", "DECISIONE_APPROVATA"):
            unexamined_bad.append(tag)
        option_ref(d, tag)
        if d.get("evidence_kind") not in EVIDENCE_KINDS:
            errors.append(f"{tag}.evidence_kind: uno tra {sorted(EVIDENCE_KINDS)}")
        if d.get("partner") is not None and not _real_text(d.get("partner")):
            errors.append(f"{tag}.partner: testo oppure null (non un segnaposto)")
        if d.get("partner") is not None and not res[2]:
            errors.append(f"{tag}.partner: un partner, un accordo o una disponibilità si attribuiscono solo con evidenza (fonte con riferimento)")
        if not scope_known and res[0] not in UNKNOWN_SCOPE_STATUSES:
            errors.append(f"{tag}.status: con perimetro ignoto solo DICHIARATO, CONFLITTO_FONTI o MANCANTE")

    for n, d in enumerate(contracts):
        tag, ok = _id_check(d, n, CT_RE, "contract_points", ids["c"], errors)
        if not ok:
            continue
        res = _check_item(d, tag, errors, allowed=CONTRACT_STATUSES)
        states.append(res[0])
        if res[3] and res[0] not in ("DICHIARATO", "DECISIONE_APPROVATA"):
            unexamined_bad.append(tag)
        option_ref(d, tag)
        if not _real_text(d.get("topic")):
            errors.append(f"{tag}.topic: tema contrattuale da verificare (testo)")
        if not scope_known and res[0] not in UNKNOWN_SCOPE_STATUSES:
            errors.append(f"{tag}.status: con perimetro ignoto solo DICHIARATO, CONFLITTO_FONTI o MANCANTE")

    # confronti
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
        dim = c.get("dimension")
        if dim not in DIMENSIONS:
            errors.append(f"{tag}.dimension: una tra {list(DIMENSIONS)}")
        eids = c.get("evaluation_ids")
        if not (isinstance(eids, list) and len(eids) >= 2 and len(set(map(str, eids))) == len(eids)):
            errors.append(f"{tag}.evaluation_ids: almeno due valutazioni distinte")
            continue
        refs = [ev_info.get(i) for i in eids]
        if any(r is None for r in refs):
            errors.append(f"{tag}.evaluation_ids: valutazione inesistente")
            continue
        if any(r.get("dimension") != dim for r in refs):
            errors.append(f"{tag}: valutazioni non omogenee, dimensione diversa da dimension")
        opts = [opt_info.get(r.get("option_id")) for r in refs]
        if any(o is None for o in opts):
            errors.append(f"{tag}: ogni valutazione confrontata richiede un'opzione esistente")
            continue
        if len({o.get("market") for o in opts}) > 1:
            errors.append(f"{tag}: il confronto è fra modalità dello stesso mercato")
        if len({o.get("mode") for o in opts}) < len(opts):
            errors.append(f"{tag}: le valutazioni devono riguardare modalità diverse")
        vals = [r.get("measure") for r in refs]
        have = [isinstance(m, dict) and m.get("value") is not None for m in vals]
        if any(have) and not all(have):
            errors.append(f"{tag}: alcune valutazioni hanno un valore e altre no, non sono confrontabili")
        elif all(have):
            if len({_norm(m.get("unit")) for m in vals}) > 1:
                errors.append(f"{tag}: valutazioni non omogenee, unità diversa (valuta compresa)")
            if len({_norm(m.get("period")) for m in vals}) > 1:
                errors.append(f"{tag}: valutazioni non omogenee, periodo diverso")
        if len({r.get("status") for r in refs}) > 1 and not _real_text(c.get("limits")):
            errors.append(f"{tag}.limits: richiesto quando le valutazioni confrontate hanno stati diversi")
        if c.get("limits") is not None and not _text_or_null(c.get("limits")):
            errors.append(f"{tag}.limits: testo oppure null")

    if outcome and scope_known:
        _outcome_by_results(outcome, scope_known, states, RESULT_STATUSES, errors)
        if outcome == "COMPLETO":
            active = {k: o for k, o in opt_info.items() if o.get("status") != "NON_APPLICABILE"}
            for mk in tm:
                if sum(1 for o in active.values() if o.get("market") == mk) < 2:
                    errors.append(f"outcome: COMPLETO richiede almeno due modalità confrontabili per il mercato {mk}")
            for oid, o in active.items():
                mine = [e for e in ev_info.values() if e.get("option_id") == oid]
                for dim in DIMENSIONS:
                    de = [e for e in mine if e.get("dimension") == dim]
                    if not de:
                        errors.append(f"outcome: COMPLETO richiede la dimensione {dim} per {oid}")
                    elif dim in ESSENTIAL_NUMERIC and not any(
                            isinstance(e.get("measure"), dict) and e["measure"].get("value") is not None
                            and e.get("status") in NUM_STATUSES for e in de):
                        errors.append(f"outcome: COMPLETO richiede per {oid}/{dim} un valore VERIFICATO, DICHIARATO o DECISIONE_APPROVATA")
                if not any(c.get("option_id") == oid and c.get("status") in ("VERIFICATO", "DICHIARATO") for c in contracts if isinstance(c, dict)):
                    errors.append(f"outcome: COMPLETO richiede per {oid} almeno un punto contrattuale VERIFICATO o DICHIARATO")
            bad = [s for d in evals + partners + contracts if isinstance(d, dict) and d.get("id") not in deleg_ids
                   for s in [d.get("status")] if s in NO_COMPLETE_STATUSES]
            if bad:
                errors.append("outcome: COMPLETO incompatibile con voci MANCANTE, NON_VERIFICABILE, CONFLITTO_FONTI o DA_CONFERMARE (esclusi i rinvii dichiarati a export-compliance-navigator)")
            if unexamined_bad:
                errors.append(f"outcome: COMPLETO incompatibile con fonti non esaminate su voci non dichiarate o approvate: {unexamined_bad}")
            if pend:
                errors.append("outcome: COMPLETO incompatibile con pending_decisions non vuote")
    return errors


if __name__ == "__main__":
    sys.exit(main(sys.argv, "validate_entry.py", validate))
