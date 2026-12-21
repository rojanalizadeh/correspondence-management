from odoo import models, fields, api


class CorrespondenceRegistry(models.Model):
    _name = 'correspondence.registry'
    _description = 'Registry'

    name = fields.Char(string='Name')
    registry_book_ids = fields.One2many(comodel_name='correspondence.registry.book',
                                        inverse_name="registry_id",
                                        )


class CorrespondenceRegistryBook(models.Model):
    _name = 'correspondence.registry.book'
    _description = 'Registry Book'

    PATTERN_STREAM = {
        "per_type": [
            {"tag": "IN", "types": ["incoming"]},
            {"tag": "OUT", "types": ["outgoing"]},
            {"tag": "INT", "types": ["internal"]},
        ],
        "int_vs_in_out": [
            {"tag": "INT", "types": ["internal"]},
            {"tag": "EXT", "types": ["incoming", "outgoing"]},
        ]
    }
    registry_id = fields.Many2one(comodel_name="correspondence.registry",
                                  )
    name = fields.Char(string='Name')
    numbering_patterns = fields.Selection([
        ("per_type", "Incoming | Internal | Outgoing"),
        ("int_vs_in_out", "Internal | Incoming & Outgoing"),
    ], required=True, default='per_type')
    current_indicator_number = fields.Integer(string='Current Indicator Number')
    next_indicator_number = fields.Integer(string='Next Indicator Number')
    sequence_incoming_id = fields.Many2one('ir.sequence')
    sequence_internal_id = fields.Many2one('ir.sequence')
    sequence_outgoing_id = fields.Many2one('ir.sequence')

    def create_sequence(self):
        streams = self.PATTERN_STREAM[self.numbering_patterns]
        for stream in streams:
            sequence = self.env['ir.sequence'].create({
                'name': f"{self.name} {stream['tag']}",
                'prefix': f"{self.name}/{stream['tag']}/",
                'padding': 4,
                'number_next': 1,
                'number_increment': 1,
            })

            field_by_type = {
                'incoming': 'sequence_incoming_id',
                'internal': 'sequence_internal_id',
                'outgoing': 'sequence_outgoing_id',
            }
            for letter_type in stream['types']:
                field_name = field_by_type[letter_type]
                self.write({
                    field_name: sequence.id
                })

    def _get_sequence_for_letter(self, letter_type):
        self.ensure_one()
        field_by_type = {
            'incoming': 'sequence_incoming_id',
            'internal': 'sequence_internal_id',
            'outgoing': 'sequence_outgoing_id',
        }
        field_name = field_by_type[letter_type]
        return self[field_name]

    @api.model_create_multi
    def create(self, vals_list):
        books = super().create(vals_list)
        for book in books:
            book.create_sequence()
        return books
