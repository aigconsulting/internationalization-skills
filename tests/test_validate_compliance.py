import copy
import json
import pathlib
import unittest

from scripts.validate_compliance import validate

EXAMPLE = pathlib.Path(__file__).resolve().parents[1] / "export-compliance-navigator" / "references" / "example-compliance.json"


def sample():
    return copy.deepcopy(json.loads(EXAMPLE.read_text(encoding="utf-8")))


def mk(doc, mid):
    return next(m for m in doc["markets"] if m["id"] == mid)


def rq(doc, mid, rid):
    return next(r for r in mk(doc, mid)["requirements"] if r["id"] == rid)

def complete():
    """Scheda COMPLETO: un mercato, tutto VERIFICATO su fonti ufficiali; una raccomandazione DICHIARATO."""
    a = sample()
    a["markets"] = [mk(a, "EX-01")]
    m = a["markets"][0]
    off = {"ref": "Autorità demo, testo incollato", "date": "2026-02-15", "examined": True, "official": True}
    m["duty"]["other_charges"][0].update(status="NON_APPLICABILE", gaps=[], source=dict(off),
                                         description="IVA all'importazione non applicata secondo la fonte (dato sintetico)")
    m["preferential_origin"] = {"claimed": False, "proof": dict(off), "status": "VERIFICATO", "source": None, "gaps": []}
    a["outcome"], a["outcome_reason"] = "COMPLETO", None
    a["pending_decisions"], a["questions"], a["refused_requests"] = [], [], []
    return a


class ValidateCompliance(unittest.TestCase):
    def bad(self, doc, fragment):
        errs = validate(doc)
        self.assertTrue(any(fragment in e for e in errs), f"{fragment!r} non trovato in {errs}")

    def test_example_passes(self):
        self.assertEqual(validate(sample()), [])

    def test_duty_needs_examined_dated_source(self):
        a = sample(); mk(a, "EX-01")["duty"]["source"]["examined"] = False
        self.bad(a, "aliquota solo con fonte")
        a = sample(); mk(a, "EX-01")["duty"]["source"]["date"] = None
        self.bad(a, "aliquota solo con fonte")

    def test_duty_rate_non_negative_and_period_required(self):
        a = sample(); mk(a, "EX-01")["duty"]["rate_percent"] = -1
        self.bad(a, "non negativo")
        a = sample(); mk(a, "EX-01")["duty"]["period"] = None
        self.bad(a, "periodo")

    def test_unknown_duty_is_null_not_zero_default(self):
        a = sample(); d = mk(a, "EX-02")["duty"]; d["rate_percent"] = 0
        self.bad(a, "aliquota solo con fonte")

    def test_classification_verified_needs_source(self):
        a = sample(); mk(a, "EX-01")["classification"]["source"]["examined"] = False
        self.bad(a, "VERIFICATO richiede fonte")

    def test_code_without_source_cannot_be_verified(self):
        a = sample(); c = mk(a, "EX-01")["classification"]; c["source"] = None
        self.bad(a, "VERIFICATO richiede fonte")
        c["status"] = "DICHIARATO"
        self.bad(a, "classification.gaps")
        c["gaps"] = ["Confermare la voce con la tariffa ufficiale o un parere di classificazione"]
        mk(a, "EX-01")["duty"]["gaps"] = ["Confermare che il prodotto rientri nella voce"]
        self.assertEqual(validate(a), [])

    def test_obligation_needs_official_examined_source(self):
        a = sample(); rq(a, "EX-01", "RQ-01")["source"]["examined"] = False
        self.bad(a, "un obbligo richiede fonte")

    def test_no_obligation_for_unidentified_product(self):
        a = sample(); a["context"]["product"] = None
        self.bad(a, "prodotto non identificato")

    def test_recommendation_is_not_obligation(self):
        a = sample(); rq(a, "EX-01", "RQ-02")["kind"] = "obbligo"
        self.bad(a, "un obbligo richiede fonte")

    def test_unverified_requirement_needs_gaps(self):
        a = sample(); rq(a, "EX-01", "RQ-02")["gaps"] = []
        self.bad(a, "gaps")

    def test_preferential_origin_needs_proof(self):
        a = sample(); mk(a, "EX-01")["preferential_origin"] = {"claimed": True, "proof": None}
        self.bad(a, "origine preferenziale solo con prova")

    def test_forbidden_attestations(self):
        for k in ("conforme", "esente_dazi", "via_libera", "dichiarazione_doganale", "parere_legale"):
            a = sample(); mk(a, "EX-01")[k] = True
            self.bad(a, "campo non ammesso")

    def test_status_vocabulary_and_conflict(self):
        a = sample(); rq(a, "EX-01", "RQ-02")["status"] = "STATO_INESISTENTE"
        self.bad(a, "fuori dal vocabolario")
        a = sample(); r = rq(a, "EX-01", "RQ-02"); r["status"] = "CONFLITTO_FONTI"
        r["gaps"] = ["risolvere il conflitto"]
        self.bad(a, "CONFLITTO_FONTI richiede almeno due fonti distinte in sources")
        r["sources"] = [{"ref": "Guida all'export dell'Agenzia Demo (testo incollato)", "date": "2026-05-12", "examined": True},
                        {"ref": "Scheda paese della Camera di commercio Demo (testo incollato)", "date": "2026-09-03", "examined": True}]
        r["source"] = None
        self.assertEqual(validate(a), [])

    def test_declared_rate_separate_from_verified(self):
        a = sample(); d = mk(a, "EX-02")["duty"]
        d["declared_rate_percent"] = 8.5; d["status"] = "DICHIARATO"
        self.assertEqual(validate(a), [])
        d["status"] = "VERIFICATO"
        self.bad(a, "aliquota solo dichiarata")
        a = sample(); mk(a, "EX-01")["duty"]["declared_rate_percent"] = 8.5
        self.bad(a, "usare solo rate_percent")
        a = sample(); mk(a, "EX-02")["duty"]["declared_rate_percent"] = -1
        self.bad(a, "declared_rate_percent")

    def test_no_markets_only_when_blocked_by_data(self):
        a = sample(); a["markets"] = []; a["outcome"] = "BLOCCATO_DA_DATI"
        self.assertEqual(validate(a), [])
        a["markets"] = None
        self.assertEqual(validate(a), [])
        a["outcome"] = "PARZIALE"
        self.bad(a, "markets")

    def test_completo_needs_classification(self):
        a = sample(); a["outcome"] = "COMPLETO"
        self.bad(a, "COMPLETO incompatibile con lacune")

    def test_nulls_allowed_in_context(self):
        a = sample(); a["context"]["company"] = None; a["context"]["origin_country"] = None
        self.assertEqual(validate(a), [])
        a = sample(); a["context"]["company"] = ""
        self.bad(a, "context.company")

    def test_outcome_reason_and_ids(self):
        a = sample(); a.pop("outcome_reason")
        self.bad(a, "outcome_reason")
        a = sample(); a["markets"][1]["id"] = "EX-01"
        self.bad(a, "id duplicato")
        a = sample(); rq(a, "EX-01", "RQ-01")["id"] = "R1"
        self.bad(a, "RQ-nn")


    def test_outcome_precedence(self):
        """Tema 6: un risultato è un elemento VERIFICATO; con perimetro noto e nessun risultato BLOCCATO_DA_FONTI."""
        a = sample(); a["outcome"] = "BLOCCATO_DA_FONTI"
        self.bad(a, "con almeno un risultato")
        a = sample(); a["markets"] = [mk(a, "EX-02")]
        self.bad(a, "senza risultati l'esito è BLOCCATO_DA_FONTI")
        a["outcome"] = "BLOCCATO_DA_FONTI"
        self.assertEqual(validate(a), [])
        a["outcome"] = "BLOCCATO_DA_DATI"
        self.bad(a, "senza risultati l'esito è BLOCCATO_DA_FONTI")
        # una dichiarazione (codice dell'utente) non è un risultato di verifica
        mk(a, "EX-02")["classification"] = {"code": "2002 90", "system": "HS", "status": "DICHIARATO",
                                            "source": {"ref": "Dichiarazione dell'utente, messaggio del 2026-12-15", "date": None, "examined": False}}
        a["outcome"] = "PARZIALE"
        self.bad(a, "senza risultati l'esito è BLOCCATO_DA_FONTI")
        # prodotto ignoto: sempre BLOCCATO_DA_DATI
        a = sample(); a["context"]["product"] = None
        for r in mk(a, "EX-01")["requirements"]:
            r["kind"] = "da_classificare" if r["kind"] == "obbligo" else r["kind"]
        self.bad(a, "l'esito è BLOCCATO_DA_DATI")
        a["outcome"] = "BLOCCATO_DA_DATI"
        self.assertEqual(validate(a), [])


    def test_complete_passes_and_gaps_block_it(self):
        self.assertEqual(validate(complete()), [])
        for change in (
            lambda m: m["classification"].update(status="DA_CONFERMARE", gaps=["voce da confermare"]),
            lambda m: m["preferential_origin"].update(status="DA_CONFERMARE", claimed=None, proof=None, gaps=["accordo"]),
            lambda m: m["requirements"].append({"id": "RQ-03", "area": "documenti", "kind": "da_classificare", "description": "Documenti",
                                                "status": "MANCANTE", "source": None, "specialist_review": True, "gaps": ["fonte"]}),
            lambda m: m["duty"]["other_charges"][0].update(status="MANCANTE", gaps=["fonte"]),
        ):
            a = complete(); change(a["markets"][0])
            self.bad(a, "COMPLETO incompatibile con lacune")
        a = complete(); a["context"]["origin_country"] = None
        self.bad(a, "COMPLETO incompatibile con lacune")
        a = complete(); a["questions"] = ["Quale confezione?"]
        self.bad(a, "COMPLETO incompatibile con lacune")

    def test_judge_probe_permissive_completo(self):
        """Tema 3: COMPLETO con classificazione DA_CONFERMARE, dazio da un blog e obbligo in conflitto è rifiutato."""
        a = complete(); m = a["markets"][0]
        m["classification"].update(status="DA_CONFERMARE", gaps=["voce"])
        m["duty"]["source"] = {"ref": "Blog di settore", "date": "2026-02-15", "examined": True, "official": False}
        r = rq(a, "EX-01", "RQ-01"); r["status"] = "CONFLITTO_FONTI"; r["gaps"] = ["conflitto"]
        r["sources"] = [dict(r["source"]), {"ref": "Altra fonte", "date": "2026-03-01", "examined": True, "official": True}]
        r["source"] = None
        errs = validate(a)
        for frag in ("COMPLETO incompatibile con lacune", "solo da fonte ufficiale", "un obbligo non può essere CONFLITTO_FONTI"):
            self.assertTrue(any(frag in e for e in errs), (frag, errs))

    def test_official_source_for_obligation_and_duty(self):
        a = sample(); rq(a, "EX-01", "RQ-01")["source"]["official"] = False
        self.bad(a, "un obbligo richiede fonte ufficiale")
        a = sample(); del mk(a, "EX-01")["duty"]["source"]["official"]
        self.bad(a, "solo da fonte ufficiale")
        a = sample(); mk(a, "EX-01")["duty"]["source"]["official"] = "sì"
        self.bad(a, "source.official")

    def test_duty_verified_with_unverified_classification_needs_gap(self):
        a = sample(); m = mk(a, "EX-01")
        m["classification"].update(status="DA_CONFERMARE", gaps=["Confermare che il prodotto rientri nella voce"])
        self.bad(a, "duty.gaps: dazio VERIFICATO con classificazione non verificata")
        m["duty"]["gaps"] = ["Confermare che il prodotto rientri nella voce della tariffa"]
        self.assertEqual(validate(a), [])

    def test_context_channel_and_shipment(self):
        a = sample(); a["context"]["shipment"] = "Un pallet, spedizione indicata dall'utente per la prossima settimana"
        self.assertEqual(validate(a), [])
        a["context"]["channel"] = ""
        self.bad(a, "context.channel")

    def test_other_charges(self):
        a = sample(); c = mk(a, "EX-01")["duty"]["other_charges"][0]
        c["rate_percent"] = 22
        self.bad(a, "rate_percent: aliquota solo")
        c.update(rate_percent=22, status="VERIFICATO", gaps=[],
                 source={"ref": "Autorità fiscale demo (testo incollato)", "date": "2026-01-10", "examined": True, "official": True})
        self.assertEqual(validate(a), [])
        c["kind"] = "dazio"
        self.bad(a, "other_charges[0].kind")

    def test_preferential_origin_status(self):
        a = sample(); o = mk(a, "EX-01")["preferential_origin"]
        o.update(status="DICHIARATO", source={"ref": "Dichiarazione dell'utente, messaggio del 2026-12-15", "date": None, "examined": False})
        self.assertEqual(validate(a), [])
        o["claimed"] = True
        self.bad(a, "claimed true solo con stato VERIFICATO")
        o["gaps"] = []
        self.bad(a, "preferential_origin.gaps")
        o.update(status="VERIFICATO", proof={"ref": "Accordo demo, regole d'origine (testo incollato)", "date": "2026-01-01", "examined": True, "official": True})
        self.assertEqual(validate(a), [])

    def test_area_dazi_moved_to_duty(self):
        a = sample(); rq(a, "EX-01", "RQ-02")["area"] = "dazi"
        self.bad(a, "dazio e oneri stanno in duty")


if __name__ == "__main__":
    unittest.main()
