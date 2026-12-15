from . import models


def post_init_hook(env):
    """On a fresh install, pick up numbers already stored in Studio custom fields."""
    env['hr.employee']._ph_import_studio_ids()
