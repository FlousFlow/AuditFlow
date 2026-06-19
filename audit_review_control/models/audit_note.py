from odoo import _, api, fields, models
from odoo.exceptions import AccessError


class AuditReviewNote(models.Model):
    _name = "audit.review.note"
    _description = "Audit Review Note"
    _order = "create_date desc, id desc"

    note_type = fields.Selection(
        [
            ("review_note", "Review Note"),
            ("comment", "Comment"),
            ("exception_reason", "Exceptional Action Reason"),
        ],
        required=True,
        default="comment",
    )
    body = fields.Text(required=True)
    res_model = fields.Char(required=True, index=True)
    res_id = fields.Integer(required=True, index=True)
    company_id = fields.Many2one("res.company", readonly=True)
    user_id = fields.Many2one("res.users", required=True, default=lambda self: self.env.user, readonly=True)

    @api.model
    def create_note(self, record, note_type, body):
        if not body:
            return self.browse()
        return self.create(
            {
                "note_type": note_type,
                "body": body,
                "res_model": record._name,
                "res_id": record.id,
                "company_id": getattr(record, "company_id", False).id if getattr(record, "company_id", False) else False,
            }
        )

    def write(self, vals):
        if not self.env.user.has_group("audit_review_control.group_audit_manager") and not self.env.is_superuser():
            raise AccessError(_("Audit review notes cannot be edited by normal users."))
        return super().write(vals)

    def unlink(self):
        if not self.env.user.has_group("audit_review_control.group_audit_manager") and not self.env.is_superuser():
            raise AccessError(_("Audit review notes cannot be deleted by normal users."))
        return super().unlink()
