from odoo import _, fields, models
from odoo.exceptions import UserError


class StockPicking(models.Model):
    _inherit = 'stock.picking'

    tr_number = fields.Char(
        string='TR #', copy=False, tracking=True,
        help='Transmittal/Delivery Receipt number, typed in manually. '
             'Required before the delivery order can be validated.')
    asr_number = fields.Char(string='ASR #', copy=False, tracking=True)
    si_number = fields.Char(string='SI #', copy=False, tracking=True)

    def button_validate(self):
        missing = self.filtered(
            lambda p: p.picking_type_code == 'outgoing' and not (p.tr_number or '').strip())
        if missing:
            raise UserError(_(
                'Please enter the TR # before validating: %s',
                ', '.join(missing.mapped('name'))))
        return super().button_validate()

    def action_create_dispatch(self):
        """Create one dispatch receipt from the selected delivery orders."""
        pickings = self.filtered(lambda p: p.picking_type_code == 'outgoing')
        if not pickings:
            raise UserError(_('Select at least one delivery order.'))
        dispatch = self.env['dispatch.receipt'].create({
            'line_ids': [(0, 0, {'picking_id': p.id}) for p in pickings],
        })
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'dispatch.receipt',
            'res_id': dispatch.id,
            'view_mode': 'form',
        }
