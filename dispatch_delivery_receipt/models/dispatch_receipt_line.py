import re

from odoo import api, fields, models


def normalize_location(text):
    """Uppercase, strip punctuation and collapse whitespace so that
    'Dagupan City', 'dagupan  city.' and 'DAGUPAN CITY' all match."""
    if not text:
        return False
    text = re.sub(r'[^\w\s]', ' ', text, flags=re.UNICODE)
    return re.sub(r'\s+', ' ', text).strip().upper() or False


class DispatchReceiptLine(models.Model):
    _name = 'dispatch.receipt.line'
    _description = 'Dispatch Delivery Receipt Line'
    _order = 'sequence, id'

    dispatch_id = fields.Many2one(
        'dispatch.receipt', required=True, ondelete='cascade', index=True)
    sequence = fields.Integer(default=10)

    picking_id = fields.Many2one(
        'stock.picking', string='TR/DR#', required=True,
        domain="[('picking_type_code', '=', 'outgoing'), ('state', 'not in', ('draft', 'cancel'))]")
    tr_dr = fields.Char(
        string='TR#', compute='_compute_tr_dr', search='_search_tr_dr')

    # Stored mirrors of the dispatch header, used by the reporting views
    date = fields.Date(related='dispatch_id.date', string='Delivery Date', store=True)
    state = fields.Selection(related='dispatch_id.state', string='Status', store=True)
    driver_name = fields.Char(related='dispatch_id.driver_name', string='Driver', store=True)
    truck_plate = fields.Char(related='dispatch_id.truck_plate', string='Plate No.', store=True)
    company_id = fields.Many2one(related='dispatch_id.company_id', store=True)
    si_manual = fields.Char(
        string='SI#', compute='_compute_si_manual', store=True, readonly=False,
        help='Sales Invoice number. Defaults to the SI # encoded on the customer invoice; editable here.')
    so_ref = fields.Char(string='SO#', compute='_compute_so_ref')
    si_ref = fields.Char(
        string='SO# / SI#', compute='_compute_si_ref', store=True)
    asr_ref = fields.Char(
        string='ASR#', compute='_compute_asr_ref', store=True, readonly=False)
    partner_id = fields.Many2one(
        'res.partner', string='Customer',
        compute='_compute_partner_id', store=True, readonly=False)
    client_name = fields.Char(
        string='Client Name', compute='_compute_client_name', store=True, readonly=False)
    location = fields.Char(
        string='Location', compute='_compute_location', store=True, readonly=False)
    incentive_rate_id = fields.Many2one(
        'dispatch.incentive.rate', string='Incentive Area',
        compute='_compute_incentive_rate_id', store=True, readonly=False)
    tag_ids = fields.Many2many(
        'dispatch.tag', string='Company',
        help='Dispatch tags for this delivery. At least one is required before the dispatch is released.')
    remarks = fields.Char()

    @api.depends('partner_id.city', 'partner_id.state_id', 'dispatch_id.company_id')
    def _compute_incentive_rate_id(self):
        Rate = self.env['dispatch.incentive.rate']
        maps = {}
        for line in self:
            company = line.dispatch_id.company_id or self.env.company
            if company.id not in maps:
                maps[company.id] = Rate._build_match_map(company)
            line.incentive_rate_id = (
                Rate._match_partner(line.partner_id, maps[company.id])
                if line.partner_id else False)

    def action_open_dispatch(self):
        """Open the full dispatch receipt this transaction belongs to."""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'dispatch.receipt',
            'res_id': self.dispatch_id.id,
            'view_mode': 'form',
            'target': 'current',
        }

    def action_open_picking(self):
        """Open the delivery order of this transaction."""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'stock.picking',
            'res_id': self.picking_id.id,
            'view_mode': 'form',
            'target': 'current',
        }

    @api.depends('picking_id.sale_id')
    def _compute_tr_dr(self):
        """TR# = number(s) of the posted customer invoice(s) of the sale order.

        Not stored on purpose: invoices are usually posted after the dispatch
        is created, so it is read live and is never stale."""
        for line in self:
            invoices = line.picking_id.sale_id.invoice_ids.filtered(
                lambda m: m.move_type == 'out_invoice' and m.state == 'posted')
            line.tr_dr = ', '.join(sorted(n for n in invoices.mapped('name') if n)) or False

    def _search_tr_dr(self, operator, value):
        if operator in ('in', 'not in') or not isinstance(value, str):
            return [('id', '=', False)]
        moves = self.env['account.move'].search([
            ('move_type', '=', 'out_invoice'), ('state', '=', 'posted'),
            ('name', operator, value)])
        sales = moves.line_ids.sale_line_ids.order_id
        return [('picking_id.sale_id', 'in', sales.ids)]

    def _posted_invoices(self):
        """Posted customer invoices of the sale order of this line's delivery."""
        self.ensure_one()
        return self.picking_id.sale_id.invoice_ids.filtered(
            lambda m: m.move_type == 'out_invoice' and m.state == 'posted')

    @api.depends('picking_id.sale_id.invoice_ids.si_number',
                 'picking_id.sale_id.invoice_ids.state')
    def _compute_si_manual(self):
        for line in self:
            numbers = line._posted_invoices().mapped('si_number')
            line.si_manual = ', '.join(sorted({n for n in numbers if n})) or False

    @api.depends('picking_id.origin', 'picking_id.sale_id.name')
    def _compute_so_ref(self):
        for line in self:
            line.so_ref = line.picking_id.sale_id.name or line.picking_id.origin or False

    @api.depends('si_manual', 'picking_id.origin', 'picking_id.sale_id.name')
    def _compute_si_ref(self):
        """Display 'SO# / SI#': SO from the source document, SI from the invoice/typed."""
        for line in self:
            so = line.picking_id.sale_id.name or line.picking_id.origin
            parts = [p for p in (so, line.si_manual) if p]
            line.si_ref = ' / '.join(parts) or False

    @api.depends('picking_id.sale_id.invoice_ids.asr_number',
                 'picking_id.sale_id.invoice_ids.state')
    def _compute_asr_ref(self):
        for line in self:
            numbers = line._posted_invoices().mapped('asr_number')
            line.asr_ref = ', '.join(sorted({n for n in numbers if n})) or False

    @api.depends('picking_id.partner_id')
    def _compute_partner_id(self):
        for line in self:
            line.partner_id = line.picking_id.partner_id

    @api.depends('partner_id')
    def _compute_client_name(self):
        for line in self:
            partner = line.partner_id
            if not partner:
                line.client_name = False
                continue
            # Show the company name plus branch/contact, e.g.
            # "CSI WAREHOUSE CLUB INC - DAGUPAN"
            line.client_name = partner.display_name

    @api.depends('partner_id.city', 'partner_id.state_id')
    def _compute_location(self):
        for line in self:
            partner = line.partner_id
            line.location = normalize_location(
                partner.city or partner.state_id.name) if partner else False
