"""Testes de serviço e de interface (AppTest) para a página de recategorização de faturas."""

from datetime import date
from pathlib import Path
import unittest

from streamlit.testing.v1 import AppTest

from src.core.database import SessionLocal
from src.models.categorization_rule import CategorizationRule
from src.models.category import Category
from src.models.institution import Institution
from src.models.invoice import Invoice
from src.models.invoice_item import InvoiceItem
from src.services.auth_service import AuthService
from src.services.categorizer import CategorizerService


class TestRecategorizePage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db = SessionLocal()
        cls.user = AuthService.get_or_create_default_user(cls.db)
        cls.inst = cls.db.query(Institution).filter_by(slug="nubank").first()
        cls.cat_outros = CategorizerService.get_default_category(cls.db)
        cls.cat_alim = CategorizerService.get_category_by_name(cls.db, "Alimentação")
        cls.cat_saude = CategorizerService.get_category_by_name(cls.db, "Saúde / Farmácia")

    @classmethod
    def tearDownClass(cls):
        cls.db.close()

    def _create_sample_invoice(self, month: int = 7, year: int = 2026) -> Invoice:
        existing = (
            self.db.query(Invoice)
            .filter_by(
                user_id=self.user.id,
                institution_id=self.inst.id,
                reference_month=month,
                reference_year=year,
            )
            .first()
        )
        if existing:
            self.db.delete(existing)
            self.db.commit()

        inv = Invoice(
            user_id=self.user.id,
            institution_id=self.inst.id,
            reference_month=month,
            reference_year=year,
            due_date=date(year, month, 15),
            total_amount=250.0,
        )
        self.db.add(inv)
        self.db.flush()

        item1 = InvoiceItem(
            invoice_id=inv.id,
            category_id=self.cat_outros.id,
            purchase_date=date(year, month, 2),
            description="MERCADINHO BAIRRO ALFA",
            amount=100.0,
        )
        item2 = InvoiceItem(
            invoice_id=inv.id,
            category_id=self.cat_alim.id,
            purchase_date=date(year, month, 3),
            description="DROGARIA MODELO",
            amount=150.0,
        )
        self.db.add_all([item1, item2])
        self.db.commit()
        self.db.refresh(inv)
        return inv

    def test_reapply_rules_and_bulk_reclassify(self):
        inv = self._create_sample_invoice(month=8, year=2026)
        rule = CategorizationRule(
            user_id=self.user.id,
            category_id=self.cat_alim.id,
            pattern="MERCADINHO BAIRRO ALFA",
            match_type="CONTAINS",
            priority=10,
        )
        self.db.add(rule)
        self.db.commit()

        try:
            # only_others=True deve atualizar item1 (Outros -> Alimentação) e preservar item2
            res_others = CategorizerService.reapply_rules_to_invoice(
                self.db, self.user.id, inv.id, only_others=True
            )
            self.assertEqual(res_others["total"], 2)
            self.assertEqual(res_others["updated"], 1)

            # only_others=False deve atualizar item2 (Alimentação -> Saúde / Farmácia via léxico)
            res_all = CategorizerService.reapply_rules_to_invoice(
                self.db, self.user.id, inv.id, only_others=False
            )
            self.assertEqual(res_all["total"], 2)
            self.assertEqual(res_all["updated"], 1)

            # bulk_reclassify_items com apply_to_future=False
            items = sorted(inv.items, key=lambda x: x.purchase_date)
            updated = CategorizerService.bulk_reclassify_items(
                self.db,
                self.user.id,
                [{"item_id": items[0].id, "new_category_id": self.cat_outros.id}],
                apply_to_future=False,
            )
            self.assertEqual(updated, 1)
            self.db.refresh(items[0])
            self.assertEqual(items[0].category_id, self.cat_outros.id)
        finally:
            self.db.delete(rule)
            self.db.delete(inv)
            self.db.commit()

    def test_recategorize_page_apptest(self):
        inv = self._create_sample_invoice(month=9, year=2026)
        rule = CategorizationRule(
            user_id=self.user.id,
            category_id=self.cat_alim.id,
            pattern="MERCADINHO BAIRRO ALFA",
            match_type="CONTAINS",
            priority=10,
        )
        self.db.add(rule)
        self.db.commit()

        try:
            app_path = str(Path(__file__).resolve().parent.parent / "app.py")
            at = AppTest.from_file(app_path, default_timeout=10).run()
            assert not at.exception
            at.switch_page("pages/5_Recategorizar_Fatura.py").run()
            assert not at.exception

            # Seleciona a fatura criada (caso haja outras)
            at.selectbox(key="recat_invoice_select").select(inv.id).run()
            assert not at.exception
            assert len(at.data_editor) == 1
            assert len(at.data_editor[0].value) == 2

            # Testa filtro "Somente Outros"
            at.toggle(key="recat_only_others").set_value(True).run()
            assert not at.exception
            assert len(at.data_editor[0].value) == 1

            # Remove filtro e testa reaplicação apenas em "Outros"
            at.toggle(key="recat_only_others").set_value(False).run()
            at.button(key="btn_reapply_others").click().run()
            assert not at.exception
            assert at.success

            # Testa edição em lote via data_editor dentro do form
            editor_key = at.data_editor[0].key
            at.session_state[editor_key] = {
                "edited_rows": {0: {"Categoria": self.cat_saude.name}},
                "added_rows": [],
                "deleted_rows": [],
            }
            at.checkbox(key="recat_form_memorize").uncheck()
            at.form(key="recat_batch_form").form_submit_button[0].click().run()
            assert not at.exception
            assert at.success
        finally:
            self.db.expire_all()
            rule_in_db = self.db.query(CategorizationRule).filter_by(id=rule.id).first()
            if rule_in_db:
                self.db.delete(rule_in_db)
            inv_in_db = self.db.query(Invoice).filter_by(id=inv.id).first()
            if inv_in_db:
                self.db.delete(inv_in_db)
            self.db.commit()


if __name__ == "__main__":
    unittest.main()
