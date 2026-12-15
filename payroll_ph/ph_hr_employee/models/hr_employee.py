import re

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError

# field name -> (accepted digit counts, grouping used to format the number)
PH_ID_FORMATS = {
    'ph_tin': ((9, 12), (3, 3, 3, 3)),           # 123-456-789 or 123-456-789-001
    'ph_sss_no': ((10,), (2, 7, 1)),             # SSS: 12-3456789-0
    'ph_philhealth_no': ((12,), (2, 9, 1)),      # PhilHealth PIN: 12-345678901-2
    'ph_pagibig_no': ((12,), (4, 4, 4)),         # Pag-IBIG MID: 1234-5678-9012
}


# Studio custom field (previous storage) -> module field
PH_STUDIO_FIELDS = {
    'x_studio_tin_no': 'ph_tin',
    'x_studio_sss_no': 'ph_sss_no',
    'x_studio_phic_no': 'ph_philhealth_no',
    'x_studio_hdmf_no': 'ph_pagibig_no',
}


def format_ph_id(value, digit_counts, grouping):
    """Return ``value`` formatted with dashes, or unchanged if it has an unexpected length."""
    digits = re.sub(r'\D', '', value or '')
    if len(digits) not in digit_counts:
        return value
    parts = []
    position = 0
    for size in grouping:
        if position >= len(digits):
            break
        parts.append(digits[position:position + size])
        position += size
    return '-'.join(parts)


class HrEmployee(models.Model):
    _inherit = 'hr.employee'

    ph_first_name = fields.Char(string='First Name', groups='hr.group_hr_user')
    ph_middle_name = fields.Char(string='Middle Name', groups='hr.group_hr_user')
    ph_last_name = fields.Char(string='Last Name', groups='hr.group_hr_user')
    ph_sss_no = fields.Char(
        string='SSS No.', groups='hr.group_hr_user', tracking=True,
        help='10-digit Social Security System number.')
    ph_tin = fields.Char(
        string='TIN', groups='hr.group_hr_user', tracking=True,
        help='BIR Taxpayer Identification Number: 9 digits, or 12 with the branch code.')
    ph_philhealth_no = fields.Char(
        string='PhilHealth No. (PIN)', groups='hr.group_hr_user', tracking=True,
        help='12-digit PhilHealth Identification Number.')
    ph_pagibig_no = fields.Char(
        string='Pag-IBIG MID No.', groups='hr.group_hr_user', tracking=True,
        help='12-digit Pag-IBIG Membership ID.')
    ph_is_mwe = fields.Boolean(
        string='Minimum Wage Earner', groups='hr.group_hr_user', tracking=True,
        help='Minimum wage earners are exempt from withholding tax on their basic pay '
             '(and statutory holiday, overtime, night differential and hazard pay).')
    ph_substituted_filing = fields.Boolean(
        string='Substituted Filing', groups='hr.group_hr_user', default=True,
        help='The employer files the annual tax return on behalf of the employee '
             '(single employer for the whole year). Reported on BIR Form 2316.')
    ph_dependent_ids = fields.One2many(
        'ph.employee.dependent', 'employee_id', string='Dependents', groups='hr.group_hr_user')

    # ------------------------------------------------------------------
    # Formatting / validation of government numbers
    # ------------------------------------------------------------------

    @api.model
    def _ph_normalize_ids(self, vals):
        """Format the government numbers found in ``vals`` in place."""
        for field_name, (digit_counts, grouping) in PH_ID_FORMATS.items():
            if vals.get(field_name):
                vals[field_name] = format_ph_id(vals[field_name], digit_counts, grouping)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            self._ph_normalize_ids(vals)
        return super().create(vals_list)

    def write(self, vals):
        self._ph_normalize_ids(vals)
        return super().write(vals)

    @api.constrains('ph_tin', 'ph_sss_no', 'ph_philhealth_no', 'ph_pagibig_no')
    def _check_ph_government_ids(self):
        """Philippine companies: numbers must have the expected number of digits."""
        if self.env.context.get('ph_skip_id_validation'):
            return
        for employee in self.sudo():
            if employee.company_id.country_id.code != 'PH':
                continue
            for field_name, (digit_counts, _grouping) in PH_ID_FORMATS.items():
                value = employee[field_name]
                if value and len(re.sub(r'\D', '', value)) not in digit_counts:
                    raise ValidationError(_(
                        "%(field)s of %(employee)s must have %(digits)s digits.",
                        field=self.env['hr.employee'].fields_get([field_name], ['string'])[field_name]['string'],
                        employee=employee.name,
                        digits=_(' or ').join(str(count) for count in digit_counts),
                    ))

    # ------------------------------------------------------------------
    # Import of the numbers previously kept in Studio custom fields
    # ------------------------------------------------------------------

    @api.model
    def _ph_import_studio_ids(self):
        """Copy the government numbers from the Studio custom fields into the module fields.

        Only empty target fields are filled, so the import can be run again safely
        and never overwrites data entered in the module. Values are formatted when
        they have a valid length; invalid ones are copied as typed (validation is
        skipped for the import) and counted so they can be corrected afterwards.

        :return: ``{'employees': int, 'values': int, 'invalid': int, 'missing_fields': list}``
        """
        employees_model = self.sudo().with_context(active_test=False, ph_skip_id_validation=True)
        existing = set(self.env['ir.model.fields'].sudo().search([
            ('model', '=', 'hr.employee'),
            ('name', 'in', list(PH_STUDIO_FIELDS)),
        ]).mapped('name'))
        result = {
            'employees': 0, 'values': 0, 'invalid': 0,
            'missing_fields': sorted(set(PH_STUDIO_FIELDS) - existing),
        }
        touched = set()
        for source, target in PH_STUDIO_FIELDS.items():
            if source not in existing:
                continue
            digit_counts = PH_ID_FORMATS[target][0]
            for employee in employees_model.search([(source, '!=', False), (target, '=', False)]):
                value = str(employee[source]).strip()
                if not value:
                    continue
                employee.write({target: value})
                touched.add(employee.id)
                result['values'] += 1
                if len(re.sub(r'\D', '', employee[target] or '')) not in digit_counts:
                    result['invalid'] += 1
        result['employees'] = len(touched)
        return result

    @api.model
    def action_ph_import_studio_ids(self):
        """Server-action entry point: run the import and show a summary."""
        result = self._ph_import_studio_ids()
        message = _(
            "%(employees)s employee(s) updated, %(values)s number(s) copied, %(invalid)s with an unexpected "
            "length (copied as typed, please review).",
            employees=result['employees'], values=result['values'], invalid=result['invalid'],
        )
        if result['missing_fields']:
            message += ' ' + _("Studio fields not found: %s.", ', '.join(result['missing_fields']))
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {'title': _("Import from Studio fields"), 'message': message, 'sticky': True},
        }

    # ------------------------------------------------------------------
    # Helpers for payroll / reports
    # ------------------------------------------------------------------

    def _ph_get_bir_name(self):
        """Name in BIR format: ``LAST, FIRST MIDDLE`` (falls back to the employee name)."""
        self.ensure_one()
        if not (self.ph_last_name or self.ph_first_name):
            return self.name or ''
        given = ' '.join(part for part in (self.ph_first_name, self.ph_middle_name) if part)
        return ', '.join(part for part in (self.ph_last_name, given) if part).upper()
