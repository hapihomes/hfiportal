# Part of l10n_ph_wht_certificate. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models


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

    @api.depends('l10n_ph_wht_certificate_ids')
    def _compute_l10n_ph_wht_certificate_count(self):
        """Count the certificates linked to each bill."""
        for move in self:
            move.l10n_ph_wht_certificate_count = len(move.l10n_ph_wht_certificate_ids)
