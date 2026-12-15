# Part of l10n_ph_wht_certificate. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models


class L10nPhWhtCertificateLine(models.Model):
    _name = 'l10n_ph.wht.certificate.line'
    _description = "Withholding Tax Certificate Line"
    _order = 'certificate_id, section, atc'

    _unique_atc = models.Constraint(
        'UNIQUE(certificate_id, section, atc)',
        "An ATC code can only appear once per certificate section.",
    )

    certificate_id = fields.Many2one(
        'l10n_ph.wht.certificate', required=True, ondelete='cascade', index=True,
    )
    company_id = fields.Many2one(related='certificate_id.company_id', store=True, index=True)
    currency_id = fields.Many2one(related='certificate_id.currency_id')
    section = fields.Selection(
        selection=[('ewt', "Expanded Withholding Tax"), ('business_tax', "Business Tax")],
        required=True, default='ewt',
        help="BIR 2307 Part III table. Ignored on the BIR 2306.",
    )
    atc = fields.Char(string="ATC", required=True)
    nature_of_payment = fields.Char(string="Nature of Income Payment")
    tax_rate = fields.Float(string="Rate (%)", digits=(16, 4), help="Informational: rate read from the tax.")
    amount_month_1 = fields.Monetary(string="1st Month", currency_field='currency_id')
    amount_month_2 = fields.Monetary(string="2nd Month", currency_field='currency_id')
    amount_month_3 = fields.Monetary(string="3rd Month", currency_field='currency_id')
    amount_total = fields.Monetary(
        string="Total", compute='_compute_amount_total', store=True, currency_field='currency_id',
    )
    tax_withheld = fields.Monetary(string="Tax Withheld", currency_field='currency_id')

    @api.depends('amount_month_1', 'amount_month_2', 'amount_month_3')
    def _compute_amount_total(self):
        """Total income payments over the three months of the quarter."""
        for line in self:
            line.amount_total = line.amount_month_1 + line.amount_month_2 + line.amount_month_3
