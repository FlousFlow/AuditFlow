from odoo import fields, models


class AuditErrorCategory(models.Model):
    _name = "audit.error.category"
    _description = "Audit Error Category"
    _order = "name"

    name = fields.Char(required=True, translate=True)
    code = fields.Char(required=True, index=True)
    severity = fields.Selection(
        [
            ("low", "Low"),
            ("medium", "Medium"),
            ("high", "High"),
            ("critical", "Critical"),
        ],
        required=True,
        default="medium",
    )
    description = fields.Text()
    active = fields.Boolean(default=True)
    applicable_model = fields.Selection(
        [
            ("account.move", "Accounting Entries / Invoices"),
            ("stock.picking", "Stock Pickings"),
            ("mrp.production", "Manufacturing Orders"),
            ("purchase.order", "Purchase Orders"),
        ],
        string="Applicable Model",
        help="Leave empty when the category applies to all supported document types.",
    )
    company_id = fields.Many2one(
        "res.company",
        string="Company",
        help="Leave empty to make the category available to all companies.",
    )
    is_missing_document = fields.Boolean(
        string="Missing Document Category",
        help="Marks categories used to track document-blocked transactions.",
    )

    _audit_error_category_code_unique = models.Constraint(
        "unique(code)",
        "The category code must be unique.",
    )
