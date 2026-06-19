from odoo import _, fields, models
from odoo.exceptions import ValidationError


class AuditExceptionActionWizard(models.TransientModel):
    _name = "audit.exception.action.wizard"
    _description = "Audit Exception Action Wizard"

    res_model = fields.Char(required=True)
    res_id = fields.Integer(required=True)
    action_type = fields.Selection(
        [
            ("unlock_attachments", "Unlock Attachments"),
            ("reset_audit_state", "Reset Audit State"),
            ("delete_transaction", "Delete Transaction"),
        ],
        required=True,
    )
    reason = fields.Text(required=True)

    def action_apply(self):
        self.ensure_one()
        record = self.env[self.res_model].browse(self.res_id)
        if not record.exists():
            raise ValidationError(_("The transaction no longer exists."))
        if self.action_type == "unlock_attachments":
            attachments = self.env["ir.attachment"].sudo().search(
                [
                    ("res_model", "=", self.res_model),
                    ("res_id", "=", self.res_id),
                    ("audit_locked", "=", True),
                ]
            )
            attachments.write(
                {
                    "audit_locked": False,
                    "audit_locked_at": False,
                    "audit_lock_reason": False,
                    "audit_locked_by_id": False,
                }
            )
            record._audit_create_note("exception_reason", self.reason)
            record._audit_log("exception_unlock", _("Audit Manager unlocked rejected attachments"), reason=self.reason)
        elif self.action_type == "reset_audit_state":
            record._audit_write(
                {
                    "audit_review_state": "not_reviewed",
                    "audit_state": "draft",
                    "audit_reviewed_by_id": False,
                    "audit_reviewed_date": False,
                    "audit_last_reviewer_id": False,
                    "audit_rejection_reason": False,
                    "audit_error_category_id": False,
                    "audit_error_severity": False,
                    "audit_severity": False,
                    "audit_is_locked": False,
                    "audit_correction_deadline": False,
                }
            )
            record._audit_create_note("exception_reason", self.reason)
            record._audit_log("exception_reset", _("Audit Manager reset the audit state"), reason=self.reason)
        elif self.action_type == "delete_transaction":
            record._audit_create_note("exception_reason", self.reason)
            record.with_context(audit_exception_reason=self.reason).unlink()
        return {"type": "ir.actions.act_window_close"}
