from odoo import _, fields, models
from odoo.exceptions import ValidationError


class AuditRejectWizard(models.TransientModel):
    _name = "audit.reject.wizard"
    _description = "Audit Review Wizard"

    res_model = fields.Char(required=True)
    res_id = fields.Integer(required=True)
    result = fields.Selection(
        [
            ("pass", "Pass"),
            ("not_pass", "Not Pass"),
        ],
        required=True,
        default="not_pass",
    )
    rejection_comment = fields.Text(string="Review Comment")
    reason = fields.Text()
    error_category_id = fields.Many2one("audit.error.category")
    severity = fields.Selection(
        [
            ("low", "Low"),
            ("medium", "Medium"),
            ("high", "High"),
            ("critical", "Critical"),
        ],
        default="medium",
    )

    def _get_target_record(self):
        self.ensure_one()
        record = self.env[self.res_model].browse(self.res_id)
        if not record.exists():
            raise ValidationError(_("The transaction no longer exists."))
        return record

    def action_confirm_review(self):
        self.ensure_one()
        record = self._get_target_record()
        if self.result == "pass":
            record.action_audit_pass()
            return {"type": "ir.actions.act_window_close"}

        comment = self.rejection_comment or self.reason
        if not comment:
            raise ValidationError(_("A review comment is required when the result is Not Pass."))
        record.action_audit_not_pass(
            comment=comment,
            error_category=self.error_category_id,
            severity=self.severity,
        )
        return {"type": "ir.actions.act_window_close"}

    def action_confirm_rejection(self):
        self.write({"result": "not_pass"})
        return self.action_confirm_review()
