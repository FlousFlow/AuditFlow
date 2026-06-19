from odoo import fields, models, tools


class AuditPerformanceReport(models.Model):
    _name = "audit.performance.report"
    _description = "Audit Performance Report"
    _auto = False
    _rec_name = "document_name"
    _order = "reviewed_date desc, id desc"

    document_name = fields.Char(readonly=True)
    res_model = fields.Char(readonly=True)
    res_id = fields.Integer(readonly=True)
    company_id = fields.Many2one("res.company", readonly=True)
    responsible_user_id = fields.Many2one("res.users", readonly=True)
    reviewer_id = fields.Many2one("res.users", readonly=True)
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
    reviewed_date = fields.Datetime(readonly=True)
    rejection_date = fields.Datetime(readonly=True)
    re_review_requested_date = fields.Datetime(readonly=True)
    reviewed_transactions = fields.Integer(readonly=True)
    rejected_transactions = fields.Integer(readonly=True)
    accepted_after_correction = fields.Integer(readonly=True)
    pending_re_review = fields.Integer(readonly=True)
    correction_time_hours = fields.Float(readonly=True)
    corrected_within_sla = fields.Integer(readonly=True)
    missing_document_blocked = fields.Integer(readonly=True)
    error_rate = fields.Float(readonly=True, aggregator="avg")
    first_pass_rate = fields.Float(readonly=True, aggregator="avg")
    accepted_after_correction_rate = fields.Float(readonly=True, aggregator="avg")

    def init(self):
        tools.drop_view_if_exists(self.env.cr, self._table)
        self.env.cr.execute(
            """
            CREATE OR REPLACE VIEW audit_performance_report AS (
                SELECT
                    row_number() OVER () AS id,
                    source.document_name,
                    source.res_model,
                    source.res_id,
                    source.company_id,
                    source.responsible_user_id,
                    source.reviewer_id,
                    source.error_category_id,
                    source.error_severity,
                    source.reviewed_date,
                    source.rejection_date,
                    source.re_review_requested_date,
                    1 AS reviewed_transactions,
                    CASE WHEN source.rejection_count > 0 THEN 1 ELSE 0 END AS rejected_transactions,
                    CASE WHEN source.accepted_after_correction THEN 1 ELSE 0 END AS accepted_after_correction,
                    CASE WHEN source.audit_state = 'pending_re_review' THEN 1 ELSE 0 END AS pending_re_review,
                    source.correction_time_hours,
                    CASE WHEN source.corrected_within_sla THEN 1 ELSE 0 END AS corrected_within_sla,
                    CASE WHEN category.is_missing_document THEN 1 ELSE 0 END AS missing_document_blocked,
                    CASE WHEN source.rejection_count > 0 THEN 100.0 ELSE 0.0 END AS error_rate,
                    CASE WHEN source.first_pass THEN 100.0 ELSE 0.0 END AS first_pass_rate,
                    CASE WHEN source.accepted_after_correction THEN 100.0 ELSE 0.0 END AS accepted_after_correction_rate
                FROM (
                    SELECT
                        am.name AS document_name,
                        'account.move' AS res_model,
                        am.id AS res_id,
                        am.company_id,
                        am.audit_responsible_user_id AS responsible_user_id,
                        am.audit_reviewer_id AS reviewer_id,
                        am.audit_error_category_id AS error_category_id,
                        am.audit_error_severity AS error_severity,
                        COALESCE(am.audit_first_approved_at, am.audit_last_rejection_date, am.write_date, am.create_date) AS reviewed_date,
                        am.audit_last_rejection_date AS rejection_date,
                        am.audit_re_review_requested_date AS re_review_requested_date,
                        am.audit_rejection_count AS rejection_count,
                        (
                            am.audit_review_state = 'accepted_after_correction'
                            OR (am.audit_state = 'approved' AND am.audit_rejection_count > 0)
                        ) AS accepted_after_correction,
                        am.audit_correction_time_hours AS correction_time_hours,
                        am.audit_corrected_within_sla AS corrected_within_sla,
                        am.audit_first_pass AS first_pass,
                        am.audit_state
                    FROM account_move am
                    WHERE am.audit_review_count > 0 OR am.audit_rejection_count > 0
                    UNION ALL
                    SELECT
                        sp.name AS document_name,
                        'stock.picking' AS res_model,
                        sp.id AS res_id,
                        sp.company_id,
                        sp.audit_responsible_user_id AS responsible_user_id,
                        sp.audit_reviewer_id AS reviewer_id,
                        sp.audit_error_category_id AS error_category_id,
                        sp.audit_error_severity AS error_severity,
                        COALESCE(sp.audit_first_approved_at, sp.audit_last_rejection_date, sp.write_date, sp.create_date) AS reviewed_date,
                        sp.audit_last_rejection_date AS rejection_date,
                        sp.audit_re_review_requested_date AS re_review_requested_date,
                        sp.audit_rejection_count AS rejection_count,
                        (
                            sp.audit_review_state = 'accepted_after_correction'
                            OR (sp.audit_state = 'approved' AND sp.audit_rejection_count > 0)
                        ) AS accepted_after_correction,
                        sp.audit_correction_time_hours AS correction_time_hours,
                        sp.audit_corrected_within_sla AS corrected_within_sla,
                        sp.audit_first_pass AS first_pass,
                        sp.audit_state
                    FROM stock_picking sp
                    WHERE sp.audit_review_count > 0 OR sp.audit_rejection_count > 0
                    UNION ALL
                    SELECT
                        mp.name AS document_name,
                        'mrp.production' AS res_model,
                        mp.id AS res_id,
                        mp.company_id,
                        mp.audit_responsible_user_id AS responsible_user_id,
                        mp.audit_reviewer_id AS reviewer_id,
                        mp.audit_error_category_id AS error_category_id,
                        mp.audit_error_severity AS error_severity,
                        COALESCE(mp.audit_first_approved_at, mp.audit_last_rejection_date, mp.write_date, mp.create_date) AS reviewed_date,
                        mp.audit_last_rejection_date AS rejection_date,
                        mp.audit_re_review_requested_date AS re_review_requested_date,
                        mp.audit_rejection_count AS rejection_count,
                        (
                            mp.audit_review_state = 'accepted_after_correction'
                            OR (mp.audit_state = 'approved' AND mp.audit_rejection_count > 0)
                        ) AS accepted_after_correction,
                        mp.audit_correction_time_hours AS correction_time_hours,
                        mp.audit_corrected_within_sla AS corrected_within_sla,
                        mp.audit_first_pass AS first_pass,
                        mp.audit_state
                    FROM mrp_production mp
                    WHERE mp.audit_review_count > 0 OR mp.audit_rejection_count > 0
                    UNION ALL
                    SELECT
                        po.name AS document_name,
                        'purchase.order' AS res_model,
                        po.id AS res_id,
                        po.company_id,
                        po.audit_responsible_user_id AS responsible_user_id,
                        po.audit_reviewer_id AS reviewer_id,
                        po.audit_error_category_id AS error_category_id,
                        po.audit_error_severity AS error_severity,
                        COALESCE(po.audit_first_approved_at, po.audit_last_rejection_date, po.write_date, po.create_date) AS reviewed_date,
                        po.audit_last_rejection_date AS rejection_date,
                        po.audit_re_review_requested_date AS re_review_requested_date,
                        po.audit_rejection_count AS rejection_count,
                        (
                            po.audit_review_state = 'accepted_after_correction'
                            OR (po.audit_state = 'approved' AND po.audit_rejection_count > 0)
                        ) AS accepted_after_correction,
                        po.audit_correction_time_hours AS correction_time_hours,
                        po.audit_corrected_within_sla AS corrected_within_sla,
                        po.audit_first_pass AS first_pass,
                        po.audit_state
                    FROM purchase_order po
                    WHERE po.audit_review_count > 0 OR po.audit_rejection_count > 0
                ) source
                LEFT JOIN audit_error_category category ON category.id = source.error_category_id
            )
            """
        )
