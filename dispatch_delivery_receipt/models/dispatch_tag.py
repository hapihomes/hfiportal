from odoo import fields, models


class DispatchTag(models.Model):
    _name = 'dispatch.tag'
    _description = 'Dispatch Tag'
    _order = 'name'

    name = fields.Char(required=True, translate=True)
    color = fields.Integer(string='Color Index')
    active = fields.Boolean(default=True)
