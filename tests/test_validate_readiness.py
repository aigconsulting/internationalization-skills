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
        a = sample(); dm(a, "DM-01")["measure"]["period"] = None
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

    def test_conflict_status_ok_with_gaps(self):
        a = sample(); d = dm(a, "DM-02"); d["status"] = "CONFLITTO_FONTI"; d["gaps"] = ["risolvere il conflitto"]
        self.assertEqual(validate(a), [])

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


if __name__ == "__main__":
    unittest.main()
