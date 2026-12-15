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
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from export_common import *  # noqa: E402,F401,F403  (modulo comune: references/export-contract.md)
from export_common import (  # noqa: E402
    _scannable, _check_common_sections, _text_or_null, _real_text, _norm, _walk, _check_item, _id_check, _list_of, _check_context, _check_outcome, _check_delegation, _outcome_precedence, _is_result, SOURCE_BLOCK_STATUSES, run,
)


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
NOT_COMPLIANCE_RE = re.compile(r"fiscal|tributar|societari|stabile organizzazione|prezzi di trasferimento|transfer pricing",
                               re.IGNORECASE)
MARGIN_HOLDERS = {"azienda", "partner"}
UNKNOWN_SCOPE_STATUSES = {"DICHIARATO", "CONFLITTO_FONTI", "MANCANTE"}


def validate(doc):
    errors = []
    if not isinstance(doc, dict):
        return ["radice: deve essere un oggetto"]
    _walk(_scannable(doc), "$", errors, FORBIDDEN_KEYS)
    n_refused = _check_common_sections(doc, errors)
    ctx = doc.get("context") if isinstance(doc.get("context"), dict) else None
    scope_known, tm = _check_context(ctx, errors)
    outcome = _check_outcome(doc, scope_known, errors)
    options = _list_of(doc, "options", errors)
    evals = _list_of(doc, "evaluations", errors)
    partners = _list_of(doc, "partner_evidence", errors)
    contracts = _list_of(doc, "contract_points", errors)
    comps = _list_of(doc, "comparisons", errors)
    pend = doc.get("pending_decisions")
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

    def option_ref(d, tag, common_ok=False):
        oid = d.get("option_id")
        if oid is None:
            if scope_known and not common_ok:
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
        res = _check_item(d, tag, errors, allowed=EVAL_STATUSES, duration_ok=(dim == "tempi"))
        st = res[0]
        mh = d.get("margin_holder")
        if mh is not None and mh not in MARGIN_HOLDERS:
            errors.append(f"{tag}.margin_holder: uno tra {sorted(MARGIN_HOLDERS)} oppure null (titolare del margine non indicato)")
        elif mh is not None and dim != "margini":
            errors.append(f"{tag}.margin_holder: solo per la dimensione margini")
        states.append((st, res[2], d.get("delegated_to") is not None))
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
            if NOT_COMPLIANCE_RE.search(d.get("statement") or ""):
                errors.append(f"{tag}.delegated_to: export-compliance-navigator copre requisiti regolatori, doganali, sanitari e di etichettatura, non quelli fiscali o societari (gap «consulente fiscale o legale», senza delegated_to)")
        ev_info[d.get("id")] = d

    for n, d in enumerate(partners):
        tag, ok = _id_check(d, n, PA_RE, "partner_evidence", ids["p"], errors)
        if not ok:
            continue
        res = _check_item(d, tag, errors, allowed=EVIDENCE_STATUSES)
        states.append((res[0], res[2], False))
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
        states.append((res[0], res[2], False))
        if res[3] and res[0] not in ("DICHIARATO", "DECISIONE_APPROVATA"):
            unexamined_bad.append(tag)
        option_ref(d, tag, common_ok=True)  # option_id null: punto comune a tutte le opzioni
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
        if dim == "margini" and len({r.get("margin_holder") for r in refs}) > 1:
            errors.append(f"{tag}: margini non omogenei, titolare del margine (margin_holder) diverso o non indicato")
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
        own = [(st, ref) for st, ref, dlg in states if not dlg]
        na_option = any(o.get("status") == "NON_APPLICABILE" for o in opt_info.values())
        has_result = na_option or any(_is_result(st, ref) for st, ref in own)
        data_missing = not own or any(st == "MANCANTE" for st, _ in own)
        source_block = any(st in SOURCE_BLOCK_STATUSES for st, _ in own)
        _outcome_precedence(outcome, scope_known, has_result, data_missing, source_block, errors)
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
                if not any(c.get("option_id") in (oid, None) and c.get("status") in ("VERIFICATO", "DICHIARATO") for c in contracts if isinstance(c, dict)):
                    errors.append(f"outcome: COMPLETO richiede per {oid} almeno un punto contrattuale VERIFICATO o DICHIARATO")
            # fatti: costi da preventivo e accordi o disponibilità dei partner richiedono VERIFICATO
            for e in ev_info.values():
                m = e.get("measure")
                if e.get("dimension") == "costi" and isinstance(m, dict) and m.get("value") is not None \
                        and e.get("status") not in ("VERIFICATO", "DECISIONE_APPROVATA"):
                    errors.append(f"outcome: COMPLETO richiede per {e.get('id')} (costi) un valore VERIFICATO (preventivo esaminato e datato) o DECISIONE_APPROVATA: un costo solo dichiarato è un fatto da documentare")
            for p in partners:
                if isinstance(p, dict) and p.get("status") not in ("VERIFICATO", "NON_APPLICABILE"):
                    errors.append(f"outcome: COMPLETO richiede per {p.get('id')} un'evidenza VERIFICATO: accordi e disponibilità dei partner sono fatti da documentare")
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
    sys.exit(run(sys.argv, "validate_entry.py", validate))
