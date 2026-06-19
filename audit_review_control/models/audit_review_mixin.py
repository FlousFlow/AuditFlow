from datetime import timedelta

from odoo import _, api, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.fields import Datetime


class AuditReviewMixin(models.AbstractModel):
    _name = "audit.review.mixin"
    _description = "Audit Review Control Mixin"

    audit_review_state = fields.Selection(
        [
            ("not_reviewed", "Not Reviewed"),
            ("passed", "Passed"),
            ("not_passed", "Not Passed"),
            ("open_for_correction", "Open for Correction"),
            ("pending_re_review", "Pending Re-review"),
            ("accepted_after_correction", "Accepted After Correction"),
            ("review_invalidated", "Review Invalidated"),
        ],
        string="Audit Review Status",
        default="not_reviewed",
        copy=False,
        tracking=True,
        index=True,
    )
    audit_reviewed_by_id = fields.Many2one("res.users", string="Reviewed By", copy=False, tracking=True)
    audit_reviewed_date = fields.Datetime(string="Reviewed On", copy=False, tracking=True)
    audit_last_reviewer_id = fields.Many2one("res.users", string="Last Reviewer", copy=False, tracking=True)
    audit_rejection_reason = fields.Text(string="Last Review Comment", copy=False, tracking=True)
    audit_severity = fields.Selection(
        [
            ("low", "Low"),
            ("medium", "Medium"),
            ("high", "High"),
            ("critical", "Critical"),
        ],
        string="Audit Severity",
        copy=False,
        tracking=True,
    )
    audit_is_locked = fields.Boolean(string="Audit Locked", copy=False, tracking=True, index=True)
    audit_has_rejection_history = fields.Boolean(compute="_compute_audit_has_history")
    audit_can_review = fields.Boolean(compute="_compute_audit_permissions")
    audit_can_request_re_review = fields.Boolean(compute="_compute_audit_permissions")

    audit_state = fields.Selection(
        [
            ("draft", "Draft"),
            ("pending_review", "Pending Review"),
            ("approved", "Approved"),
            ("rejected_correction_allowed", "Rejected - Correction Allowed"),
            ("pending_re_review", "Pending Re-review"),
        ],
        default="draft",
        copy=False,
        tracking=True,
        index=True,
    )
    audit_responsible_user_id = fields.Many2one(
        "res.users",
        string="Audit Responsible User",
        default=lambda self: self.env.user,
        tracking=True,
        copy=False,
    )
    audit_reviewer_id = fields.Many2one("res.users", string="Audit Reviewer", tracking=True, copy=False)
    audit_last_rejection_date = fields.Datetime(copy=False, tracking=True)
    audit_re_review_requested_date = fields.Datetime(copy=False, tracking=True)
    audit_first_approved_at = fields.Datetime(copy=False, tracking=True)
    audit_review_count = fields.Integer(copy=False, default=0)
    audit_rejection_count = fields.Integer(copy=False, default=0)
    audit_first_pass = fields.Boolean(compute="_compute_audit_metrics", store=True)
    audit_accepted_after_correction = fields.Boolean(compute="_compute_audit_metrics", store=True)
    audit_correction_time_hours = fields.Float(compute="_compute_audit_metrics", store=True)
    audit_corrected_within_sla = fields.Boolean(compute="_compute_audit_metrics", store=True)
    audit_correction_deadline = fields.Datetime(copy=False, tracking=True)
    audit_error_category_id = fields.Many2one("audit.error.category", copy=False, tracking=True)
    audit_error_severity = fields.Selection(
        [
            ("low", "Low"),
            ("medium", "Medium"),
            ("high", "High"),
            ("critical", "Critical"),
        ],
        copy=False,
        tracking=True,
    )
    audit_has_history = fields.Boolean(compute="_compute_audit_has_history")
    audit_log_count = fields.Integer(compute="_compute_related_counts")
    audit_note_count = fields.Integer(compute="_compute_related_counts")
    audit_attachment_lock_count = fields.Integer(compute="_compute_related_counts")

    @api.depends(
        "audit_review_count",
        "audit_rejection_count",
        "audit_last_rejection_date",
        "audit_re_review_requested_date",
        "audit_correction_deadline",
        "audit_state",
        "audit_review_state",
    )
    def _compute_audit_metrics(self):
        for record in self:
            passed_state = record.audit_review_state in ("passed", "accepted_after_correction") or record.audit_state == "approved"
            record.audit_first_pass = bool(record.audit_review_count and not record.audit_rejection_count and passed_state)
            record.audit_accepted_after_correction = bool(
                record.audit_review_state == "accepted_after_correction"
                or (record.audit_state == "approved" and record.audit_rejection_count)
            )
            if record.audit_last_rejection_date and record.audit_re_review_requested_date:
                delta = record.audit_re_review_requested_date - record.audit_last_rejection_date
                record.audit_correction_time_hours = delta.total_seconds() / 3600.0
            else:
                record.audit_correction_time_hours = 0.0
            if record.audit_correction_deadline and record.audit_re_review_requested_date:
                record.audit_corrected_within_sla = record.audit_re_review_requested_date <= record.audit_correction_deadline
            else:
                record.audit_corrected_within_sla = False

    def _compute_audit_has_history(self):
        log_model = self.env["audit.review.log"].sudo()
        for record in self:
            record.audit_has_history = bool(
                record.audit_review_count
                or record.audit_rejection_count
                or log_model.search([("res_model", "=", record._name), ("res_id", "=", record.id)], limit=1)
            )
            record.audit_has_rejection_history = bool(record.audit_rejection_count)

    def _compute_audit_permissions(self):
        can_review = self.env.user.has_group("audit_review_control.group_audit_reviewer") or self.env.is_superuser()
        for record in self:
            record.audit_can_review = bool(can_review)
            record.audit_can_request_re_review = bool(
                record.audit_review_state == "open_for_correction"
                and record._audit_is_current_user_responsible_for_re_review()
            )

    def _compute_related_counts(self):
        log_model = self.env["audit.review.log"].sudo()
        note_model = self.env["audit.review.note"].sudo()
        attachment_model = self.env["ir.attachment"].sudo()
        for record in self:
            domain = [("res_model", "=", record._name), ("res_id", "=", record.id)]
            record.audit_log_count = log_model.search_count([("res_model", "=", record._name), ("res_id", "=", record.id)])
            record.audit_note_count = note_model.search_count([("res_model", "=", record._name), ("res_id", "=", record.id)])
            record.audit_attachment_lock_count = attachment_model.search_count(domain + [("audit_locked", "=", True)])

    @api.model
    def _audit_protected_field_names(self):
        return {
            "audit_review_state",
            "audit_reviewed_by_id",
            "audit_reviewed_date",
            "audit_last_reviewer_id",
            "audit_rejection_reason",
            "audit_severity",
            "audit_is_locked",
            "audit_state",
            "audit_last_rejection_date",
            "audit_re_review_requested_date",
            "audit_first_approved_at",
            "audit_review_count",
            "audit_rejection_count",
            "audit_error_category_id",
            "audit_error_severity",
            "audit_correction_deadline",
            "audit_first_pass",
            "audit_accepted_after_correction",
            "audit_correction_time_hours",
            "audit_corrected_within_sla",
        }

    def _audit_check_user_can_edit(self):
        self.ensure_one()
        if self.env.user.has_group("audit_review_control.group_audit_manager") or self.env.is_superuser():
            return
        if self.audit_review_state == "open_for_correction" or self.audit_state == "rejected_correction_allowed":
            if self.audit_responsible_user_id != self.env.user and self.create_uid != self.env.user:
                raise AccessError(_("Only the responsible user or creator may correct a rejected transaction."))

    def _audit_check_user_can_review(self):
        if self.env.is_superuser() or self.env.user.has_group("audit_review_control.group_audit_reviewer"):
            return
        raise AccessError(_("Only Audit Reviewers can perform audit review actions."))

    def _audit_is_current_user_responsible_for_re_review(self):
        self.ensure_one()
        responsible_user = self._audit_get_responsible_user()
        return bool(
            self.env.is_superuser()
            or responsible_user == self.env.user
            or self.create_uid == self.env.user
        )

    def _audit_check_user_can_request_re_review(self):
        self.ensure_one()
        if self.audit_review_state != "open_for_correction":
            raise UserError(_("Only documents open for correction can request re-review."))
        if not self._audit_is_current_user_responsible_for_re_review():
            raise AccessError(_("Only the responsible user or creator can request re-review."))

    def _audit_check_lock_write(self, vals):
        if self.env.context.get("audit_allow_protected_write") or self.env.is_superuser():
            return
        if self.env.user.has_group("audit_review_control.group_audit_manager"):
            return
        for record in self:
            if record.audit_is_locked:
                raise AccessError(_("This document is locked after audit review and cannot be edited by normal users."))

    def _audit_validate_direct_write(self, vals):
        if self.env.context.get("audit_allow_protected_write") or self.env.is_superuser():
            return
        protected = self._audit_protected_field_names()
        if protected.intersection(vals) and not self.env.user.has_group("audit_review_control.group_audit_manager"):
            raise AccessError(_("Normal users cannot modify protected audit fields directly."))

    def _audit_get_sla_hours(self):
        return int(self.env["ir.config_parameter"].sudo().get_param("audit_review_control.correction_sla_hours", 48) or 48)

    def _audit_bool_param(self, key, default=True):
        value = self.env["ir.config_parameter"].sudo().get_param(key)
        if value is None:
            return default
        return str(value).lower() not in ("0", "false", "no", "off")

    def _audit_locking_enabled(self):
        return self._audit_bool_param("audit_review_control.enable_document_locking", True)

    def _audit_notifications_enabled(self):
        return self._audit_bool_param("audit_review_control.enable_chatter_notifications", True)

    def _audit_activities_enabled(self):
        return self._audit_bool_param("audit_review_control.enable_activities", True)

    def _audit_error_categories_enabled(self):
        return self._audit_bool_param("audit_review_control.enable_error_categories", True)

    def _audit_rejection_comment_required(self):
        return self._audit_bool_param("audit_review_control.require_rejection_comment", True)

    def _audit_review_requires_reset_control(self):
        self.ensure_one()
        return self.audit_review_state not in ("not_reviewed", "review_invalidated")

    def _audit_model_reset_block_param(self):
        return {
            "account.move": "audit_review_control.fully_block_reset_account_move",
            "stock.picking": "audit_review_control.fully_block_reset_stock_picking",
            "mrp.production": "audit_review_control.fully_block_reset_mrp_production",
        }.get(self._name)

    def _audit_check_reset_to_draft_allowed(self):
        if self.env.context.get("audit_skip_reset_control") or self.env.is_superuser():
            return
        is_manager = self.env.user.has_group("audit_review_control.group_audit_manager")
        manager_override_allowed = self._audit_bool_param("audit_review_control.manager_override_allowed", True)
        override_reason_required = self._audit_bool_param("audit_review_control.override_reason_required", True)
        block_reviewed = self._audit_bool_param("audit_review_control.block_reset_reviewed", True)
        allow_unreviewed = self._audit_bool_param("audit_review_control.allow_reset_unreviewed", True)
        reason = self.env.context.get("audit_exception_reason")

        for record in self:
            fully_block_param = record._audit_model_reset_block_param()
            fully_blocked = record._audit_bool_param(fully_block_param, False) if fully_block_param else False
            if not record._audit_review_requires_reset_control():
                if not allow_unreviewed:
                    raise AccessError(_("Reset to draft is disabled for unreviewed documents."))
                continue
            if is_manager and manager_override_allowed:
                if override_reason_required and not reason:
                    raise ValidationError(_("Audit Manager reset override requires a reason."))
                continue
            if fully_blocked or block_reviewed:
                raise AccessError(_("Reviewed documents cannot be reset to draft by normal users."))

    def _audit_after_native_reset_to_draft(self, reason=None):
        if self.env.context.get("audit_skip_reset_control"):
            return
        if not self._audit_bool_param("audit_review_control.reset_invalidates_review", True):
            self._audit_create_log("reset_to_draft", _("Document reset to draft"), reason=reason)
            return
        reviewed_records = self.filtered(lambda record: record._audit_review_requires_reset_control())
        reviewed_records.action_audit_invalidate_review(reason=reason or _("Document was reset to draft."))

    def _audit_log(self, action_type, description, reason=None, **extra):
        return self._audit_create_log(action_type, description, reason=reason, **extra)

    def _audit_create_log(self, action_type, description, reason=None, **extra):
        for record in self:
            self.env["audit.review.log"].sudo().create_log(record, action_type, description, reason=reason, **extra)

    def _audit_create_note(self, note_type, body):
        for record in self:
            self.env["audit.review.note"].sudo().create_note(record, note_type, body)

    def _audit_activity_type_id(self):
        return "mail.mail_activity_data_todo"

    def _audit_post_message(self, body):
        if not self._audit_notifications_enabled():
            return
        for record in self:
            if hasattr(record, "message_post"):
                record.message_post(body=body)

    def _audit_create_activity(self, user, summary, note):
        self.ensure_one()
        if not user or not self._audit_activities_enabled() or not hasattr(self, "activity_schedule"):
            return self.env["mail.activity"].browse()
        existing = self.env["mail.activity"].search(
            [
                ("res_model", "=", self._name),
                ("res_id", "=", self.id),
                ("user_id", "=", user.id),
                ("summary", "=", summary),
            ],
            limit=1,
        )
        if existing:
            return existing
        return self.activity_schedule(
            self._audit_activity_type_id(),
            user_id=user.id,
            summary=summary,
            note=note,
        )

    def _audit_schedule_activity(self, user, summary, note):
        return self._audit_create_activity(user, summary, note)

    def _audit_mark_review_activities_done(self):
        activity_model = self.env["mail.activity"]
        for record in self:
            activities = activity_model.search(
                [
                    ("res_model", "=", record._name),
                    ("res_id", "=", record.id),
                    ("summary", "in", [_("Transaction rejected - correction required"), _("Corrected transaction needs re-review")]),
                ]
            )
            if activities:
                activities.action_feedback(feedback=_("Audit review completed."))

    def _audit_get_responsible_user(self):
        self.ensure_one()
        return self.audit_responsible_user_id or self.create_uid

    def _audit_get_re_review_reviewer(self):
        self.ensure_one()
        return self.audit_last_reviewer_id or self.audit_reviewed_by_id or self.audit_reviewer_id

    def _audit_legacy_state_for_review_state(self, review_state):
        if review_state in ("passed", "accepted_after_correction"):
            return "approved"
        if review_state in ("not_passed", "open_for_correction"):
            return "rejected_correction_allowed"
        if review_state == "pending_re_review":
            return "pending_re_review"
        return "draft"

    def _audit_mark_existing_attachments_locked(self, reason):
        attachment_model = self.env["ir.attachment"].sudo()
        now = fields.Datetime.now()
        for record in self:
            attachments = attachment_model.search(
                [
                    ("res_model", "=", record._name),
                    ("res_id", "=", record.id),
                    ("audit_locked", "=", False),
                ]
            )
            if attachments:
                attachments.write(
                    {
                        "audit_locked": True,
                        "audit_locked_at": now,
                        "audit_lock_reason": reason,
                        "audit_locked_by_id": self.env.user.id,
                        "audit_owner_model": record._name,
                        "audit_owner_res_id": record.id,
                    }
                )
                for attachment in attachments:
                    record._audit_log(
                        "attachment_locked",
                        _("Attachment %s was locked after rejection") % attachment.name,
                        reason=reason,
                        attachment_id=attachment.id,
                        attachment_name=attachment.name,
                    )

    def _audit_reset_to_draft(self):
        raise UserError(_("This model does not support returning to draft for correction."))

    def action_audit_submit_for_review(self):
        for record in self:
            previous_state = record.audit_review_state
            record._audit_write(
                {
                    "audit_state": "pending_review",
                    "audit_review_state": "not_reviewed",
                }
            )
            record._audit_create_log(
                "submitted",
                _("Transaction submitted for audit review"),
                previous_audit_state=previous_state,
                new_audit_state=record.audit_review_state,
            )
        return True

    def action_audit_approve(self):
        return self.action_audit_pass()

    def action_audit_open_review_wizard(self):
        self.ensure_one()
        return {
            "name": _("Audit Review"),
            "type": "ir.actions.act_window",
            "res_model": "audit.reject.wizard",
            "view_mode": "form",
            "target": "new",
            "context": {
                "default_res_model": self._name,
                "default_res_id": self.id,
                "default_result": self.env.context.get("default_result", "not_pass"),
            },
        }

    def action_open_audit_reject_wizard(self):
        return self.with_context(default_result="not_pass").action_audit_open_review_wizard()

    def action_audit_pass(self):
        now = fields.Datetime.now()
        for record in self:
            record._audit_check_user_can_review()
            if record.audit_review_state in ("passed", "accepted_after_correction"):
                raise UserError(_("This document has already passed audit review."))
            previous_state = record.audit_review_state
            new_state = "accepted_after_correction" if record.audit_rejection_count else "passed"
            vals = {
                "audit_review_state": new_state,
                "audit_state": record._audit_legacy_state_for_review_state(new_state),
                "audit_reviewed_by_id": self.env.user.id,
                "audit_reviewed_date": now,
                "audit_last_reviewer_id": self.env.user.id,
                "audit_reviewer_id": record.audit_reviewer_id.id or self.env.user.id,
                "audit_review_count": record.audit_review_count + 1,
                "audit_is_locked": record._audit_locking_enabled(),
            }
            if not record.audit_first_approved_at:
                vals["audit_first_approved_at"] = now
            record._audit_write(vals)
            action_type = "accepted_after_correction" if new_state == "accepted_after_correction" else "review_passed"
            record._audit_create_log(
                action_type,
                _("Audit review passed"),
                previous_audit_state=previous_state,
                new_audit_state=new_state,
            )
            record._audit_post_message(_("Audit review passed."))
            record._audit_mark_review_activities_done()
        return True

    def action_audit_not_pass(self, comment=None, error_category=None, severity=None, review_note=None, audit_comment=None):
        now = fields.Datetime.now()
        for record in self:
            record._audit_check_user_can_review()
            if record.audit_review_state not in ("not_reviewed", "pending_re_review", "review_invalidated", "passed", "accepted_after_correction"):
                raise UserError(_("This document cannot be rejected in its current audit state."))
            rejection_comment = comment or audit_comment
            if record._audit_rejection_comment_required() and not rejection_comment:
                raise ValidationError(_("A review comment is required."))
            if record._audit_error_categories_enabled() and not error_category:
                raise ValidationError(_("An error category is required."))
            previous_state = record.audit_review_state
            new_state = "open_for_correction"
            error_severity = severity or (error_category.severity if error_category else "medium")
            sla_deadline = now + timedelta(hours=record._audit_get_sla_hours())
            record._audit_write(
                {
                    "audit_review_state": new_state,
                    "audit_state": record._audit_legacy_state_for_review_state(new_state),
                    "audit_last_rejection_date": now,
                    "audit_rejection_count": record.audit_rejection_count + 1,
                    "audit_error_category_id": error_category.id if error_category else False,
                    "audit_error_severity": error_severity,
                    "audit_severity": error_severity,
                    "audit_rejection_reason": rejection_comment,
                    "audit_correction_deadline": Datetime.to_string(sla_deadline),
                    "audit_last_reviewer_id": self.env.user.id,
                    "audit_reviewer_id": record.audit_reviewer_id.id or self.env.user.id,
                    "audit_is_locked": False,
                }
            )
            if review_note and review_note != rejection_comment:
                record._audit_create_note("review_note", review_note)
            record._audit_create_note("comment", rejection_comment)
            record._audit_mark_existing_attachments_locked(rejection_comment)
            action_type = "rejected_again" if record.audit_rejection_count > 1 else "review_rejected"
            record._audit_create_log(
                action_type,
                _("Audit review rejected"),
                reason=rejection_comment,
                previous_audit_state=previous_state,
                new_audit_state=new_state,
                error_category_id=error_category.id if error_category else False,
                error_severity=error_severity,
            )
            record._audit_create_log(
                "opened_for_correction",
                _("Document opened for correction"),
                reason=rejection_comment,
                previous_audit_state=previous_state,
                new_audit_state=new_state,
            )
            record._audit_post_message(
                _("Audit review rejected: %s") % rejection_comment
            )
            responsible_user = record._audit_get_responsible_user()
            activity = record._audit_create_activity(
                responsible_user,
                _("Transaction rejected - correction required"),
                _("Audit review rejected %s. Correct it, then request re-review.") % record.display_name,
            )
            if activity:
                record._audit_create_log(
                    "opened_for_correction",
                    _("Correction activity assigned"),
                    reason=rejection_comment,
                    related_activity_id=activity.id,
                )
        return True

    def action_audit_open_for_correction(self):
        for record in self:
            record._audit_check_user_can_review()
            if record.audit_review_state != "not_passed":
                raise UserError(_("Only not passed documents can be opened for correction."))
            previous_state = record.audit_review_state
            record._audit_write(
                {
                    "audit_review_state": "open_for_correction",
                    "audit_state": "rejected_correction_allowed",
                    "audit_is_locked": False,
                }
            )
            record._audit_create_log(
                "opened_for_correction",
                _("Document opened for correction"),
                previous_audit_state=previous_state,
                new_audit_state="open_for_correction",
            )
        return True

    def action_audit_accept_after_correction(self):
        return self.action_audit_pass()

    def action_audit_reject_again(self, comment=None, error_category=None, severity=None):
        return self.action_audit_not_pass(comment=comment, error_category=error_category, severity=severity)

    def action_open_audit_attachment_delete_wizard(self):
        self.ensure_one()
        return {
            "name": _("Delete Locked Attachment"),
            "type": "ir.actions.act_window",
            "res_model": "audit.attachment.delete.wizard",
            "view_mode": "form",
            "target": "new",
            "context": {
                "default_res_model": self._name,
                "default_res_id": self.id,
            },
        }

    def action_open_audit_exception_wizard(self):
        self.ensure_one()
        return {
            "name": _("Exceptional Audit Action"),
            "type": "ir.actions.act_window",
            "res_model": "audit.exception.action.wizard",
            "view_mode": "form",
            "target": "new",
            "context": {
                "default_res_model": self._name,
                "default_res_id": self.id,
            },
        }

    def action_audit_return_to_draft(self):
        for record in self:
            record._audit_check_user_can_edit()
            if record.audit_review_state != "open_for_correction" and record.audit_state != "rejected_correction_allowed":
                raise UserError(_("Only rejected transactions can be returned to draft for correction."))
            record._audit_reset_to_draft()
            record._audit_create_log("reset_to_draft", _("Responsible user returned transaction to draft for correction"))
        return True

    def action_audit_request_re_review(self):
        now = fields.Datetime.now()
        for record in self:
            record._audit_check_user_can_request_re_review()
            previous_state = record.audit_review_state
            record._audit_write(
                {
                    "audit_review_state": "pending_re_review",
                    "audit_state": "pending_re_review",
                    "audit_re_review_requested_date": now,
                    "audit_is_locked": False,
                }
            )
            record._audit_create_log(
                "re_review_requested",
                _("Responsible user requested audit re-review"),
                previous_audit_state=previous_state,
                new_audit_state="pending_re_review",
            )
            record._audit_post_message(_("Correction submitted for audit re-review."))
            reviewer_user = record._audit_get_re_review_reviewer()
            record._audit_create_activity(
                reviewer_user,
                _("Corrected transaction needs re-review"),
                _("The responsible user corrected %s and requested re-review.") % record.display_name,
            )
        return True

    def action_request_re_review(self):
        return self.action_audit_request_re_review()

    def action_audit_invalidate_review(self, reason=None):
        for record in self:
            if record.audit_review_state in ("not_reviewed", "review_invalidated"):
                continue
            previous_state = record.audit_review_state
            record._audit_write(
                {
                    "audit_review_state": "review_invalidated",
                    "audit_state": "draft",
                    "audit_is_locked": False,
                }
            )
            record._audit_create_log(
                "review_invalidated",
                _("Audit review invalidated"),
                reason=reason,
                previous_audit_state=previous_state,
                new_audit_state="review_invalidated",
            )
            record._audit_post_message(_("Audit review invalidated. A new review is required."))
        return True

    def _audit_apply_rejection(self, reason, error_category, review_note=None, comment=None):
        return self.action_audit_not_pass(
            comment=reason,
            error_category=error_category,
            severity=error_category.severity if error_category else False,
            review_note=review_note,
            audit_comment=comment,
        )

    def _audit_write(self, vals):
        return self.with_context(audit_allow_protected_write=True).write(vals)

    def action_view_audit_logs(self):
        self.ensure_one()
        return {
            "name": _("Audit Logs"),
            "type": "ir.actions.act_window",
            "res_model": "audit.review.log",
            "view_mode": "list,form",
            "domain": [("res_model", "=", self._name), ("res_id", "=", self.id)],
            "context": {"create": False},
        }

    def action_view_audit_notes(self):
        self.ensure_one()
        return {
            "name": _("Audit Notes"),
            "type": "ir.actions.act_window",
            "res_model": "audit.review.note",
            "view_mode": "list,form",
            "domain": [("res_model", "=", self._name), ("res_id", "=", self.id)],
            "context": {"create": False},
        }

    def write(self, vals):
        self._audit_validate_direct_write(vals)
        if self.env.is_superuser() or self.env.context.get("audit_allow_protected_write"):
            return super().write(vals)
        self._audit_check_lock_write(vals)
        for record in self:
            if (
                record.audit_review_state == "open_for_correction"
                or record.audit_state == "rejected_correction_allowed"
            ) and not self.env.user.has_group("audit_review_control.group_audit_manager"):
                if record.audit_responsible_user_id != self.env.user and record.create_uid != self.env.user:
                    raise AccessError(_("Only the responsible user or creator may correct a rejected transaction."))
        return super().write(vals)

    def unlink(self):
        reason = self.env.context.get("audit_exception_reason")
        is_manager = self.env.user.has_group("audit_review_control.group_audit_manager") or self.env.is_superuser()
        for record in self:
            is_reviewed = record.audit_review_state not in ("not_reviewed", "review_invalidated")
            if record.audit_has_history or is_reviewed or record.audit_state != "draft":
                if not is_manager:
                    raise AccessError(_("Transactions with audit history cannot be deleted by normal users."))
                if not reason:
                    raise ValidationError(_("Audit Managers must provide a reason before deleting audited transactions."))
                record._audit_log("exception_delete", _("Audit Manager deleted a transaction"), reason=reason)
        return super().unlink()
