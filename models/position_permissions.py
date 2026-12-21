from odoo import fields, models


class CorrespondencePermissions(models.Model):
    _name = 'correspondence.position.permissions'
    _description = 'Correspondence Position Permissions'

    name = fields.Char(string='Name',required=True)
    code = fields.Char(string='Code',required=True)
    sequence = fields.Integer(string='Sequence')
