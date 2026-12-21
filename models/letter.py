from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError


class CorrespondenceLetter(models.Model):
    _name = 'correspondence.letter'
    _description = 'Correspondence Letter'
    _rec_name = "serial_number"
    _inherit = ['mail.thread', 'mail.activity.mixin']

    serial_number = fields.Char(string='Serial Number',copy=False,readonly=True)
    letter_category = fields.Many2one(comodel_name="correspondence.letter.category", string='Letter Category')
    letter_type = fields.Selection([
        ('incoming', 'Incoming'),
        ('internal', 'Internal'),
        ('outgoing', 'Outgoing'),
    ], default='internal', required=True)
    creator_position = fields.Many2one(
        comodel_name='correspondence.position',
        compute='_compute_creator_position',
        string='Creator Position', store=True)
    priority = fields.Selection([
        ('normal', 'Normal'),
        ('immediate', 'Immediate'),
    ], default='normal')
    confidentiality = fields.Selection([
        ('normal', 'Normal'),
        ('confidential', 'Confidential'),
        ('Highly Confidential', 'Highly Confidential'),
    ], default='normal')
    reference_ids = fields.One2many(comodel_name='correspondence.reference', inverse_name="letter_id",
                                    string="References")
    state = fields.Selection([
        ('registrable', 'To Register'),
        ('draft', 'Draft'),
        ('referenced', 'Referenced'),
        ('initially_referenced', 'Initial Reference'),
        ('with_first_signatory', 'With First Signatory'),
        ('with_second_signatory', 'With Second Signatory'),
        ('to_register', 'With Registrar'),
        ('registered', 'Registered'),
    ], default='registrable', string='State', required=True, tracking=True)

    related_person = fields.Many2one(comodel_name='res.users', string='Related Person')
    attachment_ids = fields.Many2many(comodel_name='ir.attachment', string='Attachments')

    ########### Registry ###########

    registry_id = fields.Many2one(
        comodel_name='correspondence.registry',
        string='Registry ID', required=True)
    registry_book_id = fields.Many2one(
        comodel_name='correspondence.registry.book',
        string='Registry Book', required=True)
    registry_number = fields.Char(string='Registry Number')
    available_registry_number = fields.Char(string='Available Registry Number',
                                            compute='_compute_available_registry_number')
    registrar = fields.Many2one(comodel_name='correspondence.position',
                                string='Registrar',
                                readonly=True)
    draft_registrar = fields.Many2one(comodel_name='correspondence.position', string="Registrar")

    ########### Recipients ###########

    recipient_partner_id = fields.Many2many(
        comodel_name='res.partner',
        relation='correspondence_recipient_users',
        string='Recipients', )
    recipient_position_id = fields.Many2many(
        comodel_name='correspondence.position',
        relation='correspondence_recipient_positions',
        string='Recipient Positions', )
    internal_cc_recipient_id = fields.Many2many(
        comodel_name='res.users',
        relation='correspondence_internal_cc_recipients',
        string='Internal CC Recipients')
    # internal cc recipients named on the incoming letter (NOT reference recipients) - Internal in the user company's perspective
    external_cc_recipient_id = fields.Many2many(
        comodel_name='res.partner',
        relation='correspondence_external_cc_recipients',
        string='External CC Recipients')
    # external cc recipients named on the incoming letter (NOT reference recipients) - External in the user company's perspective
    summary = fields.Text(string='Summary')
    notes = fields.Text(string='Notes')

    # incoming letter fields
    external_sender_id = fields.Many2one(comodel_name='res.partner', string='Sender')
    incoming_letter_number = fields.Char(string='Letter Number')
    incoming_letter_date = fields.Datetime(string='Letter Date')
    incoming_letter_recipients = fields.Many2one(comodel_name='res.partner', string='Recipients')


    # internal and outgoing fields
    first_signatory = fields.Many2one(comodel_name='correspondence.position', string='Sender (Signator)')
    second_signatory = fields.Many2one(comodel_name='correspondence.position', string='Final Signator')

    @api.model_create_multi
    def create(self, vals_list):
        default_letter_type = self.default_get(['letter_type']).get('letter_type')
        action_default_state = self.env.context.get('default_state')
        for vals in vals_list:
            letter_type = vals.get('letter_type') or default_letter_type
            if letter_type and not vals.get('letter_type'):
                vals[('letter_type')] = letter_type #put the lett_type into vals
            if not vals.get('state'):
                if action_default_state:
                    vals['state'] = action_default_state
                elif letter_type == 'incoming':
                    vals['state'] = 'registrable'
                else:
                    vals['state'] = 'draft'
            if not vals.get('serial_number'):
                vals['serial_number'] = (
                        self.env['ir.sequence'].next_by_code('correspondence.letter.reference') or '/')
        return super().create(vals_list)

    @api.depends('registry_book_id', 'letter_type')
    def _compute_available_registry_number(self):
        for letter in self:
            letter.available_registry_number = False
            if not letter.registry_book_id or not letter.letter_type:
                continue
            sequence = letter.registry_book_id._get_sequence_for_letter(
                letter.letter_type)  # the return is like ir.sequnece(7)
            if sequence:  # if the letter type is chosen
                letter.available_registry_number = sequence.get_next_char(sequence.number_next_actual)

    @api.depends('create_uid')
    def _compute_creator_position(self):
        for letter in self:
            letter.creator_position = self.env['correspondence.position'].search(
                [('user_id', '=', letter.create_uid.id)],
                limit=1)  ##### IMPLEMENT MULTIPLE POSITIONS LATER !!!!!!!!!!!!!!!

    def _create_reference(self, recipient_position, reason, postscript=None):
        self.ensure_one()
        self.env['correspondence.reference'].create({
            'letter_id': self.id,
            'recipient_position_id': recipient_position.id,
            'priority': self.priority,
            'sender_position_id': self.env['correspondence.position'].get_current_position().id,
            'reason': reason,
            'postscript': postscript or False, })

    def open_action_forward_wizard(self):
        self.ensure_one()
        if self.state != 'registered':
            raise UserError(_("Only registered letters can be forwarded."))
        return {
            'type': 'ir.actions.act_window',
            'name': 'Forward Letter',
            'res_model': 'correspondence.reference.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_letter_id': self.id}
        }

    def action_register(self):
        self.ensure_one()
        if self.state not in ('registrable', 'to_register'):
            raise UserError(_("Letter is not registrable Current state: %s") % self.state)
        sequence = self.registry_book_id._get_sequence_for_letter(self['letter_type'])
        if not sequence:
            raise UserError(_("No sequence is configured for this letter"))
        registrar_position=self.env['correspondence.position'].get_current_position()
        if not registrar_position:
            raise UserError(_("You don't have an assigned registrar position."))
        self.registry_number = sequence._next()
        self.state = 'registered'
        self.registrar =registrar_position.id
        self.message_post(body=_("Registered as %s") % self.registry_number)

    ############################################## FLOW ###################################################

    def action_initial_reference(self):
        self.ensure_one()
        if self.state != 'draft':
            raise UserError(_("Only draft letters can be referenced."))
        if not self.first_signatory:
            raise ValidationError(_('First signatory is required'))

        self.state = 'initially_referenced'
        self.message_post(body=_("Initial referenced to: %s") % self.first_signatory.name)
        self._create_reference(self.first_signatory, 'initial_reference')

    def action_reference(self):
        self.ensure_one()
        if self.state != 'initially_referenced':
            raise UserError(_("Letter is not initially referenced."))
        if not self.recipient_position_id:
            raise ValidationError(_("No recipient position is configured for this letter."))
        for position in self.recipient_position_id:
            self._create_reference(position, 'for_action')

    def action_send_to_first_signatory(self):
        self.ensure_one()
        if self.state != "initially_referenced":
            raise UserError(_("The letter must be initially referenced first."))

        if not self.first_signatory:
            raise ValidationError(_('First signatory is required'))

        self.state = 'with_first_signatory'
        self.message_post(body=_("Sent to first signatory: %s") % self.first_signatory.name)
        self._create_reference(self.first_signatory, 'reference_for_signature')

    def action_send_to_second_signatory(self):
        self.ensure_one()
        if self.state != "with_first_signatory":
            raise UserError(_("First Signature is not done yet."))

        if not self.second_signatory:
            raise ValidationError(_('Second signatory is required'))

        self.state = 'with_second_signatory'
        self.message_post(body=_("Sent to second signatory: %s") % self.second_signatory.name)
        self._create_reference(self.second_signatory, 'reference_for_final_signature')

    def action_send_to_register(self):
        self.ensure_one()
        if self.state not in ("with_second_signatory", "with_first_signatory"):
            raise UserError(_("The letter must be approved by signatures first."))

        if not self.draft_registrar:
            raise ValidationError(_('Registrar is required'))
        self.message_post(body=_("Sent to registrar: %s") % self.draft_registrar.name)
        self.state = 'to_register'
        self._create_reference(self.draft_registrar, 'reference_to_register')


'''
    ADD
    
    def action_return_to_first_signatory():

'''
