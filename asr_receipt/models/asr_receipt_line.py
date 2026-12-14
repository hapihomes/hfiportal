from odoo import fields, models


class AsrReceiptLine(models.Model):
    _name = 'asr.receipt.line'
    _description = 'Outgoing Receipt Line'
    _order = 'sequence, id'

    ticket_id = fields.Many2one('helpdesk.ticket', required=True, ondelete='cascade', index=True)
    sequence = fields.Integer(default=10)
    qty = fields.Float('Qty', default=1.0)
    unit = fields.Char('Unit')
    item = fields.Char('Item/s')
    description = fields.Char('Description/s')
    sku = fields.Char('SKU')
    tr_si_no = fields.Char('TR/SI#')
    amount = fields.Float('Amount')
    logistics = fields.Char('Logistics')
    remarks = fields.Char('Remarks')
