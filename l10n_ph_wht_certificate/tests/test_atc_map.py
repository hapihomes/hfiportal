# Part of l10n_ph_wht_certificate. See LICENSE file for full copyright and licensing details.
from odoo.tests import TransactionCase, tagged

from odoo.addons.l10n_ph_wht_certificate.models.atc_map import classify_atc


@tagged('post_install', '-at_install')
class TestAtcClassification(TransactionCase):

    def test_classify_atc(self):
        self.assertEqual(classify_atc('WC516'), ('2307', 'ewt'))
        self.assertEqual(classify_atc('wi010'), ('2307', 'ewt'))
        self.assertEqual(classify_atc('WV012'), ('2307', 'business_tax'))
        self.assertEqual(classify_atc('WB080'), ('2307', 'business_tax'))
        self.assertEqual(classify_atc('WV010'), ('2306', 'ewt'))
        self.assertEqual(classify_atc('WC230'), ('2306', 'ewt'))
        self.assertEqual(classify_atc('WV080'), ('2306', 'ewt'))
        self.assertEqual(classify_atc('XYZ'), (False, False))
        self.assertEqual(classify_atc(False), (False, False))

    def test_certificate_numbering_and_period(self):
        partner = self.env['res.partner'].create({'name': 'Vendor X'})
        cert = self.env['l10n_ph.wht.certificate'].create({
            'partner_id': partner.id, 'year': 2026, 'quarter': '4',
        })
        self.assertEqual(cert.name, '2307/2026/Q4/0001')
        self.assertEqual(str(cert.date_from), '2026-10-01')
        self.assertEqual(str(cert.date_to), '2026-12-31')
        cert2 = self.env['l10n_ph.wht.certificate'].create({
            'partner_id': partner.id, 'year': 2026, 'quarter': '3',
        })
        self.assertEqual(cert2.name, '2307/2026/Q3/0001')
        self.assertEqual(str(cert2.date_to), '2026-09-30')
