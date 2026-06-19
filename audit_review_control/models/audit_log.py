import json

from odoo import _, api, fields, models
from odoo.exceptions import AccessError


class AuditReviewLog(models.Model):
    _name = "audit.review.log"
    _description = "Audit Review Log"
    _order = "create_date desc, id desc"
    _rec_name = "description"

    description = fields.Char(required=True)
    action_type = fields.Selection(
        [
            ("submitted", "Submitted"),
            ("approved", "Approved"),
            ("rejected", "Rejected"),
            ("returned_to_draft", "Returned To Draft"),
            ("requested_re_review", "Requested Re-review"),
            ("review_passed", "Review Passed"),
            ("review_rejected", "Review Rejected"),
            ("opened_for_correction", "Opened for Correction"),
            ("re_review_requested", "Re-review Requested"),
            ("accepted_after_correction", "Accepted After Correction"),
            ("rejected_again", "Rejected Again"),
            ("review_invalidated", "Review Invalidated"),
            ("reset_to_draft", "Reset to Draft"),
            ("lock_override", "Lock Override"),
            ("attachment_locked", "Attachment Locked"),
            ("attachment_deleted", "Attachment Deleted"),
            ("exception_unlock", "Exceptional Unlock"),
            ("exception_reset", "Exceptional Reset"),
            ("exception_delete", "Exceptional Delete"),
        ],
        required=True,
        index=True,
    )
    res_model = fields.Char(required=True, index=True)
    res_id = fields.Integer(required=True, index=True)
    res_name = fields.Char(string="Document", readonly=True)
    company_id = fields.Many2one("res.company", readonly=True)
    user_id = fields.Many2one("res.users", required=True, default=lambda self: self.env.user, readonly=True)
    reviewer_id = fields.Many2one("res.users", readonly=True)
    responsible_user_id = fields.Many2one("res.users", readonly=True)
    previous_audit_state = fields.Char(readonly=True)
    new_audit_state = fields.Char(readonly=True)
    reason = fields.Text(readonly=True)
    details_json = fields.Text(readonly=True)
    error_category_id = fields.Many2one("audit.error.category", readonly=True)
    error_severity = fields.Selection(
        [
            ("low", "Low"),
            ("medium", "Medium"),
            ("high", "High"),
            ("critical", "Critical"),
        ],
        readonly=True,
    )
    is_override = fields.Boolean(readonly=True)
    override_reason = fields.Text(readonly=True)
    related_activity_id = fields.Many2one("mail.activity", readonly=True)
    record_ref = fields.Reference(
        selection=[
            ("account.move", "Journal Entry"),
            ("stock.picking", "Stock Picking"),
            ("mrp.production", "Manufacturing Order"),
            ("purchase.order", "Purchase Order"),
        ],
        string="Transaction",
        compute="_compute_record_ref",
        store=False,
    )

    @api.depends("res_model", "res_id")
    def _compute_record_ref(self):
        for log in self:
            if log.res_model and log.res_id:
                log.record_ref = f"{log.res_model},{log.res_id}"
            else:
                log.record_ref = False

    @api.model
    def create_log(self, record, action_type, description, reason=None, **extra):
        details_json = json.dumps(extra, default=str) if extra else False
        return self.create(
            {
                "description": description,
                "action_type": action_type,
                "res_model": record._name,
                "res_id": record.id,
                "res_name": record.display_name,
                "company_id": getattr(record, "company_id", False).id if getattr(record, "company_id", False) else False,
                "reviewer_id": (
                    getattr(record, "audit_last_reviewer_id", False).id
                    or getattr(record, "audit_reviewer_id", False).id
                ),
                "responsible_user_id": getattr(record, "audit_responsible_user_id", False).id,
                "previous_audit_state": extra.get("previous_audit_state") if extra else False,
                "new_audit_state": extra.get("new_audit_state") if extra else False,
                "reason": reason,
                "details_json": details_json,
                "error_category_id": extra.get("error_category_id") if extra else False,
                "error_severity": extra.get("error_severity") if extra else False,
                "is_override": extra.get("is_override") if extra else False,
                "override_reason": extra.get("override_reason") if extra else False,
                "related_activity_id": extra.get("related_activity_id") if extra else False,
            }
        )

    def write(self, vals):
        if not self.env.is_superuser():
            raise AccessError(_("Audit logs are immutable."))
        return super().write(vals)

    def unlink(self):
        if not self.env.is_superuser():
            raise AccessError(_("Audit logs cannot be deleted."))
        return super().unlink()
