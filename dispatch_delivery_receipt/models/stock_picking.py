from odoo import _, api, fields, models
from odoo.exceptions import UserError


class StockPicking(models.Model):
    _inherit = 'stock.picking'

    asr_number = fields.Char(string='ASR #', copy=False, tracking=True)
    si_number = fields.Char(
        string='SI #', copy=False, tracking=True,
        help='Manually encoded Sales Invoice number. Dispatch shows it as "SO# / SI#".')

    dispatch_line_ids = fields.One2many('dispatch.receipt.line', 'picking_id')
    dispatch_count = fields.Integer(
        string='Dispatches', compute='_compute_dispatch_count')

    @api.depends('dispatch_line_ids.dispatch_id.state')
    def _compute_dispatch_count(self):
        for picking in self:
            picking.dispatch_count = len(
                picking.dispatch_line_ids.dispatch_id.filtered(lambda d: d.state != 'cancel'))

    def action_view_dispatch(self):
        self.ensure_one()
        dispatches = self.dispatch_line_ids.dispatch_id.filtered(lambda d: d.state != 'cancel')
        action = {
            'type': 'ir.actions.act_window',
            'name': _('Dispatch Receipt'),
            'res_model': 'dispatch.receipt',
        }
        if len(dispatches) == 1:
            action.update(view_mode='form', res_id=dispatches.id)
        else:
            action.update(view_mode='list,form', domain=[('id', 'in', dispatches.ids)])
        return action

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
