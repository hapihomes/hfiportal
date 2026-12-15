# Part of l10n_ph_wht_certificate. See LICENSE file for full copyright and licensing details.
{
    'name': 'Philippines - BIR 2307 / 2306 Withholding Certificates',
    'version': '19.0.1.1.0',
    'category': 'Accounting/Localizations',
    'summary': 'Generate BIR Form 2307 and 2306 withholding tax certificates from vendor bills',
    'author': 'Joff Pascual',
    'license': 'LGPL-3',
    'depends': ['account', 'l10n_ph', 'mail'],
    'data': [
        'security/l10n_ph_wht_certificate_security.xml',
        'security/ir.model.access.csv',
        'views/account_tax_views.xml',
        'views/l10n_ph_wht_certificate_views.xml',
        'wizard/l10n_ph_wht_certificate_wizard_views.xml',
        'views/account_move_views.xml',
        'views/menus.xml',
    ],
    'installable': True,
    'application': False,
}
