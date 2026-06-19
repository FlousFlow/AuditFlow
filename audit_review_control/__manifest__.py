{
    "name": "Audit Review Control",
    "version": "19.0.1.0.3",
    "summary": "Internal audit review workflow, correction control, and audit reporting",
    "description": """
Audit Review Control adds a controlled internal review workflow for accounting,
stock, manufacturing, and purchase documents.

Key capabilities:
- Reviewer pass / not-pass decisions through a single auditing wizard.
- Rejection comments, severity, error categories, chatter messages, and activities.
- Controlled correction and re-review requests for responsible users.
- Immutable audit logs, audit notes, queues, reporting, and reset-to-draft controls.
- Arabic translations for audit UI labels and backend messages.
""",
    "category": "Accounting/Audit",
    "author": "Flous Flow",
    "website": "https://flousflow.com",
    "license": "OPL-1",
    "depends": [
        "base",
        "mail",
        "account",
        "stock",
        "mrp",
        "purchase",
    ],
    "data": [
        "security/audit_review_groups.xml",
        "security/ir.model.access.csv",
        "data/audit_config_parameter_data.xml",
        "data/audit_error_category_data.xml",
        "wizard/audit_reject_wizard_views.xml",
        "wizard/audit_attachment_delete_wizard_views.xml",
        "wizard/audit_exception_action_wizard_views.xml",
        "views/res_config_settings_views.xml",
        "views/audit_error_category_views.xml",
        "views/audit_log_views.xml",
        "views/audit_dashboard_views.xml",
        "views/audit_performance_views.xml",
        "views/account_move_views.xml",
        "views/stock_picking_views.xml",
        "views/mrp_production_views.xml",
        "views/purchase_order_views.xml",
        "views/audit_review_menu.xml",
    ],
    "images": [
        "static/description/images/cover_screenshot.png",
        "static/description/images/pending_reviews_screenshot.png",
        "static/description/images/review_passed.png",
        "static/description/images/review_accepted_after_correction.png",
        "static/description/images/review_not_passed.png",
        "static/description/images/security_roles.png",
        "static/description/images/request_re_review.png",
        "static/description/images/rejected_documents.png",
        "static/description/images/performance_reporting.png",
        "static/description/images/error_categories.png",
    ],
    "installable": True,
    "application": True,
    "auto_install": False,
}
