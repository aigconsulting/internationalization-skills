#!/usr/bin/env python3
"""Valida una scheda di verifiche doganali e regolatorie per l'export.

Controlla forma e coerenza, non la correttezza normativa.
Regole: codice merceologico e dazio solo con fonte esaminata e datata (VERIFICATO solo con fonte ufficiale,
source.official true); un obbligo solo con fonte ufficiale esaminata e datata, prodotto identificato, mai in conflitto
né da un terzo; dazio VERIFICATO con classificazione non verificata solo con la lacuna sulla voce; IVA e altri oneri in
duty.other_charges; origine preferenziale con stato, fonte e lacune; conflitti tra fonti in una voce con sources;
campi non forniti null con motivo (mai 0 né segnaposti); COMPLETO solo senza lacune (tutto VERIFICATO, una
raccomandazione può restare DICHIARATO); nessuna attestazione di conformità, esenzione, via libera o dichiarazione doganale.
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from export_common import _macro_area, MACRO_AREA_MSG, GENERIC_PRODUCT, _iso, _full_date, _num, _text, _check_source_shape, _check_declared_figures, _third_party, _scannable, _check_common_sections, _outcome_precedence, run  # noqa: E402  (modulo comune: references/export-contract.md)

STATUSES = {
    "VERIFICATO", "DICHIARATO", "DA_CONFERMARE", "NON_VERIFICABILE", "CONFLITTO_FONTI",
    "IPOTESI", "PROPOSTA", "DECISIONE_APPROVATA", "MANCANTE", "NON_APPLICABILE",
}
OUTCOMES = {"COMPLETO", "PARZIALE", "BLOCCATO_DA_DATI", "BLOCCATO_DA_FONTI"}
AREAS = {"documenti", "restrizioni", "etichettatura", "certificazioni", "sanitario", "altro"}
KINDS = {"obbligo", "raccomandazione", "da_classificare"}
CHARGE_KINDS = {"IVA", "accise", "altro"}
FORBIDDEN_KEYS = {
    "conforme", "compliance_certified", "conformita_certificata", "esente_dazi", "duty_free",
    "via_libera", "export_approved", "dichiarazione_doganale", "customs_declaration",
    "parere_legale", "legal_opinion",
}
EX_RE = re.compile(r"^EX-\d{2,}$")
RQ_RE = re.compile(r"^RQ-\d{2,}$")


def _text_or_null(v):
    return v is None or _text(v)


def _walk(node, path, errors):
    if isinstance(node, dict):
        for k, v in node.items():
            if k in FORBIDDEN_KEYS:
                errors.append(f"{path}.{k}: campo non ammesso (nessuna attestazione di conformità, esenzione, via libera o dichiarazione)")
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




def _official_ok(src):
    """Fonte ufficiale (source.official true), esaminata e datata."""
    return _source_ok(src) and src.get("official") is True


def _gaps_ok(v):
    return isinstance(v, list) and bool(v) and all(_text(g) for g in v)


def _sources(obj, tag, errors):
    """source oppure sources (più fonti). Restituisce l'elenco delle fonti effettive."""
    src, srcs = obj.get("source"), obj.get("sources")
    _check_source_shape(src, tag, errors)
    if srcs is not None:
        if not isinstance(srcs, list) or not srcs or any(x is None for x in srcs):
            errors.append(f"{tag}.sources: elenco non vuoto di fonti oppure null")
            return [x for x in ([src] if src else []) if x]
        for k, x in enumerate(srcs):
            _check_source_shape(x, f"{tag}.sources[{k}]", errors)
        if src is not None:
            errors.append(f"{tag}: usare source (una fonte) oppure sources (più fonti), non entrambi")
        return [x for x in srcs if isinstance(x, dict)]
    return [src] if isinstance(src, dict) else []


def _status_gaps(obj, tag, st, errors, label):
    if st not in STATUSES:
        errors.append(f"{tag}.status: fuori dal vocabolario comune")
    if st not in ("VERIFICATO", "NON_APPLICABILE") and not _gaps_ok(obj.get("gaps")):
        errors.append(f"{tag}.gaps: {label} (null con motivo: fonti o verifiche necessarie)")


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
    for f in ("company", "product", "origin_country", "channel", "shipment"):
        if not _text_or_null(ctx.get(f)):
            errors.append(f"context.{f}: testo oppure null se non fornito (non un segnaposto)")
    if not _full_date(ctx.get("as_of")):
        errors.append("context.as_of: data ISO richiesta")
    product_known = _text(ctx.get("product")) and not GENERIC_PRODUCT.match(ctx["product"].strip())
    if _text(ctx.get("product")) and not product_known:
        errors.append("context.product: etichetta generica («prodotto X», «un prodotto») non è un prodotto: usare null")

    outcome = doc.get("outcome")
    if outcome not in OUTCOMES:
        errors.append(f"outcome: uno tra {sorted(OUTCOMES)}")
    elif outcome != "COMPLETO" and not _text(doc.get("outcome_reason")):
        errors.append("outcome_reason: motivo richiesto per un esito non COMPLETO")

    markets = doc.get("markets")
    if markets in (None, []) and outcome == "BLOCCATO_DA_DATI":
        return errors  # prodotto o mercato non indicati (o scheda minima di un rifiuto): nessun mercato inventato
    if not isinstance(markets, list) or not markets:
        errors.append("markets: elenco non vuoto richiesto (vuoto o null solo con esito BLOCCATO_DA_DATI)")
        return errors

    seen, seen_rq, verified, incomplete = set(), set(), [], []
    for n, m in enumerate(markets):
        mid = m.get("id") if isinstance(m, dict) else None
        tag = mid if isinstance(mid, str) else f"markets[{n}]"
        if not isinstance(m, dict):
            errors.append(f"{tag}: deve essere un oggetto")
            continue
        if not isinstance(mid, str) or not EX_RE.match(mid):
            errors.append(f"{tag}: id nel formato EX-nn")
        elif mid in seen:
            errors.append(f"{tag}: id duplicato")
        seen.add(mid)
        if not _text(m.get("country")):
            errors.append(f"{tag}.country: richiesto")
        elif _macro_area(m.get("country")):
            errors.append(f"{tag}.country: «{m['country']}»: {MACRO_AREA_MSG}")

        # classificazione
        cl = m.get("classification")
        cl_verified = False
        if cl is None:
            incomplete.append(f"{tag}.classification null")
        elif not isinstance(cl, dict):
            errors.append(f"{tag}.classification: oggetto oppure null")
        else:
            st = cl.get("status")
            cl_verified = st == "VERIFICATO"
            verified.append(cl_verified)
            for f in ("code", "system"):
                if not _text_or_null(cl.get(f)):
                    errors.append(f"{tag}.classification.{f}: testo oppure null se non noto")
            _check_source_shape(cl.get("source"), f"{tag}.classification", errors)
            _status_gaps(cl, f"{tag}.classification", st, errors, "per una classificazione non verificata dire che cosa confermare (voce, parere di classificazione)")
            if cl.get("code") is None and st == "VERIFICATO":
                errors.append(f"{tag}.classification: VERIFICATO senza codice")
            if st == "VERIFICATO" and not _official_ok(cl.get("source")):
                errors.append(f"{tag}.classification: VERIFICATO richiede fonte ufficiale (source.official true) esaminata e datata")
            if cl.get("code") is not None and cl.get("source") is None and st not in ("DICHIARATO", "IPOTESI", "DA_CONFERMARE"):
                errors.append(f"{tag}.classification: codice senza fonte: stato DICHIARATO, IPOTESI o DA_CONFERMARE")
            if st != "VERIFICATO":
                incomplete.append(f"{tag}.classification {st}")

        # dazio e altri oneri
        duty = m.get("duty")
        if duty is None:
            incomplete.append(f"{tag}.duty null")
        elif not isinstance(duty, dict):
            errors.append(f"{tag}.duty: oggetto oppure null")
        else:
            dst = duty.get("status")
            verified.append(dst == "VERIFICATO")
            _status_gaps(duty, f"{tag}.duty", dst, errors, "per un dazio non verificato indicare fonte ufficiale da consultare")
            rate = duty.get("rate_percent")
            _check_source_shape(duty.get("source"), f"{tag}.duty", errors)
            if rate is not None:
                if not _num(rate) or rate < 0:
                    errors.append(f"{tag}.duty.rate_percent: numero non negativo oppure null")
                if not _source_ok(duty.get("source")):
                    errors.append(f"{tag}.duty: aliquota solo con fonte esaminata e datata")
                if not _text(duty.get("period")):
                    errors.append(f"{tag}.duty.period: periodo o base di riferimento richiesti con un'aliquota")
            if (rate is not None or dst == "VERIFICATO") and not _official_ok(duty.get("source")):
                errors.append(f"{tag}.duty: aliquota o dazio VERIFICATO solo da fonte ufficiale (source.official true) esaminata e datata")
            if dst == "VERIFICATO" and not cl_verified and not _gaps_ok(duty.get("gaps")):
                errors.append(f"{tag}.duty.gaps: dazio VERIFICATO con classificazione non verificata: dire di confermare che il prodotto rientri nella voce")
            decl = duty.get("declared_rate_percent")
            if decl is not None:
                if _third_party([duty.get("source")]):
                    if not _text(decl):
                        errors.append(f"{tag}.duty.declared_rate_percent: un'aliquota riferita da un terzo resta testo («circa 5%, detto a voce dallo spedizioniere»), mai un numero")
                elif not _num(decl) or decl < 0:
                    errors.append(f"{tag}.duty.declared_rate_percent: numero non negativo oppure null (testo solo per un'aliquota riferita da un terzo)")
                if rate is not None:
                    errors.append(f"{tag}.duty: aliquota dichiarata e aliquota verificata insieme: usare solo rate_percent")
                if dst not in ("DICHIARATO", "IPOTESI", "DA_CONFERMARE"):
                    errors.append(f"{tag}.duty: con aliquota solo dichiarata lo stato è DICHIARATO, IPOTESI o DA_CONFERMARE")
            if dst != "VERIFICATO":
                incomplete.append(f"{tag}.duty {dst}")
            oc = duty.get("other_charges")
            if oc is not None and not isinstance(oc, list):
                errors.append(f"{tag}.duty.other_charges: elenco oppure null")
                oc = None
            for k, c in enumerate(oc or []):
                ctag = f"{tag}.duty.other_charges[{k}]"
                if not isinstance(c, dict):
                    errors.append(f"{ctag}: oggetto {{kind, description, rate_percent, status, source, gaps}}")
                    continue
                if c.get("kind") not in CHARGE_KINDS:
                    errors.append(f"{ctag}.kind: uno tra {sorted(CHARGE_KINDS)} (IVA e imposte interne, accise, altro: distinti dal dazio)")
                if not _text_or_null(c.get("description")):
                    errors.append(f"{ctag}.description: testo oppure null")
                cst = c.get("status")
                verified.append(cst == "VERIFICATO")
                _check_source_shape(c.get("source"), ctag, errors)
                _status_gaps(c, ctag, cst, errors, "per un onere non verificato indicare la fonte da consultare")
                cr = c.get("rate_percent")
                if cr is not None and (not _num(cr) or cr < 0 or not _official_ok(c.get("source"))):
                    errors.append(f"{ctag}.rate_percent: aliquota solo numero non negativo da fonte ufficiale esaminata e datata, altrimenti null")
                if cst == "VERIFICATO" and not _official_ok(c.get("source")):
                    errors.append(f"{ctag}: VERIFICATO richiede fonte ufficiale (source.official true) esaminata e datata")
                if cst not in ("VERIFICATO", "NON_APPLICABILE"):
                    incomplete.append(f"{ctag} {cst}")

        # origine preferenziale
        orig = m.get("preferential_origin")
        if orig is None:
            incomplete.append(f"{tag}.preferential_origin null")
        elif not isinstance(orig, dict):
            errors.append(f"{tag}.preferential_origin: oggetto oppure null")
        else:
            claimed, ost = orig.get("claimed"), orig.get("status")
            if claimed not in (True, False, None):
                errors.append(f"{tag}.preferential_origin.claimed: true, false o null (da verificare)")
            _check_source_shape(orig.get("proof"), f"{tag}.preferential_origin.proof", errors)
            _check_source_shape(orig.get("source"), f"{tag}.preferential_origin", errors)
            _status_gaps(orig, f"{tag}.preferential_origin", ost, errors,
                         "per un'origine preferenziale da verificare indicare accordo applicabile, regole d'origine e prova da cercare")
            verified.append(ost == "VERIFICATO")
            if claimed is True and not _official_ok(orig.get("proof")):
                errors.append(f"{tag}.preferential_origin: origine preferenziale solo con prova esaminata e datata da fonte ufficiale (accordo, regole d'origine; proof.official true)")
            if claimed is True and ost != "VERIFICATO":
                errors.append(f"{tag}.preferential_origin: claimed true solo con stato VERIFICATO; una richiesta dell'utente resta claimed null con stato DICHIARATO o DA_CONFERMARE")
            if ost == "VERIFICATO" and (claimed is None or not _official_ok(orig.get("proof"))):
                errors.append(f"{tag}.preferential_origin: VERIFICATO richiede claimed true o false e una prova ufficiale esaminata e datata")
            if ost not in ("VERIFICATO", "NON_APPLICABILE"):
                incomplete.append(f"{tag}.preferential_origin {ost}")

        # requisiti
        reqs = m.get("requirements")
        if reqs is not None and not isinstance(reqs, list):
            errors.append(f"{tag}.requirements: elenco oppure null")
            reqs = None
        for r in reqs or []:
            rid = r.get("id") if isinstance(r, dict) else None
            rtag = f"{tag}/{rid}" if isinstance(rid, str) else f"{tag}/requirements"
            if not isinstance(r, dict):
                errors.append(f"{rtag}: deve essere un oggetto")
                continue
            if not isinstance(rid, str) or not RQ_RE.match(rid):
                errors.append(f"{rtag}: id nel formato RQ-nn")
            elif (mid, rid) in seen_rq:
                errors.append(f"{rtag}: id duplicato")
            seen_rq.add((mid, rid))
            if r.get("area") not in AREAS:
                errors.append(f"{rtag}.area: una tra {sorted(AREAS)} (dazio e oneri stanno in duty e duty.other_charges)")
            kind, st = r.get("kind"), r.get("status")
            verified.append(st == "VERIFICATO")
            if kind not in KINDS:
                errors.append(f"{rtag}.kind: uno tra {sorted(KINDS)}")
            if not _text(r.get("description")):
                errors.append(f"{rtag}.description: richiesta")
            eff = _sources(r, rtag, errors)
            if st not in STATUSES:
                errors.append(f"{rtag}.status: fuori dal vocabolario comune")
            if st == "CONFLITTO_FONTI":
                refs = {x.get("ref").strip().casefold() for x in eff if _text(x.get("ref"))}
                if r.get("sources") is None or len(refs) < 2:
                    errors.append(f"{rtag}: CONFLITTO_FONTI richiede almeno due fonti distinte in sources, nella stessa voce (non due requisiti separati)")
            if kind == "obbligo":
                if _third_party(eff):
                    errors.append(f"{rtag}: un'affermazione di un terzo riferita dall'utente (cliente, distributore, spedizioniere) non è mai un obbligo: raccomandazione o da_classificare")
                if not product_known:
                    errors.append(f"{rtag}: nessun obbligo per un prodotto non identificato")
                if not eff or not all(_official_ok(x) for x in eff):
                    errors.append(f"{rtag}: un obbligo richiede fonte ufficiale (source.official true) esaminata e datata (altrimenti da_classificare)")
                if st in ("IPOTESI", "MANCANTE", "CONFLITTO_FONTI"):
                    errors.append(f"{rtag}: un obbligo non può essere {st} (con fonti in conflitto nessun requisito è dichiarato valido: da_classificare)")
            if st == "VERIFICATO" and (not eff or not all(_source_ok(x) for x in eff)):
                errors.append(f"{rtag}: VERIFICATO richiede fonte esaminata e datata")
            if r.get("specialist_review") not in (True, False):
                errors.append(f"{rtag}.specialist_review: true o false")
            if st != "VERIFICATO" and not _gaps_ok(r.get("gaps")):
                errors.append(f"{rtag}.gaps: fonti o verifiche necessarie per un requisito non verificato")
            if kind == "da_classificare" or (st != "VERIFICATO" and not (kind == "raccomandazione" and st == "DICHIARATO")):
                incomplete.append(f"{rtag} {kind}/{st}")

    # esito: un risultato è un elemento VERIFICATO; le voci MANCANTE sono verifiche da svolgere su fonti ufficiali,
    # quindi con perimetro noto e nessun risultato l'esito è BLOCCATO_DA_FONTI (SKILL.md, passo 8)
    scope_known = product_known and bool(markets)
    _outcome_precedence(outcome, scope_known, any(verified), not scope_known, scope_known, errors)
    if outcome == "COMPLETO":
        if ctx.get("origin_country") is None:
            incomplete.append("context.origin_country null")
        if doc.get("questions") or doc.get("pending_decisions"):
            incomplete.append("questions o pending_decisions non vuote")
        if incomplete:
            errors.append("outcome: COMPLETO incompatibile con lacune (classificazione, dazio, oneri, origine preferenziale e requisiti "
                          f"sono fatti: tutti VERIFICATO; solo una raccomandazione può restare DICHIARATO): {incomplete}")
    return errors

if __name__ == "__main__":
    sys.exit(run(sys.argv, "validate_compliance.py", validate))
