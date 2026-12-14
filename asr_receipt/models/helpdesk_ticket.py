from odoo import _, fields, models
from odoo.exceptions import UserError

# ASSUMPTIONS about the base Helpdesk module -- adjust to the real field names.
SERIES_FIELD = 'ticket_ref'  # helpdesk series number printed as ASR#
ADDRESS_FIELD = 'partner_id'  # customer; address is taken from its contact_address


class HelpdeskTicket(models.Model):
    _inherit = 'helpdesk.ticket'

    asr_line_ids = fields.One2many('asr.receipt.line', 'ticket_id', string='Outgoing Items', copy=False)
    asr_slip_no = fields.Char('Outgoing Slip No.', readonly=True, copy=False)
    asr_printed = fields.Boolean('Outgoing Receipt Printed', readonly=True, copy=False)
    asr_print_count = fields.Integer(readonly=True, copy=False)
    asr_printed_date = fields.Datetime('Receipt Printed On', readonly=True, copy=False)
    asr_printed_by = fields.Many2one('res.users', 'Receipt Printed By', readonly=True, copy=False)

    def action_print_outgoing_receipt(self):
        self.ensure_one()
        if not self.asr_line_ids:
            raise UserError(_('Add at least one line to the Outgoing Receipt table before printing.'))
        vals = {
            'asr_printed': True,
            'asr_print_count': self.asr_print_count + 1,
            'asr_printed_date': fields.Datetime.now(),
            'asr_printed_by': self.env.user.id,
        }
        if not self.asr_slip_no:
            vals['asr_slip_no'] = self.env['ir.sequence'].next_by_code('asr.outgoing.slip')
        self.write(vals)
        return self.env.ref('asr_receipt.action_report_outgoing_receipt').report_action(self)

    def _asr_series(self):
        self.ensure_one()
        return self[SERIES_FIELD] or ''

    def _asr_customer(self):
        self.ensure_one()
        return self[ADDRESS_FIELD]
