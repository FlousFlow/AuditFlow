from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class AuditAttachmentDeleteWizard(models.TransientModel):
    _name = "audit.attachment.delete.wizard"
    _description = "Delete Locked Audit Attachment Wizard"

    res_model = fields.Char(required=True)
    res_id = fields.Integer(required=True)
    attachment_id = fields.Many2one("ir.attachment", required=True, domain="[('audit_locked', '=', True)]")
    reason = fields.Text(required=True)

    @api.onchange("res_model", "res_id")
    def _onchange_attachment_id(self):
        if self.res_model and self.res_id:
            return {
                "domain": {
                    "attachment_id": [
                        ("res_model", "=", self.res_model),
                        ("res_id", "=", self.res_id),
                        ("audit_locked", "=", True),
                    ]
                }
            }
        return {}

    def action_delete_attachment(self):
        self.ensure_one()
        if not self.reason:
            raise ValidationError(_("A reason is required to delete locked attachments."))
        self.attachment_id.with_context(audit_delete_reason=self.reason).unlink()
        return {"type": "ir.actions.act_window_close"}
