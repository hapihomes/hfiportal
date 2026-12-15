# Part of l10n_ph_wht_certificate. See LICENSE file for full copyright and licensing details.

import calendar
from datetime import date

from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError


class L10nPhWhtCertificate(models.Model):
    _name = 'l10n_ph.wht.certificate'
    _description = "Philippine Withholding Tax Certificate (BIR 2307 / 2306)"
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _check_company_auto = True
    _order = 'year desc, quarter desc, id desc'

    _unique_name = models.Constraint(
        'UNIQUE(name, company_id)',
        "The certificate number must be unique per company.",
    )
    _unique_period = models.UniqueIndex(
        "(company_id, partner_id, certificate_type, year, quarter) WHERE state != 'cancel'",
    )

    name = fields.Char(string="Number", default='/', copy=False, readonly=True, index='trigram')
    certificate_type = fields.Selection(
        selection=[('2307', "BIR 2307 - Creditable"), ('2306', "BIR 2306 - Final")],
        string="Type", required=True, default='2307', tracking=True, index=True,
    )
    company_id = fields.Many2one(
        'res.company', string="Payor", required=True, index=True, default=lambda self: self.env.company,
    )
    currency_id = fields.Many2one(related='company_id.currency_id')
    partner_id = fields.Many2one(
        'res.partner', string="Payee", required=True, index=True, tracking=True, check_company=True,
    )
    year = fields.Integer(required=True, default=lambda self: fields.Date.context_today(self).year, tracking=True)
    quarter = fields.Selection(
        selection=[('1', "Q1"), ('2', "Q2"), ('3', "Q3"), ('4', "Q4")],
        required=True, default='1', tracking=True,
    )
    date_from = fields.Date(compute='_compute_period_dates', store=True, string="From")
    date_to = fields.Date(compute='_compute_period_dates', store=True, string="To")
    state = fields.Selection(
        selection=[('draft', "Draft"), ('generated', "Generated"), ('sent', "Sent"), ('cancel', "Cancelled")],
        default='draft', required=True, copy=False, tracking=True, index=True,
    )
    move_ids = fields.Many2many(
        comodel_name='account.move',
        relation='l10n_ph_wht_certificate_move_rel',
        column1='certificate_id',
        column2='move_id',
        string="Source Bills",
        domain="[('move_type', 'in', ('in_invoice', 'in_refund'))]",
        check_company=True,
    )
    move_count = fields.Integer(compute='_compute_move_count')
    line_ids = fields.One2many('l10n_ph.wht.certificate.line', 'certificate_id', string="Lines", copy=True)
    total_income_payment = fields.Monetary(
        compute='_compute_totals', store=True, currency_field='currency_id',
    )
    total_tax_withheld = fields.Monetary(
        compute='_compute_totals', store=True, currency_field='currency_id',
    )

    # Form-only data that the BIR forms ask for but Odoo does not hold.
    payee_icr_no = fields.Char(string="ICR No. (alien payee)", help="BIR 2306 box 5A.")
    substituted_filing = fields.Boolean(
        string="Substituted Filing",
        help="Print the VAT/Percentage Tax substituted-filing declaration block on the BIR 2306.",
    )
    date_signed_payor = fields.Date(string="Date Signed (Payor)")
    date_signed_payee = fields.Date(string="Date Signed (Payee)")

    # ------------------------------------------------------------------
    # Compute / constraints
    # ------------------------------------------------------------------

    @api.depends('year', 'quarter')
    def _compute_period_dates(self):
        """Compute the first and last day of the certificate quarter."""
        for cert in self:
            if cert.year and cert.quarter:
                first_month = 3 * (int(cert.quarter) - 1) + 1
                last_month = first_month + 2
                cert.date_from = date(cert.year, first_month, 1)
                cert.date_to = date(cert.year, last_month, calendar.monthrange(cert.year, last_month)[1])
            else:
                cert.date_from = cert.date_to = False

    @api.depends('line_ids.amount_total', 'line_ids.tax_withheld')
    def _compute_totals(self):
        """Sum payments and withheld tax over the lines."""
        for cert in self:
            cert.total_income_payment = sum(cert.line_ids.mapped('amount_total'))
            cert.total_tax_withheld = sum(cert.line_ids.mapped('tax_withheld'))

    @api.depends('move_ids')
    def _compute_move_count(self):
        for cert in self:
            cert.move_count = len(cert.move_ids)

    @api.constrains('year')
    def _check_year(self):
        for cert in self:
            if not 2000 <= cert.year <= 2100:
                raise ValidationError(_("Please enter a valid year (between 2000 and 2100)."))

    # ------------------------------------------------------------------
    # Numbering
    # ------------------------------------------------------------------

    @api.model
    def _get_next_name(self, certificate_type, year, quarter, company):
        """Return the next number, e.g. ``2307/2026/Q4/0001``.

        One ``ir.sequence`` per company, form, year and quarter is created on
        demand so numbering restarts every quarter.
        """
        code = f'l10n_ph.wht.certificate.{certificate_type}.{year}.Q{quarter}'
        Sequence = self.env['ir.sequence'].sudo()
        sequence = Sequence.search([('code', '=', code), ('company_id', '=', company.id)], limit=1)
        if not sequence:
            sequence = Sequence.create({
                'name': f"BIR {certificate_type} {year} Q{quarter} ({company.name})",
                'code': code,
                'prefix': f'{certificate_type}/{year}/Q{quarter}/',
                'padding': 4,
                'company_id': company.id,
            })
        return sequence._next()

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', '/') == '/':
                company = self.env['res.company'].browse(vals.get('company_id') or self.env.company.id)
                vals['name'] = self._get_next_name(
                    vals.get('certificate_type', '2307'),
                    vals.get('year') or fields.Date.context_today(self).year,
                    vals.get('quarter', '1'),
                    company,
                )
        return super().create(vals_list)

    # ------------------------------------------------------------------
    # Actions
    # ------------------------------------------------------------------

    def action_cancel(self):
        """Cancel the certificate."""
        self.write({'state': 'cancel'})

    def action_draft(self):
        """Put a cancelled certificate back to draft."""
        if self.filtered(lambda c: c.state != 'cancel'):
            raise UserError(_("Only cancelled certificates can be reset to draft."))
        self.write({'state': 'draft'})

    def action_open_moves(self):
        """Open the source vendor bills."""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _("Source Bills"),
            'res_model': 'account.move',
            'view_mode': 'list,form',
            'domain': [('id', 'in', self.move_ids.ids)],
        }
