# Part of l10n_ph_wht_certificate. See LICENSE file for full copyright and licensing details.
from odoo import Command
from odoo.exceptions import UserError
from odoo.tests import tagged

from odoo.addons.l10n_ph.tests.common import TestPhCommon


@tagged('post_install_l10n', 'post_install', '-at_install')
class TestCertificateGeneration(TestPhCommon):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Certificate = cls.env['l10n_ph.wht.certificate']
        cls.tax_ewt = cls._create_wht_tax('Test EWT 10%', -10, 'WC516')
        cls.tax_ewt_2 = cls._create_wht_tax('Test EWT 2%', -2, 'WC158')
        cls.tax_final = cls._create_wht_tax('Test Final 5%', -5, 'WC230')

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    @classmethod
    def _create_wht_tax(cls, name, amount, atc):
        return cls.env['account.tax'].create({
            'name': name,
            'amount': amount,
            'amount_type': 'percent',
            'type_tax_use': 'purchase',
            'l10n_ph_atc': atc,
        })

    @classmethod
    def _create_bill(cls, invoice_date, lines, move_type='in_invoice', partner=None, post=True):
        """``lines`` is a list of ``(price_unit, tax)`` tuples."""
        bill = cls.env['account.move'].create({
            'move_type': move_type,
            'partner_id': (partner or cls.partner_a).id,
            'invoice_date': invoice_date,
            'invoice_line_ids': [
                Command.create({
                    'name': 'Test line',
                    'quantity': 1.0,
                    'price_unit': price,
                    'tax_ids': [Command.set(tax.ids)],
                })
                for price, tax in lines
            ],
        })
        if post:
            bill.action_post()
        return bill

    def _generate(self, moves):
        action = moves.action_l10n_ph_generate_wht_certificates()
        if action.get('res_id'):
            return self.Certificate.browse(action['res_id'])
        return self.Certificate.search(action['domain'])

    # ------------------------------------------------------------------
    # Tests
    # ------------------------------------------------------------------

    def test_generate_from_one_bill(self):
        bill = self._create_bill('2026-05-10', [(1000, self.tax_ewt)])
        cert = self._generate(bill)

        self.assertEqual(cert.state, 'generated')
        self.assertEqual(cert.certificate_type, '2307')
        self.assertEqual(cert.partner_id, self.partner_a)
        self.assertEqual((cert.year, cert.quarter), (2026, '2'))
        self.assertTrue(cert.name.startswith('2307/2026/Q2/'))
        self.assertEqual(len(cert.line_ids), 1)
        line = cert.line_ids
        self.assertEqual(line.atc, 'WC516')
        self.assertEqual(line.section, 'ewt')
        self.assertEqual((line.amount_month_1, line.amount_month_2, line.amount_month_3), (0.0, 1000.0, 0.0))
        self.assertEqual(line.amount_total, 1000.0)
        self.assertEqual(line.tax_withheld, 100.0)
        self.assertEqual(cert.total_tax_withheld, 100.0)
        self.assertEqual(cert.move_ids, bill)
        self.assertEqual(bill.l10n_ph_wht_certificate_ids, cert)

    def test_batch_across_quarter(self):
        bills = (
            self._create_bill('2026-04-01', [(1000, self.tax_ewt)])
            | self._create_bill('2026-05-31', [(2000, self.tax_ewt)])
            | self._create_bill('2026-06-30', [(3000, self.tax_ewt)])
            | self._create_bill('2026-06-15', [(4000, self.tax_ewt)], partner=self.partner_b)
            | self._create_bill('2026-07-01', [(5000, self.tax_ewt)])  # next quarter
        )
        self._generate(bills)

        cert_a_q2 = self.Certificate.search([('partner_id', '=', self.partner_a.id), ('quarter', '=', '2')])
        cert_a_q3 = self.Certificate.search([('partner_id', '=', self.partner_a.id), ('quarter', '=', '3')])
        cert_b_q2 = self.Certificate.search([('partner_id', '=', self.partner_b.id), ('quarter', '=', '2')])
        self.assertEqual(len(cert_a_q2), 1)
        self.assertEqual(len(cert_a_q3), 1)
        self.assertEqual(len(cert_b_q2), 1)

        line = cert_a_q2.line_ids
        self.assertEqual((line.amount_month_1, line.amount_month_2, line.amount_month_3), (1000.0, 2000.0, 3000.0))
        self.assertEqual(line.tax_withheld, 600.0)
        self.assertEqual(cert_b_q2.line_ids.amount_month_3, 4000.0)
        self.assertEqual(cert_a_q3.line_ids.amount_month_1, 5000.0)

    def test_credit_note_reduces_amounts(self):
        bill = self._create_bill('2026-05-05', [(1000, self.tax_ewt)])
        refund = self._create_bill('2026-05-20', [(400, self.tax_ewt)], move_type='in_refund')
        cert = self._generate(bill | refund)

        line = cert.line_ids
        self.assertEqual(line.amount_month_2, 600.0)
        self.assertEqual(line.amount_total, 600.0)
        self.assertEqual(line.tax_withheld, 60.0)
        self.assertEqual(cert.move_ids, bill | refund)

    def test_multi_atc_grouping(self):
        bill = self._create_bill('2026-04-10', [(1000, self.tax_ewt), (500, self.tax_ewt_2), (200, self.tax_ewt)])
        cert = self._generate(bill)

        lines = {line.atc: line for line in cert.line_ids}
        self.assertEqual(set(lines), {'WC516', 'WC158'})
        self.assertEqual(lines['WC516'].amount_month_1, 1200.0)
        self.assertEqual(lines['WC516'].tax_withheld, 120.0)
        self.assertEqual(lines['WC158'].amount_month_1, 500.0)
        self.assertEqual(lines['WC158'].tax_withheld, 10.0)
        self.assertEqual(cert.total_income_payment, 1700.0)
        self.assertEqual(cert.total_tax_withheld, 130.0)

    def test_final_tax_goes_to_2306(self):
        bill = self._create_bill('2026-04-10', [(1000, self.tax_ewt), (1000, self.tax_final)])
        certs = self._generate(bill)

        self.assertEqual(set(certs.mapped('certificate_type')), {'2307', '2306'})
        cert_2306 = certs.filtered(lambda c: c.certificate_type == '2306')
        self.assertEqual(cert_2306.line_ids.atc, 'WC230')
        self.assertEqual(cert_2306.line_ids.tax_withheld, 50.0)

    def test_draft_and_cancelled_bills_are_ignored(self):
        posted = self._create_bill('2026-04-10', [(1000, self.tax_ewt)])
        draft = self._create_bill('2026-04-11', [(7000, self.tax_ewt)], post=False)
        cancelled = self._create_bill('2026-04-12', [(9000, self.tax_ewt)])
        cancelled.button_cancel()
        cert = self._generate(posted | draft | cancelled)

        self.assertEqual(cert.line_ids.amount_total, 1000.0)
        self.assertEqual(cert.move_ids, posted)
        with self.assertRaises(UserError):
            draft.action_l10n_ph_generate_wht_certificates()

    def test_bill_without_certified_tax(self):
        bill = self._create_bill('2026-04-10', [(1000, self.env['account.tax'])])
        with self.assertRaises(UserError):
            bill.action_l10n_ph_generate_wht_certificates()

    def test_regenerate_is_idempotent(self):
        first = self._create_bill('2026-04-10', [(1000, self.tax_ewt)])
        cert = self._generate(first)
        second = self._create_bill('2026-06-10', [(500, self.tax_ewt)])
        cert_again = self._generate(second)

        self.assertEqual(cert, cert_again)
        self.assertEqual(self.Certificate.search_count([('partner_id', '=', self.partner_a.id)]), 1)
        self.assertEqual(cert.line_ids.amount_total, 1500.0)
        self.assertEqual(cert.move_ids, first | second)

        cert.action_generate()
        self.assertEqual(cert.line_ids.amount_total, 1500.0)

    def test_sent_certificate_is_not_regenerated(self):
        bill = self._create_bill('2026-04-10', [(1000, self.tax_ewt)])
        cert = self._generate(bill)
        cert.state = 'sent'
        with self.assertRaises(UserError):
            bill.action_l10n_ph_generate_wht_certificates()

    def test_cancelled_certificate_is_replaced(self):
        bill = self._create_bill('2026-04-10', [(1000, self.tax_ewt)])
        cert = self._generate(bill)
        cert.action_cancel()
        new_cert = self._generate(bill)

        self.assertNotEqual(cert, new_cert)
        self.assertEqual(new_cert.state, 'generated')

    def test_period_wizard(self):
        self._create_bill('2026-04-10', [(1000, self.tax_ewt), (1000, self.tax_final)])
        self._create_bill('2026-05-10', [(2000, self.tax_ewt)], partner=self.partner_b)
        wizard = self.env['l10n_ph.wht.certificate.wizard'].create({
            'company_id': self.company_data['company'].id,
            'year': 2026,
            'quarter': '2',
            'certificate_type': '2307',
        })
        action = wizard.action_generate()
        certs = self.Certificate.search(action['domain'])
        self.assertEqual(len(certs), 2)
        self.assertEqual(set(certs.mapped('certificate_type')), {'2307'})

        wizard.write({'certificate_type': 'all', 'partner_ids': [Command.set(self.partner_a.ids)]})
        action = wizard.action_generate()
        certs = self.Certificate.browse(action['res_id']) if action.get('res_id') else self.Certificate.search(action['domain'])
        self.assertEqual(set(certs.mapped('partner_id')), {self.partner_a})
        self.assertEqual(set(certs.mapped('certificate_type')), {'2307', '2306'})

        wizard.write({'quarter': '1', 'partner_ids': [Command.clear()]})
        with self.assertRaises(UserError):
            wizard.action_generate()
