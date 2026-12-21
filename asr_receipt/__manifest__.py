{
    'name': 'Helpdesk Outgoing Receipt (ASR)',
    'version': '19.0.1.0.0',
    'category': 'Services/Helpdesk',
    'summary': 'Outgoing Slip / Return to Client form printed from a Helpdesk ticket (2 copies on US Letter)',
    # ASSUMPTION: technical name of the custom Helpdesk module. Change if different.
    'depends': ['helpdesk', 'product'],
    'data': [
        'security/ir.model.access.csv',
        'data/sequence.xml',
        'report/outgoing_receipt_report.xml',
        'views/helpdesk_ticket_views.xml',
    ],
    'license': 'LGPL-3',
    'application': False,
    'installable': True,
}
