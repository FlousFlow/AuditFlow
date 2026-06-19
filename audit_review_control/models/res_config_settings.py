from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    audit_enable_review = fields.Boolean(
        string="Enable Audit Review",
        config_parameter="audit_review_control.enable_audit_review",
        default=True,
    )
    audit_enable_chatter_notifications = fields.Boolean(
        string="Enable Chatter Notifications",
        config_parameter="audit_review_control.enable_chatter_notifications",
        default=True,
    )
    audit_enable_activities = fields.Boolean(
        string="Enable Activities",
        config_parameter="audit_review_control.enable_activities",
        default=True,
    )
    audit_enable_document_locking = fields.Boolean(
        string="Lock Documents After Pass",
        config_parameter="audit_review_control.enable_document_locking",
        default=True,
    )
    audit_require_rejection_comment = fields.Boolean(
        string="Require Review Comment",
        config_parameter="audit_review_control.require_rejection_comment",
        default=True,
    )
    audit_enable_error_categories = fields.Boolean(
        string="Enable Error Categories",
        config_parameter="audit_review_control.enable_error_categories",
        default=True,
    )
    audit_enable_severity = fields.Boolean(
        string="Enable Severity",
        config_parameter="audit_review_control.enable_severity",
        default=True,
    )
    audit_enable_account_move = fields.Boolean(
        string="Enable for Accounting Entries / Invoices",
        config_parameter="audit_review_control.enable_account_move",
        default=True,
    )
    audit_enable_stock_picking = fields.Boolean(
        string="Enable for Stock Pickings",
        config_parameter="audit_review_control.enable_stock_picking",
        default=True,
    )
    audit_enable_mrp_production = fields.Boolean(
        string="Enable for Manufacturing Orders",
        config_parameter="audit_review_control.enable_mrp_production",
        default=True,
    )
    audit_review_timing = fields.Selection(
        [
            ("before_action", "Review Before Posting / Validation / Done"),
            ("after_action", "Review After Posting / Validation / Done"),
            ("warning_only", "Warning-only Mode"),
        ],
        string="Review Timing",
        config_parameter="audit_review_control.review_timing",
        default="after_action",
    )
    audit_warning_only_mode = fields.Boolean(
        string="Warning-only Mode",
        config_parameter="audit_review_control.warning_only_mode",
    )
    audit_allow_reset_unreviewed = fields.Boolean(
        string="Allow Reset for Unreviewed Documents",
        config_parameter="audit_review_control.allow_reset_unreviewed",
        default=True,
    )
    audit_block_reset_reviewed = fields.Boolean(
        string="Block Reset for Reviewed Documents",
        config_parameter="audit_review_control.block_reset_reviewed",
        default=True,
    )
    audit_reset_invalidates_review = fields.Boolean(
        string="Reset Invalidates Review",
        config_parameter="audit_review_control.reset_invalidates_review",
        default=True,
    )
    audit_manager_override_allowed = fields.Boolean(
        string="Allow Audit Manager Reset Override",
        config_parameter="audit_review_control.manager_override_allowed",
        default=True,
    )
    audit_override_reason_required = fields.Boolean(
        string="Require Override Reason",
        config_parameter="audit_review_control.override_reason_required",
        default=True,
    )
    audit_correction_sla_hours = fields.Integer(
        string="Audit Correction SLA (Hours)",
        config_parameter="audit_review_control.correction_sla_hours",
        default=48,
    )
