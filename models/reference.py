from odoo import api, fields, models, _
from odoo.exceptions import ValidationError
from markupsafe import Markup


class CorrespondenceReference(models.Model):
    _name = 'correspondence.reference'
    _description = 'Correspondence Reference'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    letter_id = fields.Many2one(comodel_name='correspondence.letter', string='Letter')
    sender_position_id = fields.Many2one(comodel_name='correspondence.position', string='Sent By')
    recipient_position_id = fields.Many2one(comodel_name='correspondence.position', string='Recipient')
    cc_recipient_id = fields.Many2one(comodel_name='res.users', string='CC Recipient')

    reason = fields.Selection([
        ('initial_reference', 'Initial Reference'),
        ('reference_for_signature', 'Reference for Signature'),
        ('reference_for_final_signature', 'Reference for Final Signature'),
        ('reference_correction', 'Reference for Letter Correction'),
        ('reference_to_register', 'Send Draft for Register'),
        ('reference_for_postscipt', 'Reference for Postscript'),
        ('reply_reference', 'Reply to Reference'),
        ('reply_first_reference', 'Reply First Reference'),
        ('notify_registered_signator', 'Notify Registered Letter to Signator'),
        ('notify_registered_responsible', 'Notify Registered Letter to Responsible'),
        ('view_incoming_fax', 'View Incoming Faxes'),
        ('for_action', 'For Action'),
        ('for_information', 'For Information'),
    ], required=True, default='for_action')
    priority = fields.Selection([
        ('normal', 'Normal'),
        ('immediate', 'Immediate'),
    ], required=True, default='normal')
    postscript = fields.Text(string='Postscript')
    response_deadline = fields.Date(string='Response Deadline')

    activity_id = fields.Many2one(
        comodel_name='mail.activity',
        string='To Do Activity',
        ondelete='set null',
        copy=False,
        readonly=True,
    )

    @api.constrains('recipient_position_id')
    def _check_recipient(self):
        for reference in self:
            if not reference.recipient_position_id and not reference.cc_recipient_id:
                raise ValidationError(_("No recipients are selected."))

    @api.model_create_multi
    def create(self, vals_list):
        references = super().create(vals_list)
        for ref in references:
            user = ref.recipient_position_id.user_id or ref.cc_recipient_id
            if user:
                ref._create_todo_activity()
        return references

    def _get_target_user(self):
        self.ensure_one()
        return self.recipient_position_id.user_id or self.cc_recipient_id

    def _create_todo_activity(self):
        self.ensure_one()
        user = self._get_target_user()
        if not user:
            return  # no position -> nobody to assign to
        self.sudo().activity_schedule(
            'mail.mail_activity_data_todo',
            date_deadline=self.response_deadline or None,
            note=(Markup("<p>%s</p>") % self.postscript) if self.postscript else False,
            user_id=user.id,
        )
        # move_to_folder
        # is_private
