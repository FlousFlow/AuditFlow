from odoo import models


class PurchaseOrder(models.Model):
    _name = "purchase.order"
    _inherit = ["purchase.order", "audit.review.mixin"]

    def _audit_reset_to_draft(self):
        self.sudo().button_draft()
        return True
