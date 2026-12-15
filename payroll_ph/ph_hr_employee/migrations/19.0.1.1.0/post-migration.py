from odoo import SUPERUSER_ID, api


def migrate(cr, version):
    """Copy the numbers kept in the Studio custom fields into the module fields."""
    env = api.Environment(cr, SUPERUSER_ID, {})
    env['hr.employee']._ph_import_studio_ids()
