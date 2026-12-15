# Part of l10n_ph_wht_certificate. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models

from . import atc_map


class AccountTax(models.Model):
    _inherit = 'account.tax'

    l10n_ph_wht_certificate_type = fields.Selection(
        selection=[('2307', "BIR 2307 (Creditable)"), ('2306', "BIR 2306 (Final)")],
        string="Withholding Certificate",
        compute='_compute_l10n_ph_wht_certificate_type',
        store=True,
        readonly=False,
        help="Certificate form on which this tax is reported. Defaulted from the ATC code; "
             "leave empty to exclude the tax from withholding certificates.",
    )
    l10n_ph_wht_section = fields.Selection(
        selection=[('ewt', "Expanded Withholding Tax"), ('business_tax', "Business Tax")],
        string="Certificate Section",
        compute='_compute_l10n_ph_wht_certificate_type',
        store=True,
        readonly=False,
        help="Part III table of the BIR 2307 in which the ATC is listed. Not used on the 2306.",
    )

    @api.depends('l10n_ph_atc')
    def _compute_l10n_ph_wht_certificate_type(self):
        """Default the certificate form and section from the ATC code."""
        for tax in self:
            tax.l10n_ph_wht_certificate_type, tax.l10n_ph_wht_section = atc_map.classify_atc(tax.l10n_ph_atc)
