from odoo import _, models


class AccountMove(models.Model):
    _name = "account.move"
    _inherit = ["account.move", "audit.review.mixin"]

    def _audit_get_responsible_user(self):
        self.ensure_one()
        return self.invoice_user_id or self.audit_responsible_user_id or self.create_uid

    def _audit_reset_to_draft(self):
        self.sudo().with_context(audit_skip_reset_control=True).button_draft()
        return True

    def button_draft(self):
        if self.env.context.get("audit_skip_reset_control"):
            return super().button_draft()
        reviewed_records = self.filtered(lambda move: move._audit_review_requires_reset_control())
        self._audit_check_reset_to_draft_allowed()
        result = super().button_draft()
        reviewed_records._audit_after_native_reset_to_draft(
            reason=self.env.context.get("audit_exception_reason") or _("Accounting document was reset to draft.")
        )
        return result
