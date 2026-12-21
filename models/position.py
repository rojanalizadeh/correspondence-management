from odoo import fields, models, api, _
from odoo.exceptions import UserError


class LetterPosition(models.Model):
    _name = 'correspondence.position'
    _description = 'Letter Position'

    name = fields.Char(string='Name', required=True)
    user_id = fields.Many2one(comodel_name='res.users', string='Related User')
    parent_id = fields.Many2one(comodel_name='correspondence.position', string='Parent Position')
    child_ids = fields.One2many(comodel_name='correspondence.position', inverse_name='parent_id',
                                string='Child Positions')
    permission_ids = fields.Many2many(comodel_name='correspondence.position.permissions', string='Permissions')

    @api.depends('name', 'user_id.name')
    def _compute_display_name(self):
        for position in self:
            position_name = position.user_id.name if position.user_id else _('No position assigned')

            position.display_name = f"{position.name} : {position_name}"

    def get_current_position(self):
        position = self.env['correspondence.position'].search([('user_id', '=', self.env.uid)], limit=1)
        return position
    # ADD prevent position from being its own parent

    def write(self, vals):
        result = super().write(vals)
        if 'user_id' in vals:
            self._reassign_open_activities()
        return result
    def _reassign_open_activities(self):
        for position in self:
            holder = position.user_id
            if not holder:
                continue
            references = self.env[('correspondence.reference')].sudo().search(
                [('recipient_position_id','=',position.id)]
            )
            for activity in references.activity_ids:
                if activity.user_id != holder:
                    activity.user_id = holder