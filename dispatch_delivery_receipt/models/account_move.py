from odoo import _, api, fields, models
from odoo.exceptions import UserError


class AccountMove(models.Model):
    _inherit = 'account.move'

    si_number = fields.Char(
        string='SI #', copy=False, tracking=True,
        help='Manually encoded Sales Invoice number. Shown on the dispatch receipt.')
    asr_number = fields.Char(string='ASR #', copy=False, tracking=True)
    dispatch_count = fields.Integer(
        string='Dispatches', compute='_compute_dispatch_count')

    def _dispatch_pickings(self):
        """Delivery orders of the sale orders of these customer invoices."""
        orders = self.invoice_line_ids.sale_line_ids.order_id
        return orders.picking_ids.filtered(
            lambda p: p.picking_type_code == 'outgoing'
            and p.state not in ('draft', 'cancel'))

    def _dispatches(self):
        lines = self.env['dispatch.receipt.line'].search(
            [('picking_id', 'in', self._dispatch_pickings().ids)])
        return lines.dispatch_id.filtered(lambda d: d.state != 'cancel')

    @api.depends('invoice_line_ids.sale_line_ids.order_id.picking_ids')
    def _compute_dispatch_count(self):
        for move in self:
            move.dispatch_count = (
                len(move._dispatches()) if move.move_type == 'out_invoice' else 0)

    def action_view_dispatch(self):
        self.ensure_one()
        dispatches = self._dispatches()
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
        """Create one dispatch receipt from the delivery orders of the selected
        customer invoices (invoice -> sale order -> outgoing delivery orders)."""
        invoices = self.filtered(
            lambda m: m.move_type == 'out_invoice' and m.state == 'posted')
        if not invoices:
            raise UserError(_('Select at least one posted customer invoice.'))
        pickings = invoices._dispatch_pickings()
        if not pickings:
            raise UserError(_(
                'No delivery order found for the selected invoices. '
                'The invoices must come from a sale order with a confirmed delivery.'))
        dispatch = self.env['dispatch.receipt'].create({
            'line_ids': [(0, 0, {'picking_id': p.id}) for p in pickings],
        })
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'dispatch.receipt',
            'res_id': dispatch.id,
            'view_mode': 'form',
        }
