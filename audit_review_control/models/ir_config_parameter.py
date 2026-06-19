from odoo import api, models


class IrConfigParameter(models.Model):
    _inherit = "ir.config_parameter"

    @api.model
    def audit_apply_default_parameters(self):
        defaults = {
            "audit_review_control.enable_audit_review": "True",
            "audit_review_control.enable_chatter_notifications": "True",
            "audit_review_control.enable_activities": "True",
            "audit_review_control.enable_document_locking": "True",
            "audit_review_control.require_rejection_comment": "True",
            "audit_review_control.enable_error_categories": "True",
            "audit_review_control.enable_severity": "True",
            "audit_review_control.enable_account_move": "True",
            "audit_review_control.enable_stock_picking": "True",
            "audit_review_control.enable_mrp_production": "True",
            "audit_review_control.review_timing": "after_action",
            "audit_review_control.allow_reset_unreviewed": "True",
            "audit_review_control.block_reset_reviewed": "True",
            "audit_review_control.reset_invalidates_review": "True",
            "audit_review_control.manager_override_allowed": "True",
            "audit_review_control.override_reason_required": "True",
            "audit_review_control.correction_sla_hours": "48",
        }
        config = self.sudo()
        existing_keys = set(config.search([("key", "in", list(defaults))]).mapped("key"))
        for key, value in defaults.items():
            if key not in existing_keys:
                config.set_param(key, value)
