from odoo import api, fields, models


class PhEmployeeDependent(models.Model):
    _name = 'ph.employee.dependent'
    _description = 'Employee Dependent'
    _order = 'employee_id, birthdate, id'

    employee_id = fields.Many2one('hr.employee', required=True, ondelete='cascade', index=True)
    company_id = fields.Many2one(related='employee_id.company_id', store=True, index=True)
    name = fields.Char(string='Full Name', required=True)
    relationship = fields.Selection(
        selection=[
            ('spouse', 'Spouse'),
            ('child', 'Child'),
            ('parent', 'Parent'),
            ('sibling', 'Sibling'),
            ('other', 'Other'),
        ],
        required=True, default='child',
    )
    birthdate = fields.Date()
    age = fields.Integer(compute='_compute_age')
    note = fields.Char()

    @api.depends('birthdate')
    def _compute_age(self):
        """Age in full years as of today."""
        today = fields.Date.context_today(self)
        for dependent in self:
            birthdate = dependent.birthdate
            if birthdate:
                dependent.age = today.year - birthdate.year - ((today.month, today.day) < (birthdate.month, birthdate.day))
            else:
                dependent.age = 0
