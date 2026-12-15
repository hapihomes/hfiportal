# Part of l10n_ph_wht_certificate. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models

WHT_MOVE_TYPES = ('in_invoice', 'in_refund')


class AccountMove(models.Model):
    _inherit = 'account.move'

    l10n_ph_wht_certificate_ids = fields.Many2many(
        comodel_name='l10n_ph.wht.certificate',
        relation='l10n_ph_wht_certificate_move_rel',
        column1='move_id',
        column2='certificate_id',
        string="Withholding Certificates",
        copy=False,
        readonly=True,
    )
    l10n_ph_wht_certificate_count = fields.Integer(
        string="Withholding Certificate Count",
        compute='_compute_l10n_ph_wht_certificate_count',
    )
    l10n_ph_has_wht = fields.Boolean(
        string="Has Withholding Taxes",
        compute='_compute_l10n_ph_has_wht',
        help="Technical field: at least one invoice line carries a tax reported on a BIR certificate.",
    )

    @api.depends('l10n_ph_wht_certificate_ids')
    def _compute_l10n_ph_wht_certificate_count(self):
        """Count the certificates linked to each bill."""
        for move in self:
            move.l10n_ph_wht_certificate_count = len(move.l10n_ph_wht_certificate_ids)

    @api.depends('line_ids.tax_ids.l10n_ph_wht_certificate_type')
    def _compute_l10n_ph_has_wht(self):
        """Flag bills that contain at least one certified withholding tax."""
        for move in self:
            product_lines = move.line_ids.filtered(lambda line: line.display_type == 'product')
            move.l10n_ph_has_wht = any(product_lines.tax_ids.mapped('l10n_ph_wht_certificate_type'))

    def _l10n_ph_wht_is_eligible(self):
        """Tell whether the bill can feed a certificate (posted vendor bill / credit note)."""
        self.ensure_one()
        return bool(
            self.move_type in WHT_MOVE_TYPES
            and self.state == 'posted'
            and self.invoice_date
        )

    def _l10n_ph_wht_get_tax_amounts(self):
        """Compute the income payment and tax withheld of each certified tax of the bill.

        Uses the standard tax-details API (not the deprecated
        ``_prepare_invoice_aggregated_taxes``) so that rounding matches the
        journal items. Amounts are in company currency and carry the document
        sign: negative on credit notes, so they reduce the certificate.

        :return: list of dicts ``{'tax': account.tax, 'base_amount': float, 'tax_withheld': float}``
        """
        self.ensure_one()
        AccountTax = self.env['account.tax']
        base_amls = self.line_ids.filtered(lambda line: line.display_type == 'product')
        base_lines = [self._prepare_product_base_line_for_taxes_computation(line) for line in base_amls]
        tax_amls = self.line_ids.filtered('tax_repartition_line_id')
        tax_lines = [self._prepare_tax_line_for_taxes_computation(line) for line in tax_amls]
        AccountTax._add_tax_details_in_base_lines(base_lines, self.company_id)
        AccountTax._round_base_lines_tax_details(base_lines, self.company_id, tax_lines=tax_lines)

        def grouping_function(base_line, tax_data):
            if tax_data and not tax_data.get('is_reverse_charge') and tax_data['tax'].l10n_ph_wht_certificate_type:
                return tax_data['tax']
            return None

        aggregated = AccountTax._aggregate_base_lines_tax_details(base_lines, grouping_function)
        values_per_tax = AccountTax._aggregate_base_lines_aggregated_values(aggregated)

        # Tax details are expressed in the natural document sign: credit notes are negated here.
        document_sign = -1.0 if self.move_type == 'in_refund' else 1.0
        results = []
        for tax, values in values_per_tax.items():
            if not tax:
                continue
            base_amount = values['base_amount']
            tax_sign = -1.0 if base_amount < 0.0 else 1.0
            results.append({
                'tax': tax,
                'base_amount': document_sign * base_amount,
                'tax_withheld': document_sign * tax_sign * abs(values['tax_amount']),
            })
        return results

    def action_l10n_ph_generate_wht_certificates(self):
        """Create or update the BIR 2307 / 2306 certificates of the selected bills.

        One certificate is produced per vendor, quarter and form type; it is
        rebuilt from all the posted bills of that vendor in the quarter.
        """
        certificates = self.env['l10n_ph.wht.certificate']._generate_from_moves(self)
        return certificates._get_open_action()
