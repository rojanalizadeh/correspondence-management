from odoo import fields, models, _, Command
from odoo.exceptions import UserError


class CorrespondenceReferenceWizard(models.TransientModel):
    _name = 'correspondence.reference.wizard'
    _description = 'Correspondence Reference Wizard'

    letter_id = fields.Many2one(comodel_name="correspondence.letter", string="Letter")
    sender_position_id = fields.Many2one(
        comodel_name="correspondence.position",
        default=lambda self: self.env['correspondence.position'].get_current_position(),
        string="Sender",
        readonly=True)
    recipient_position_id = fields.Many2many(
        comodel_name='correspondence.position',
        relation='correspondence_reference_recipient_rel',
        string='Recipients')

    cc_recipient_id = fields.Many2many(
        comodel_name='res.users',
        relation='correspondence_reference_cc_recipient_id',
        string='CC Recipients')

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
        ('for_information', 'For Information')],default='for_action')

    priority = fields.Selection([
        ('normal', 'Normal'),
        ('immediate', 'Immediate'),
    ],default='normal')
    response_deadline = fields.Date(string='Response Deadline')
    postscript = fields.Text(string='Postscript')


    # TO ADD LATER

    # attachment_ids
    # move_to_folder
    # is_private

    def action_confirm(self):
        self.ensure_one()
        for recipient in self.recipient_position_id:
            self.env['correspondence.reference'].create({
                 'letter_id': self.letter_id.id,
                 'sender_position_id': self.sender_position_id.id,
                 'recipient_position_id': recipient.id,
                 'reason': self.reason,
                 'priority': self.priority,
                 'postscript': self.postscript,
                 'response_deadline': self.response_deadline,
                 })
        for cc_recipient in self.cc_recipient_id:
            self.env['correspondence.reference'].create({
                'letter_id': self.letter_id.id,
                'sender_position_id': self.sender_position_id.id,
                'cc_recipient_id': cc_recipient.id,
                'reason': 'for_information',
                'priority': self.priority,
                'postscript': self.postscript,
                'response_deadline': self.response_deadline,
            })
        if not self.letter_id:
            raise UserError(_('Such letter does not exist.'))
        if not self.sender_position_id or self.sender_position_id.user_id != self.env.user:
            raise UserError(_("Invalid sender position"))
        return {'type': 'ir.actions.act_window_close'}
