# Part of l10n_ph_wht_certificate. See LICENSE file for full copyright and licensing details.

from odoo import _, api, fields, models
from odoo.exceptions import UserError


class L10nPhWhtCertificateWizard(models.TransientModel):
    _name = 'l10n_ph.wht.certificate.wizard'
    _description = "Generate Withholding Certificates for a Period"

    company_id = fields.Many2one(
        'res.company', string="Company", required=True, default=lambda self: self.env.company,
    )
    year = fields.Integer(required=True, default=lambda self: fields.Date.context_today(self).year)
    quarter = fields.Selection(
        selection=[('1', "Q1"), ('2', "Q2"), ('3', "Q3"), ('4', "Q4")],
        required=True,
        default=lambda self: self.env['l10n_ph.wht.certificate']._get_quarter_of(fields.Date.context_today(self)),
    )
    certificate_type = fields.Selection(
        selection=[('all', "BIR 2307 and 2306"), ('2307', "BIR 2307 only"), ('2306', "BIR 2306 only")],
        string="Certificates", required=True, default='all',
    )
    partner_ids = fields.Many2many(
        'res.partner', string="Vendors",
        help="Leave empty to generate certificates for every vendor of the period.",
    )

    @api.model
    def _get_period_moves_domain(self, company, date_from, date_to):
        """Domain of the posted vendor bills / credit notes of a period."""
        return [
            ('company_id', '=', company.id),
            ('move_type', 'in', ('in_invoice', 'in_refund')),
            ('state', '=', 'posted'),
            ('invoice_date', '>=', date_from),
            ('invoice_date', '<=', date_to),
        ]

    def action_generate(self):
        """Generate the certificates of the selected period and open them."""
        self.ensure_one()
        Certificate = self.env['l10n_ph.wht.certificate']
        if not 2000 <= self.year <= 2100:
            raise UserError(_("Please enter a valid year (between 2000 and 2100)."))
        date_from, date_to = Certificate._get_quarter_dates(self.year, self.quarter)
        domain = self._get_period_moves_domain(self.company_id, date_from, date_to)
        if self.partner_ids:
            domain.append(('commercial_partner_id', 'in', self.partner_ids.commercial_partner_id.ids))
        moves = self.env['account.move'].search(domain)
        if not moves:
            raise UserError(_("No posted vendor bill found for the selected period."))
        certificate_types = None if self.certificate_type == 'all' else [self.certificate_type]
        certificates = Certificate._generate_from_moves(moves, certificate_types)
        return certificates._get_open_action()
