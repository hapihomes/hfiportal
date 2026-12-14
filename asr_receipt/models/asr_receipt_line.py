from odoo import api, fields, models


class AsrReceiptLine(models.Model):
    _name = 'asr.receipt.line'
    _description = 'Outgoing Receipt Line'
    _order = 'sequence, id'

    ticket_id = fields.Many2one('helpdesk.ticket', required=True, ondelete='cascade', index=True)
    sequence = fields.Integer(default=10)
    qty = fields.Float('Qty', default=1.0)
    product_id = fields.Many2one('product.product', 'Item/s', domain=[('sale_ok', '=', True)])
    unit = fields.Char('Unit', compute='_compute_from_product', store=True, readonly=False)
    description = fields.Char('Description/s', compute='_compute_from_product', store=True, readonly=False)
    sku = fields.Char('SKU', compute='_compute_from_product', store=True, readonly=False)
    tr_si_no = fields.Char('TR/SI#')
    amount = fields.Float('Amount')
    logistics = fields.Char('Logistics')
    remarks = fields.Char('Remarks')

    @api.depends('product_id')
    def _compute_from_product(self):
        # Prefill from the chosen product; every value stays editable.
        for line in self:
            product = line.product_id
            if product:
                line.sku = product.default_code or ''
                line.unit = product.uom_id.name or ''
                line.description = product.description_sale or product.name or ''
