from odoo import api, fields, models

from .dispatch_receipt_line import normalize_location

# Built-in aliases: normalized partner state/city -> normalized rate name.
# Customers' addresses rarely match the rate table wording exactly.
_NCR_CITIES = [
    'MANILA', 'QUEZON CITY', 'MAKATI', 'PASIG', 'TAGUIG', 'MANDALUYONG', 'MARIKINA',
    'PASAY', 'PARANAQUE', 'PARAÑAQUE', 'LAS PINAS', 'LAS PIÑAS', 'MUNTINLUPA',
    'CALOOCAN', 'MALABON', 'NAVOTAS', 'VALENZUELA', 'SAN JUAN', 'PATEROS',
    'NCR', 'NATIONAL CAPITAL REGION', 'METRO MANILA',
]
BUILTIN_ALIASES = {normalize_location(k): 'METRO MANILA' for k in _NCR_CITIES}
BUILTIN_ALIASES.update({
    'QUEZON': 'QUEZON PROV',
    'QUEZON PROVINCE': 'QUEZON PROV',
    'MOUNTAIN PROVINCE': 'MT PROVINCE',
    'COMPOSTELA VALLEY': 'DAVAO DE ORO',
    'NORTH COTABATO': 'COTABATO',
    'CAMARINES NORTE': 'CAMARINES NORTE',
    'MAGUINDANAO': 'MAGUINDANAO DEL NORTE',
})


class DispatchRegion(models.Model):
    _name = 'dispatch.region'
    _description = 'Dispatch Region'
    _order = 'sequence, id'

    name = fields.Char(required=True)
    sequence = fields.Integer(default=10)


class DispatchIncentiveRate(models.Model):
    _name = 'dispatch.incentive.rate'
    _description = 'Driver and Helper Incentive Rate'
    _order = 'region_id, sequence, id'

    sequence = fields.Integer(default=10)
    region_id = fields.Many2one('dispatch.region', string='Region')
    name = fields.Char(string='Location', required=True)
    company_id = fields.Many2one(
        'res.company', default=lambda self: self.env.company, required=True)
    currency_id = fields.Many2one(related='company_id.currency_id')
    driver_rate = fields.Monetary(string="Driver's Incentive Rate")
    helper_rate = fields.Monetary(string="Helper's Incentive Rate")
    rate_days = fields.Integer(string='Rate (Days)', default=1)
    rate_label = fields.Char(string='Rate', compute='_compute_rate_label')
    distance_km = fields.Float(
        string='Distance (km)',
        help='Distance from the warehouse. On trips with several areas, the area with the '
             'largest distance is treated as the farthest. Leave blank to fall back on the '
             'number of rate days and then the driver rate.')
    aliases = fields.Char(
        string='Also Matches',
        help='Comma-separated province/city names that should use this rate, '
             'e.g. "Quezon, Lucena City". Matched against the customer address.')
    active = fields.Boolean(default=True)

    def _farthest(self):
        """The farthest area of a set: largest distance, then longest rate
        (days), then highest driver rate, then highest helper rate."""
        if not self:
            return self.browse()
        return max(self, key=lambda r: (
            r.distance_km, r.rate_days, r.driver_rate, r.helper_rate,
            -(r._origin.id or 0)))  # r.id is a NewId in onchange; it can't be negated

    @api.model
    def _build_match_map(self, company):
        """normalized name/alias -> rate, for one company."""
        rates = self.search([('company_id', '=', company.id)])
        by_name = {}
        for rate in rates:
            key = normalize_location(rate.name)
            if key:
                by_name.setdefault(key, rate)
        match = dict(by_name)
        for alias, canonical in BUILTIN_ALIASES.items():
            if alias and canonical in by_name:
                match.setdefault(alias, by_name[canonical])
        for rate in rates:
            for alias in (rate.aliases or '').split(','):
                key = normalize_location(alias)
                if key:
                    match[key] = rate
        return match

    @api.model
    def _match_partner(self, partner, match_map):
        """Province first, then city."""
        for key in (normalize_location(partner.state_id.name),
                    normalize_location(partner.city)):
            if key and key in match_map:
                return match_map[key]
        return self.browse()

    @api.depends('rate_days')
    def _compute_rate_label(self):
        for rec in self:
            rec.rate_label = '%d DAY%s RATE' % (
                rec.rate_days, '' if rec.rate_days == 1 else 'S')


class DispatchIncentiveRule(models.Model):
    _name = 'dispatch.incentive.rule'
    _description = 'Incentive Guideline'
    _order = 'sequence, id'

    sequence = fields.Integer(default=10)
    name = fields.Char(string='Scenario', required=True)
    description = fields.Char(string='Guideline')
