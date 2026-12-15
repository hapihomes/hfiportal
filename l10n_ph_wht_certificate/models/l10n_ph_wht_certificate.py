# Part of l10n_ph_wht_certificate. See LICENSE file for full copyright and licensing details.

import calendar
from datetime import date

from odoo import Command, _, api, fields, models
from odoo.exceptions import UserError, ValidationError
from odoo.tools import html2plaintext

CERTIFICATE_TYPES = ('2307', '2306')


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

    @api.model
    def _get_quarter_dates(self, year, quarter):
        """Return the first and last day of a quarter.

        :param int year: calendar year
        :param str quarter: ``'1'`` to ``'4'``
        :rtype: tuple[date, date]
        """
        first_month = 3 * (int(quarter) - 1) + 1
        last_month = first_month + 2
        return (
            date(year, first_month, 1),
            date(year, last_month, calendar.monthrange(year, last_month)[1]),
        )

    @api.model
    def _get_quarter_of(self, day):
        """Return the quarter (``'1'``-``'4'``) containing a date."""
        return str((day.month - 1) // 3 + 1)

    @api.depends('year', 'quarter')
    def _compute_period_dates(self):
        """Compute the first and last day of the certificate quarter."""
        for cert in self:
            if cert.year and cert.quarter and 1 <= cert.year <= 9999:
                cert.date_from, cert.date_to = self._get_quarter_dates(cert.year, cert.quarter)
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
    # Generation
    # ------------------------------------------------------------------

    @api.model
    def _generate_from_moves(self, moves, certificate_types=None):
        """Create or update the certificates covering the given bills.

        Each distinct (company, vendor, year, quarter) found in the eligible
        bills yields one certificate per form type. The certificate is rebuilt
        from *all* posted bills of that vendor and quarter, so the operation
        is idempotent.

        :param moves: ``account.move`` recordset (non eligible bills are ignored)
        :param certificate_types: restrict to ``['2307']`` / ``['2306']``; default both
        :return: recordset of the created / updated certificates
        """
        eligible = moves.filtered(lambda move: move._l10n_ph_wht_is_eligible())
        if not eligible:
            raise UserError(_("Only posted vendor bills and vendor credit notes can be used to generate a withholding certificate."))
        periods = sorted(
            {
                (move.company_id, move.commercial_partner_id, move.invoice_date.year, self._get_quarter_of(move.invoice_date))
                for move in eligible
            },
            key=lambda period: (period[0].id, period[1].id, period[2], period[3]),
        )
        certificates = self.browse()
        for company, partner, year, quarter in periods:
            certificates |= self._generate_for_period(company, partner, year, quarter, certificate_types)
        if not certificates:
            raise UserError(_(
                "No withholding certificate could be generated: none of the bills carries a tax with an ATC code "
                "classified for a BIR 2307 / 2306 certificate (see the Philippines tab of the tax)."
            ))
        return certificates

    @api.model
    def _generate_for_period(self, company, partner, year, quarter, certificate_types=None):
        """Create or update the certificates of one vendor for one quarter.

        :return: recordset of the created / updated certificates
        """
        partner = partner.commercial_partner_id
        date_from, date_to = self._get_quarter_dates(year, quarter)
        moves = self.env['account.move'].search([
            ('company_id', '=', company.id),
            ('commercial_partner_id', '=', partner.id),
            ('move_type', 'in', ('in_invoice', 'in_refund')),
            ('state', '=', 'posted'),
            ('invoice_date', '>=', date_from),
            ('invoice_date', '<=', date_to),
        ])
        data = self._collect_period_data(moves, company)
        certificates = self.browse()
        for certificate_type in certificate_types or CERTIFICATE_TYPES:
            existing = self.search([
                ('company_id', '=', company.id),
                ('partner_id', '=', partner.id),
                ('certificate_type', '=', certificate_type),
                ('year', '=', year),
                ('quarter', '=', quarter),
                ('state', '!=', 'cancel'),
            ], limit=1)
            info = data.get(certificate_type)
            if not info and not existing:
                continue
            if existing.state == 'sent':
                raise UserError(_(
                    "Certificate %s has already been sent. Cancel it and reset it to draft before regenerating.",
                    existing.name,
                ))
            line_vals = list(info['lines'].values()) if info else []
            vals = {
                'line_ids': [Command.clear()] + [Command.create(line) for line in line_vals],
                'move_ids': [Command.set(sorted(info['move_ids']) if info else [])],
                'state': 'generated',
            }
            if existing:
                existing.write(vals)
            else:
                existing = self.create({
                    'company_id': company.id,
                    'partner_id': partner.id,
                    'certificate_type': certificate_type,
                    'year': year,
                    'quarter': quarter,
                    **vals,
                })
            certificates |= existing
        return certificates

    @api.model
    def _collect_period_data(self, moves, company):
        """Group the certified tax amounts of the bills by form, section and ATC.

        Income payments are split in the three months of the quarter using the
        bill ``invoice_date`` (same date as the standard l10n_ph export).

        :return: ``{certificate_type: {'lines': {(section, atc): vals}, 'move_ids': set}}``
        """
        data = {}
        for move in moves:
            month_field = f'amount_month_{(move.invoice_date.month - 1) % 3 + 1}'
            for entry in move._l10n_ph_wht_get_tax_amounts():
                tax = entry['tax']
                certificate_type = tax.l10n_ph_wht_certificate_type
                atc = (tax.l10n_ph_atc or '').strip().upper()
                if not certificate_type or not atc:
                    continue
                section = (tax.l10n_ph_wht_section or 'ewt') if certificate_type == '2307' else 'ewt'
                info = data.setdefault(certificate_type, {'lines': {}, 'move_ids': set()})
                vals = info['lines'].setdefault((section, atc), self._prepare_line_vals(tax, section, atc))
                vals[month_field] += entry['base_amount']
                vals['tax_withheld'] += entry['tax_withheld']
                info['move_ids'].add(move.id)
        rounding = company.currency_id.round
        for info in data.values():
            for vals in info['lines'].values():
                for key in ('amount_month_1', 'amount_month_2', 'amount_month_3', 'tax_withheld'):
                    vals[key] = rounding(vals[key])
        return data

    @api.model
    def _prepare_line_vals(self, tax, section, atc):
        """Initial values of a certificate line for a tax (rates are read from the tax)."""
        return {
            'section': section,
            'atc': atc,
            'nature_of_payment': html2plaintext(tax.description or '').strip() or tax.name,
            'tax_rate': abs(tax.amount),
            'amount_month_1': 0.0,
            'amount_month_2': 0.0,
            'amount_month_3': 0.0,
            'tax_withheld': 0.0,
        }

    # ------------------------------------------------------------------
    # Actions
    # ------------------------------------------------------------------

    def action_generate(self):
        """Rebuild the lines from the vendor bills of the certificate period."""
        for cert in self:
            commercial_partner = cert.partner_id.commercial_partner_id
            if cert.partner_id != commercial_partner:
                cert.partner_id = commercial_partner
            self._generate_for_period(
                cert.company_id, commercial_partner, cert.year, cert.quarter, [cert.certificate_type],
            )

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

    def _get_open_action(self):
        """Window action showing these certificates (form when there is only one)."""
        action = {
            'type': 'ir.actions.act_window',
            'name': _("Withholding Certificates"),
            'res_model': self._name,
        }
        if len(self) == 1:
            action.update({'view_mode': 'form', 'res_id': self.id})
        else:
            action.update({'view_mode': 'list,form', 'domain': [('id', 'in', self.ids)]})
        return action
