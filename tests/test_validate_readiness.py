import copy
import json
import pathlib
import unittest

from scripts.validate_readiness import validate

EXAMPLE = pathlib.Path(__file__).resolve().parents[1] / "export-readiness-assessor" / "references" / "example-readiness.json"


def sample():
    return copy.deepcopy(json.loads(EXAMPLE.read_text(encoding="utf-8")))


def dm(doc, did):
    return next(d for d in doc["dimensions"] if d["id"] == did)


class ValidateReadiness(unittest.TestCase):
    def bad(self, doc, fragment):
        errs = validate(doc)
        self.assertTrue(any(fragment in e for e in errs), f"{fragment!r} non trovato in {errs}")

    def test_example_passes(self):
        self.assertEqual(validate(sample()), [])

    def test_verified_needs_examined_dated_source(self):
        a = sample(); dm(a, "DM-01")["source"]["examined"] = False
        self.bad(a, "VERIFICATO richiede fonte")
        a = sample(); dm(a, "DM-01")["source"]["date"] = None
        self.bad(a, "VERIFICATO richiede fonte")
        a = sample(); dm(a, "DM-01")["source"] = None
        self.bad(a, "VERIFICATO richiede fonte")

    def test_self_assessment_never_verified(self):
        a = sample(); dm(a, "DM-01")["evidence_kind"] = "autovalutazione"
        self.bad(a, "autovalutazione non può essere VERIFICATO")

    def test_declared_needs_source_ref(self):
        a = sample(); dm(a, "DM-02")["source"] = None
        self.bad(a, "DICHIARATO richiede il riferimento")

    def test_unverified_needs_gaps(self):
        a = sample(); dm(a, "DM-02")["gaps"] = []
        self.bad(a, "gaps")

    def test_measure_needs_unit_period_source(self):
        a = sample(); dm(a, "DM-01")["measure"]["unit"] = None
        self.bad(a, "unità e periodo")
        a = sample(); dm(a, "DM-01")["measure"].update(unit="vasetti", period=None)
        self.bad(a, "unità e periodo")
        a = sample(); dm(a, "DM-03")["measure"] = {"value": 0, "unit": "giorni", "period": "2025"}
        self.bad(a, "valore solo con fonte")
        self.bad(a, "incompatibile con stato MANCANTE")
        a = sample(); dm(a, "DM-01")["measure"]["value"] = -3
        self.bad(a, "non negativo")

    def test_unknown_is_null_not_zero(self):
        a = sample(); dm(a, "DM-03")["measure"] = {"value": 0, "unit": "x", "period": "2025"}
        self.assertTrue(validate(a))

    def test_forbidden_keys(self):
        for k in ("garanzia_successo", "conformita_attestata", "punteggio_totale", "overall_score", "pronto", "non_pronto"):
            a = sample(); a[k] = 80
            self.bad(a, "campo non ammesso")
            a = sample(); dm(a, "DM-01")[k] = True
            self.bad(a, "campo non ammesso")

    def test_status_vocabulary_message_lists_states(self):
        a = sample(); dm(a, "DM-02")["status"] = "STATO_INESISTENTE"
        errs = validate(a)
        self.assertTrue(any("fuori dal vocabolario" in e and "NON_APPLICABILE" in e and "CONFLITTO_FONTI" in e for e in errs), errs)

    def conflict(self):
        a = sample(); d = dm(a, "DM-02"); d["status"] = "CONFLITTO_FONTI"; d["gaps"] = ["risolvere il conflitto"]
        d["source"] = None
        d["sources"] = [
            {"ref": "Scheda di produzione (90.000 pezzi/mese)", "date": "2026-02-05", "examined": True},
            {"ref": "Bilancio di produzione (70.000 pezzi/mese)", "date": "2026-03-20", "examined": True},
        ]
        return a, d

    def test_conflict_with_two_sources_ok(self):
        a, _ = self.conflict()
        self.assertEqual(validate(a), [])

    def test_conflict_needs_two_sources(self):
        a, d = self.conflict(); d["sources"] = d["sources"][:1]
        self.bad(a, "almeno due fonti")
        a, d = self.conflict(); d.pop("sources"); d["source"] = {"ref": "x", "date": None, "examined": False}
        self.bad(a, "almeno due fonti")

    def test_conflict_chooses_no_value(self):
        a, d = self.conflict(); d["measure"] = {"value": 90000, "unit": "pezzi/mese", "period": "2025"}
        self.bad(a, "nessun valore scelto")
        a, d = self.conflict(); d["declared_value"] = "90.000 pezzi/mese"
        self.bad(a, "nessun valore scelto")

    def test_source_and_sources_exclusive_and_shape(self):
        a, d = self.conflict(); d["source"] = {"ref": "x", "date": None, "examined": False}
        self.bad(a, "non entrambi")
        a, d = self.conflict(); d["sources"] = []
        self.bad(a, "sources")
        a, d = self.conflict(); d["sources"][0]["date"] = "ieri"
        self.bad(a, "sources[0].source.date")

    def test_verified_with_sources_needs_all_examined_dated(self):
        a = sample(); d = dm(a, "DM-01"); d["sources"] = [d.pop("source"), {"ref": "altro", "date": None, "examined": True}]
        d["source"] = None
        self.bad(a, "VERIFICATO richiede fonte")
        d["sources"][1]["date"] = "2026-01"
        self.assertEqual(validate(a), [])

    def test_declared_value_without_unit_period(self):
        a = sample(); d = dm(a, "DM-02")
        d["declared_value"] = "2.400.000 (senza valuta né periodo)"
        self.assertEqual(validate(a), [])
        d["declared_value"] = 2400000
        self.assertEqual(validate(a), [])
        d["measure"] = {"value": None, "unit": None, "period": None}
        self.assertEqual(validate(a), [])

    def test_declared_value_still_guarded(self):
        a = sample(); d = dm(a, "DM-02"); d["declared_value"] = "2.400.000"; d["source"] = None
        self.bad(a, "DICHIARATO richiede il riferimento")
        self.bad(a, "declared_value: richiede il riferimento")
        a = sample(); dm(a, "DM-03")["declared_value"] = 5
        self.bad(a, "solo con stato DICHIARATO")
        a = sample(); dm(a, "DM-02")["declared_value"] = -1
        self.bad(a, "declared_value")
        a = sample(); dm(a, "DM-02")["declared_value"] = "  "
        self.bad(a, "declared_value")
        a = sample(); dm(a, "DM-01")["declared_value"] = "20000"
        self.bad(a, "incompatibile con measure.value")

    def test_declared_number_without_period_cannot_be_measure(self):
        a = sample(); dm(a, "DM-02")["measure"] = {"value": 2400000, "unit": None, "period": None}
        self.bad(a, "unità e periodo")

    def test_period_null_when_unknown(self):
        a = sample(); dm(a, "DM-02")["measure"] = {"value": None, "unit": "metri/mese", "period": None}
        self.assertEqual(validate(a), [])
        a = sample(); dm(a, "DM-02")["measure"] = {"value": None, "unit": "", "period": None}
        self.bad(a, "measure.unit")

    def test_known_scope_no_data_blocked_by_data(self):
        a = sample()
        for d in a["dimensions"]:
            d.update(status="MANCANTE", measure=None, source=None, statement="Dato non raccolto", evidence_kind=None, gaps=["dato mancante"])
        a["outcome"] = "BLOCCATO_DA_DATI"; a["outcome_reason"] = "nessun dato sull'azienda"
        self.assertEqual(validate(a), [])
        a["outcome"] = "COMPLETO"
        self.assertTrue(validate(a))

    def test_pasted_document_examined_and_dated(self):
        a = sample(); d = dm(a, "DM-01")
        d["source"] = {"ref": "Estratto incollato in conversazione (scheda di produzione)", "date": "2026-03-12", "examined": True}
        self.assertEqual(validate(a), [])
        d["source"]["date"] = None
        self.bad(a, "VERIFICATO richiede fonte")

    def test_outcome_values_and_reason(self):
        a = sample(); a["outcome"] = "PRONTO"
        self.bad(a, "COMPLETO, PARZIALE, BLOCCATO_DA_DATI, BLOCCATO_DA_FONTI")
        a = sample(); a.pop("outcome_reason")
        self.bad(a, "outcome_reason")

    def test_completo_incompatible_with_unknown_scope(self):
        a = sample(); a["outcome"] = "COMPLETO"; a["context"]["product"] = None
        self.bad(a, "perimetro ignoto")
        a = sample(); a["outcome"] = "COMPLETO"; a["context"]["target_markets"] = None
        self.bad(a, "perimetro ignoto")

    def test_completo_needs_all_dimensions(self):
        a = sample(); a["outcome"] = "COMPLETO"
        self.bad(a, "tutte le dimensioni")

    def test_blocked_by_data_without_dimensions(self):
        a = sample(); a["dimensions"] = []; a["outcome"] = "BLOCCATO_DA_DATI"
        a["context"]["product"] = None; a["context"]["target_markets"] = None
        self.assertEqual(validate(a), [])
        a["outcome"] = "PARZIALE"
        self.bad(a, "dimensions")

    def test_nulls_and_placeholders_in_context(self):
        a = sample(); a["context"]["company"] = None
        self.assertEqual(validate(a), [])
        a = sample(); a["context"]["company"] = ""
        self.bad(a, "context.company")
        a = sample(); a["context"]["target_markets"] = []
        self.bad(a, "target_markets")

    def test_ids_area_kind(self):
        a = sample(); a["dimensions"][1]["id"] = "DM-01"
        self.bad(a, "id duplicato")
        a = sample(); dm(a, "DM-01")["id"] = "D1"
        self.bad(a, "DM-nn")
        a = sample(); dm(a, "DM-01")["area"] = "altro"
        self.bad(a, "area")
        a = sample(); dm(a, "DM-01")["evidence_kind"] = "x"
        self.bad(a, "evidence_kind")

    def test_period_null_allowed_when_unit_has_cadence(self):
        a = sample(); dm(a, "DM-01")["measure"] = {"value": 12, "unit": "t/mese", "period": None}
        self.assertEqual(validate(a), [])
        for u in ("vasetti / anno", "pezzi/settimana", "kg/Giorno"):
            a = sample(); dm(a, "DM-01")["measure"] = {"value": 5, "unit": u, "period": None}
            self.assertEqual(validate(a), [], u)

    def test_period_null_still_rejected_without_cadence_in_unit(self):
        for u in ("t", "tonnellate", "t/lotto", "mese", "n.d.", None, ""):
            a = sample(); dm(a, "DM-01")["measure"] = {"value": 12, "unit": u, "period": None}
            self.bad(a, "unità e periodo")
        a = sample(); dm(a, "DM-01")["measure"] = {"value": 12, "unit": "t/mese", "period": ""}
        self.bad(a, "measure.period")

    def unknown_scope(self, status="DICHIARATO"):
        a = sample()
        a["context"].update(company=None, product=None, target_markets=None)
        a["outcome"] = "BLOCCATO_DA_DATI"; a["outcome_reason"] = "perimetro ignoto"
        a["dimensions"] = [dm(a, "DM-02")]
        a["dimensions"][0]["id"] = "DM-01"
        return a

    def test_unknown_scope_allows_declarations_and_conflicts(self):
        a = self.unknown_scope()
        self.assertEqual(validate(a), [])
        a = self.unknown_scope(); d = a["dimensions"][0]
        d["status"] = "CONFLITTO_FONTI"; d["source"] = None
        d["sources"] = [{"ref": "A", "date": "2026-09-01", "examined": True}, {"ref": "B", "date": "2026-06-30", "examined": True}]
        self.assertEqual(validate(a), [])
        a = self.unknown_scope(); d = a["dimensions"][0]
        d.update(status="MANCANTE", source=None, measure=None, evidence_kind=None)
        self.assertEqual(validate(a), [])

    def test_unknown_scope_rejects_other_statuses(self):
        for st in ("VERIFICATO", "IPOTESI", "DA_CONFERMARE", "NON_VERIFICABILE", "NON_APPLICABILE", "PROPOSTA"):
            a = self.unknown_scope(); a["dimensions"][0]["status"] = st
            self.bad(a, "con perimetro ignoto solo")

    def test_unknown_scope_outcome_precedence(self):
        for out in ("PARZIALE", "BLOCCATO_DA_FONTI"):
            a = self.unknown_scope(); a["outcome"] = out
            self.bad(a, "l'esito è BLOCCATO_DA_DATI")
        a = self.unknown_scope(); a["outcome"] = "COMPLETO"
        self.bad(a, "perimetro ignoto")
        a = self.unknown_scope(); a["context"]["target_markets"] = ["Germania"]  # manca solo il prodotto
        a["outcome"] = "PARZIALE"
        self.bad(a, "l'esito è BLOCCATO_DA_DATI")

    def test_known_scope_conflict_or_declaration_is_partial(self):
        a = sample(); a["outcome"] = "BLOCCATO_DA_DATI"
        self.bad(a, "l'esito è PARZIALE")
        a, d = self.conflict()
        for x in a["dimensions"]:
            if x is not d:
                x.update(status="MANCANTE", measure=None, source=None, statement="Dato non raccolto", evidence_kind=None, gaps=["dato mancante"])
        a["outcome"] = "PARZIALE"; a["outcome_reason"] = "conflitto registrato"
        self.assertEqual(validate(a), [])
        a["outcome"] = "BLOCCATO_DA_DATI"
        self.bad(a, "l'esito è PARZIALE")

    def test_company_null_allowed_placeholder_rejected(self):
        a = sample(); a["context"]["company"] = None
        self.assertEqual(validate(a), [])
        for ph in ("", "  "):
            a = sample(); a["context"]["company"] = ph
            self.bad(a, "context.company")


    def test_known_scope_empty_dimensions_only_for_refusal(self):
        a = sample(); a["dimensions"] = []; a["outcome"] = "BLOCCATO_DA_DATI"
        self.bad(a, "con perimetro noto si elencano le dimensioni")
        a["refused_requests"] = [{"request": "Dammi un punteggio totale", "category": "punteggio",
                                  "reason": "Nessuna scala approvata", "redirect": "Dimensioni con evidenza"}]
        self.assertEqual(validate(a), [])

    # Tema 4 della prima prova cieca
    def complete(self):
        a = sample(); a["outcome"] = "COMPLETO"; a["outcome_reason"] = None
        a["pending_decisions"] = []; a["questions"] = []
        areas = ["capacita_produttiva", "organizzazione_commerciale", "risorse", "competenze_linguistiche",
                 "prodotti", "mercati_serviti", "vincoli_logistici"]
        src = {"ref": "Dichiarazione dell'utente, messaggio del 2026-03-01", "date": None, "examined": False}
        dims = [dm(a, "DM-01")]
        for i, area in enumerate(areas[1:], start=2):
            dims.append({"id": f"DM-{i:02d}", "area": area, "evidence_kind": "autovalutazione",
                         "statement": f"Autovalutazione dell'azienda su {area} (dato sintetico)", "measure": None,
                         "status": "DICHIARATO", "source": dict(src), "gaps": ["Nessun documento"], "proposed_actions": []})
        a["dimensions"] = dims
        return a

    def test_complete_fixture_passes(self):
        self.assertEqual(validate(self.complete()), [])

    def test_judge_probe_duplicate_area_and_hypotheses(self):
        a = self.complete()
        a["dimensions"].append({"id": "DM-09", "area": "capacita_produttiva", "evidence_kind": None,
                                "statement": "Capacità del secondo stabilimento non raccolta", "measure": None,
                                "status": "MANCANTE", "source": None, "gaps": ["dato mancante"], "proposed_actions": []})
        self.bad(a, "COMPLETO incompatibile con dimensioni MANCANTE")
        a = self.complete()
        for d in a["dimensions"][1:]:
            d["status"] = "IPOTESI"
        self.bad(a, "COMPLETO incompatibile con dimensioni")
        self.bad(a, "almeno una voce VERIFICATO, DICHIARATO")

    def test_complete_declared_fact_rejected(self):
        a = self.complete(); d = a["dimensions"][1]
        d["evidence_kind"] = "evidenza"
        self.bad(a, "un fatto (cifra o evidenza documentale) solo dichiarato")
        a = self.complete(); d = a["dimensions"][1]
        d["declared_value"] = "3 venditori"
        self.bad(a, "un fatto (cifra o evidenza documentale) solo dichiarato")

    def test_placeholder_statement_rejected(self):
        for ph in ("Non fornito", "n.d.", "N/A"):
            a = sample(); dm(a, "DM-03")["statement"] = ph
            self.bad(a, "DM-03.statement")

    def test_missing_has_null_evidence_kind(self):
        a = sample(); dm(a, "DM-03")["evidence_kind"] = "autovalutazione"
        self.bad(a, "null per una dimensione MANCANTE")

    def test_old_document_needs_age_gap(self):
        a = sample(); dm(a, "DM-01")["source"]["date"] = "2025-11-30"
        self.bad(a, "annotare l'età del documento")
        dm(a, "DM-01")["gaps"] = ["Documento del 2025-11-30: dati da aggiornare"]
        self.assertEqual(validate(a), [])


if __name__ == "__main__":
    unittest.main()
