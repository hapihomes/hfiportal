from odoo import _, models
from odoo.exceptions import UserError


class AccountMove(models.Model):
    _inherit = 'account.move'

    def action_create_dispatch(self):
        """Create one dispatch receipt from the delivery orders of the selected
        customer invoices (invoice -> sale order -> outgoing delivery orders)."""
        invoices = self.filtered(
            lambda m: m.move_type == 'out_invoice' and m.state == 'posted')
        if not invoices:
            raise UserError(_('Select at least one posted customer invoice.'))
        orders = invoices.invoice_line_ids.sale_line_ids.order_id
        pickings = orders.picking_ids.filtered(
            lambda p: p.picking_type_code == 'outgoing'
            and p.state not in ('draft', 'cancel'))
        if not pickings:
            raise UserError(_(
                'No delivery order found for the selected invoices. '
                'The invoices must come from a sale order with a confirmed delivery.'))
        return pickings.action_create_dispatch()
