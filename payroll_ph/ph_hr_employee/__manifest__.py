{
    'name': 'Philippines - HRIS (Employee Data)',
    'version': '19.0.1.0.0',
    'category': 'Human Resources/Employees',
    'summary': 'Philippine employee data: TIN, SSS, PhilHealth, Pag-IBIG numbers, BIR name fields, '
               'tax status and dependents',
    'description': """
Philippines - HRIS
==================
Adds the Philippine data that payroll and BIR / SSS / PhilHealth / Pag-IBIG
reports need on the employee record (Community and Enterprise compatible,
depends on ``hr`` only):

* TIN, SSS (reuses the standard "SSN No" field), PhilHealth PIN and Pag-IBIG MID
  numbers, with automatic formatting and validation for Philippine companies.
* First / Middle / Last name fields in the format required by BIR reports.
* Tax status: Minimum Wage Earner and substituted filing flags.
* Dependents (201-file level).

The Philippines section only appears on employees of companies whose country
is the Philippines.
""",
    'author': 'HapiHomes',
    'license': 'LGPL-3',
    'depends': ['hr'],
    'data': [
        'security/security.xml',
        'security/ir.model.access.csv',
        'views/hr_employee_views.xml',
    ],
    'installable': True,
    'application': False,
}
