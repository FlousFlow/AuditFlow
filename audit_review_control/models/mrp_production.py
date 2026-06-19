from odoo import _, models
from odoo.exceptions import UserError


class MrpProduction(models.Model):
    _name = "mrp.production"
    _inherit = ["mrp.production", "audit.review.mixin"]

    def _audit_get_responsible_user(self):
        self.ensure_one()
        return getattr(self, "user_id", False) or self.audit_responsible_user_id or self.create_uid

    def _audit_reset_to_draft(self):
        draft_target = self.sudo().with_context(audit_skip_reset_control=True)
        draft_method = getattr(draft_target, "action_draft", False) or getattr(draft_target, "button_draft", False)
        if not draft_method:
            raise UserError(_("This manufacturing order cannot be returned to draft by the audit workflow."))
        draft_method()
        return True
