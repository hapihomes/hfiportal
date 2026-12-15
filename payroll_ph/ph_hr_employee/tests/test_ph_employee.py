from datetime import date

from freezegun import freeze_time

from odoo.exceptions import ValidationError
from odoo.tests import TransactionCase, tagged

from odoo.addons.ph_hr_employee.models.hr_employee import PH_ID_FORMATS, format_ph_id


@tagged('post_install', '-at_install')
class TestPhEmployee(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company_ph = cls.env['res.company'].create({
            'name': 'PH Test Company', 'country_id': cls.env.ref('base.ph').id,
        })
        cls.company_us = cls.env['res.company'].create({
            'name': 'US Test Company', 'country_id': cls.env.ref('base.us').id,
        })

    def _create_employee(self, company, **vals):
        return self.env['hr.employee'].create({'name': 'Juan Dela Cruz', 'company_id': company.id, **vals})

    def test_format_helper(self):
        digit_counts, grouping = PH_ID_FORMATS['ph_tin']
        self.assertEqual(format_ph_id('123456789', digit_counts, grouping), '123-456-789')
        self.assertEqual(format_ph_id('123 456 789 001', digit_counts, grouping), '123-456-789-001')
        self.assertEqual(format_ph_id('12345', digit_counts, grouping), '12345')

    def test_numbers_are_formatted(self):
        employee = self._create_employee(
            self.company_ph,
            ph_tin='123456789001', ph_sss_no='1234567890',
            ph_philhealth_no='123456789012', ph_pagibig_no='123456789012',
        )
        self.assertEqual(employee.ph_tin, '123-456-789-001')
        self.assertEqual(employee.ph_sss_no, '12-3456789-0')
        self.assertEqual(employee.ph_philhealth_no, '12-345678901-2')
        self.assertEqual(employee.ph_pagibig_no, '1234-5678-9012')
        employee.write({'ph_tin': '987654321'})
        self.assertEqual(employee.ph_tin, '987-654-321')

    def test_invalid_numbers_rejected_for_ph_company(self):
        with self.assertRaises(ValidationError):
            self._create_employee(self.company_ph, ph_tin='12345')
        employee = self._create_employee(self.company_ph)
        with self.assertRaises(ValidationError):
            employee.write({'ph_pagibig_no': '123'})
        with self.assertRaises(ValidationError):
            employee.write({'ph_sss_no': '12345'})

    def test_other_countries_not_validated(self):
        employee = self._create_employee(self.company_us, ph_tin='12345', ph_sss_no='999-99-9999')
        self.assertEqual(employee.ph_tin, '12345')
        self.assertEqual(employee.ph_sss_no, '999-99-9999')

    def _ensure_studio_field(self, name):
        """Create a Studio-like custom Char field on hr.employee if it does not exist yet."""
        if not self.env['ir.model.fields'].search([('model', '=', 'hr.employee'), ('name', '=', name)]):
            self.env['ir.model.fields'].create({
                'name': name,
                'model_id': self.env['ir.model']._get_id('hr.employee'),
                'field_description': name,
                'ttype': 'char',
                'state': 'manual',
            })

    def test_import_from_studio_fields(self):
        for name in ('x_studio_tin_no', 'x_studio_sss_no'):
            self._ensure_studio_field(name)
        employee = self._create_employee(self.company_ph)
        employee.write({'x_studio_tin_no': '123456789', 'x_studio_sss_no': '1234567890'})
        bad = self._create_employee(self.company_ph, name='Bad Number')
        bad.write({'x_studio_tin_no': '12345'})
        kept = self._create_employee(self.company_ph, name='Already Set', ph_tin='111-111-111')
        kept.write({'x_studio_tin_no': '999999999'})

        self.env['hr.employee']._ph_import_studio_ids()

        self.assertEqual(employee.ph_tin, '123-456-789')
        self.assertEqual(employee.ph_sss_no, '12-3456789-0')
        self.assertEqual(bad.ph_tin, '12345')  # invalid length: copied as typed, no error
        self.assertEqual(kept.ph_tin, '111-111-111')  # existing module data is never overwritten
        self.env['hr.employee']._ph_import_studio_ids()  # idempotent
        self.assertEqual(employee.ph_tin, '123-456-789')

    def test_bir_name(self):
        employee = self._create_employee(
            self.company_ph, ph_first_name='Juan', ph_middle_name='Reyes', ph_last_name='Dela Cruz')
        self.assertEqual(employee._ph_get_bir_name(), 'DELA CRUZ, JUAN REYES')
        other = self._create_employee(self.company_ph, name='Maria Santos')
        self.assertEqual(other._ph_get_bir_name(), 'Maria Santos')

    @freeze_time('2026-06-15')
    def test_dependent_age(self):
        employee = self._create_employee(self.company_ph)
        dependent = self.env['ph.employee.dependent'].create({
            'employee_id': employee.id, 'name': 'Child A', 'birthdate': date(2020, 6, 16),
        })
        self.assertEqual(dependent.age, 5)
        dependent.birthdate = date(2020, 6, 15)
        self.assertEqual(dependent.age, 6)
        self.assertEqual(dependent.company_id, self.company_ph)
