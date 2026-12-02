from odoo import fields, models


class ResPartner(models.Model):
    _inherit = 'res.partner'

    dispatch_area_id = fields.Many2one(
        'dispatch.incentive.rate', string='Delivery Area',
        compute='_compute_dispatch_area', compute_sudo=True,
        help='Delivery area (incentive location) worked out from this contact\'s '
             'province/city. Used to fill in the Delivery Area on dispatch receipts.')
    dispatch_region_id = fields.Many2one(
        'dispatch.region', string='Delivery Region',
        related='dispatch_area_id.region_id')

    def _compute_dispatch_area(self):
        Rate = self.env['dispatch.incentive.rate']
        maps = {}
        for partner in self:
            company = partner.company_id or self.env.company
            if company.id not in maps:
                maps[company.id] = Rate._build_match_map(company)
            partner.dispatch_area_id = Rate._match_partner(partner, maps[company.id])
