from odoo import _, fields, models
from odoo.exceptions import AccessError, ValidationError


class IrAttachment(models.Model):
    _inherit = "ir.attachment"

    audit_locked = fields.Boolean(copy=False, index=True)
    audit_locked_at = fields.Datetime(copy=False)
    audit_lock_reason = fields.Text(copy=False)
    audit_locked_by_id = fields.Many2one("res.users", copy=False)
    audit_owner_model = fields.Char(copy=False, index=True)
    audit_owner_res_id = fields.Integer(copy=False, index=True)
    audit_deleted_reason = fields.Text(copy=False)

    def _check_audit_locked_write_access(self):
        if self.env.is_superuser() or self.env.user.has_group("audit_review_control.group_audit_manager"):
            return
        if any(att.audit_locked for att in self):
            raise AccessError(_("Locked rejected attachments cannot be modified by normal users."))

    def write(self, vals):
        protected = {"datas", "raw", "name", "res_model", "res_id"}
        if protected.intersection(vals) or "audit_locked" in vals:
            self._check_audit_locked_write_access()
        return super().write(vals)

    def unlink(self):
        locked = self.filtered("audit_locked")
        unlocked = self - locked
        if unlocked:
            super(IrAttachment, unlocked).unlink()
        if not locked:
            return True
        if not self.env.user.has_group("audit_review_control.group_audit_manager") and not self.env.is_superuser():
            raise AccessError(_("Only Audit Managers may delete locked rejected attachments."))
        reason = self.env.context.get("audit_delete_reason")
        if not reason:
            raise ValidationError(_("Deleting locked rejected attachments requires a reason."))
        for attachment in locked:
            target = self.env[attachment.audit_owner_model].browse(attachment.audit_owner_res_id)
            if target.exists():
                target._audit_log(
                    "attachment_deleted",
                    _("Locked attachment %s deleted by Audit Manager") % attachment.name,
                    reason=reason,
                    attachment_id=attachment.id,
                    attachment_name=attachment.name,
                )
        return super(IrAttachment, locked).unlink()
