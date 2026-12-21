from odoo import fields, models


class LetterCategory(models.Model):
    _name = 'correspondence.letter.category'
    _description = 'Letter Category'

    name = fields.Char(string='Name')
    letter_id = fields.Many2one(comodel_name='correspondence.letter', string='Letter')
