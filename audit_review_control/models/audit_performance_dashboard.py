from odoo import fields, models, tools


class AuditPerformanceDashboard(models.Model):
    _name = "audit.performance.dashboard"
    _description = "Audit Performance Dashboard"
    _auto = False
    _rec_name = "company_id"
    _order = "company_id"

    company_id = fields.Many2one("res.company", readonly=True)
    total_reviewed_transactions = fields.Integer(readonly=True)
    passed_first_time = fields.Integer(readonly=True)
    not_passed = fields.Integer(readonly=True)
    accepted_after_correction = fields.Integer(readonly=True)
    pending_re_review = fields.Integer(readonly=True)
    average_correction_time_hours = fields.Float(readonly=True)
    sla_compliance_rate = fields.Float(readonly=True)
    missing_document_blocked_transactions = fields.Integer(readonly=True)
    error_rate = fields.Float(readonly=True)
    first_pass_rate = fields.Float(readonly=True)
    accepted_after_correction_rate = fields.Float(readonly=True)
    top_employee_id = fields.Many2one("res.users", readonly=True)
    top_employee_error_rate = fields.Float(readonly=True)
    top_error_category_id = fields.Many2one("audit.error.category", readonly=True)
    top_error_category_count = fields.Integer(readonly=True)

    def init(self):
        tools.drop_view_if_exists(self.env.cr, self._table)
        self.env.cr.execute(
            """
            CREATE OR REPLACE VIEW audit_performance_dashboard AS (
                WITH source AS (
                    SELECT
                        am.company_id,
                        am.audit_responsible_user_id AS responsible_user_id,
                        am.audit_error_category_id AS error_category_id,
                        am.audit_state,
                        am.audit_last_rejection_date AS rejection_date,
                        am.audit_re_review_requested_date AS re_review_requested_date,
                        am.audit_correction_time_hours AS correction_time_hours,
                        am.audit_corrected_within_sla AS corrected_within_sla,
                        am.audit_first_pass AS first_pass,
                        (
                            am.audit_review_state = 'accepted_after_correction'
                            OR (am.audit_state = 'approved' AND am.audit_rejection_count > 0)
                        ) AS accepted_after_correction,
                        CASE WHEN am.audit_rejection_count > 0 THEN 1 ELSE 0 END AS rejected_transactions,
                        CASE WHEN category.is_missing_document THEN 1 ELSE 0 END AS missing_document_blocked
                    FROM account_move am
                    LEFT JOIN audit_error_category category ON category.id = am.audit_error_category_id
                    WHERE am.audit_review_count > 0 OR am.audit_rejection_count > 0

                    UNION ALL

                    SELECT
                        sp.company_id,
                        sp.audit_responsible_user_id AS responsible_user_id,
                        sp.audit_error_category_id AS error_category_id,
                        sp.audit_state,
                        sp.audit_last_rejection_date AS rejection_date,
                        sp.audit_re_review_requested_date AS re_review_requested_date,
                        sp.audit_correction_time_hours AS correction_time_hours,
                        sp.audit_corrected_within_sla AS corrected_within_sla,
                        sp.audit_first_pass AS first_pass,
                        (
                            sp.audit_review_state = 'accepted_after_correction'
                            OR (sp.audit_state = 'approved' AND sp.audit_rejection_count > 0)
                        ) AS accepted_after_correction,
                        CASE WHEN sp.audit_rejection_count > 0 THEN 1 ELSE 0 END AS rejected_transactions,
                        CASE WHEN category.is_missing_document THEN 1 ELSE 0 END AS missing_document_blocked
                    FROM stock_picking sp
                    LEFT JOIN audit_error_category category ON category.id = sp.audit_error_category_id
                    WHERE sp.audit_review_count > 0 OR sp.audit_rejection_count > 0

                    UNION ALL

                    SELECT
                        mp.company_id,
                        mp.audit_responsible_user_id AS responsible_user_id,
                        mp.audit_error_category_id AS error_category_id,
                        mp.audit_state,
                        mp.audit_last_rejection_date AS rejection_date,
                        mp.audit_re_review_requested_date AS re_review_requested_date,
                        mp.audit_correction_time_hours AS correction_time_hours,
                        mp.audit_corrected_within_sla AS corrected_within_sla,
                        mp.audit_first_pass AS first_pass,
                        (
                            mp.audit_review_state = 'accepted_after_correction'
                            OR (mp.audit_state = 'approved' AND mp.audit_rejection_count > 0)
                        ) AS accepted_after_correction,
                        CASE WHEN mp.audit_rejection_count > 0 THEN 1 ELSE 0 END AS rejected_transactions,
                        CASE WHEN category.is_missing_document THEN 1 ELSE 0 END AS missing_document_blocked
                    FROM mrp_production mp
                    LEFT JOIN audit_error_category category ON category.id = mp.audit_error_category_id
                    WHERE mp.audit_review_count > 0 OR mp.audit_rejection_count > 0

                    UNION ALL

                    SELECT
                        po.company_id,
                        po.audit_responsible_user_id AS responsible_user_id,
                        po.audit_error_category_id AS error_category_id,
                        po.audit_state,
                        po.audit_last_rejection_date AS rejection_date,
                        po.audit_re_review_requested_date AS re_review_requested_date,
                        po.audit_correction_time_hours AS correction_time_hours,
                        po.audit_corrected_within_sla AS corrected_within_sla,
                        po.audit_first_pass AS first_pass,
                        (
                            po.audit_review_state = 'accepted_after_correction'
                            OR (po.audit_state = 'approved' AND po.audit_rejection_count > 0)
                        ) AS accepted_after_correction,
                        CASE WHEN po.audit_rejection_count > 0 THEN 1 ELSE 0 END AS rejected_transactions,
                        CASE WHEN category.is_missing_document THEN 1 ELSE 0 END AS missing_document_blocked
                    FROM purchase_order po
                    LEFT JOIN audit_error_category category ON category.id = po.audit_error_category_id
                    WHERE po.audit_review_count > 0 OR po.audit_rejection_count > 0
                ),
                company_stats AS (
                    SELECT
                        source.company_id,
                        COUNT(*) AS total_reviewed_transactions,
                        SUM(CASE WHEN source.first_pass THEN 1 ELSE 0 END) AS passed_first_time,
                        SUM(source.rejected_transactions) AS not_passed,
                        SUM(CASE WHEN source.accepted_after_correction THEN 1 ELSE 0 END) AS accepted_after_correction,
                        SUM(CASE WHEN source.audit_state = 'pending_re_review' THEN 1 ELSE 0 END) AS pending_re_review,
                        AVG(source.correction_time_hours) FILTER (
                            WHERE source.rejection_date IS NOT NULL
                              AND source.re_review_requested_date IS NOT NULL
                        ) AS average_correction_time_hours,
                        SUM(CASE WHEN source.corrected_within_sla THEN 1 ELSE 0 END) AS corrected_within_sla_count,
                        SUM(
                            CASE
                                WHEN source.rejection_date IS NOT NULL
                                 AND source.re_review_requested_date IS NOT NULL
                                THEN 1 ELSE 0
                            END
                        ) AS corrected_transactions_count,
                        SUM(source.missing_document_blocked) AS missing_document_blocked_transactions,
                        100.0 * SUM(source.rejected_transactions)::float / NULLIF(COUNT(*), 0) AS error_rate,
                        100.0 * SUM(CASE WHEN source.first_pass THEN 1 ELSE 0 END)::float / NULLIF(COUNT(*), 0) AS first_pass_rate,
                        100.0 * SUM(CASE WHEN source.accepted_after_correction THEN 1 ELSE 0 END)::float / NULLIF(COUNT(*), 0) AS accepted_after_correction_rate
                    FROM source
                    GROUP BY source.company_id
                ),
                employee_rank AS (
                    SELECT
                        source.company_id,
                        source.responsible_user_id,
                        100.0 * SUM(source.rejected_transactions)::float / NULLIF(COUNT(*), 0) AS error_rate,
                        SUM(source.rejected_transactions) AS rejected_count,
                        ROW_NUMBER() OVER (
                            PARTITION BY source.company_id
                            ORDER BY
                                100.0 * SUM(source.rejected_transactions)::float / NULLIF(COUNT(*), 0) DESC NULLS LAST,
                                SUM(source.rejected_transactions) DESC,
                                source.responsible_user_id
                        ) AS rn
                    FROM source
                    WHERE source.responsible_user_id IS NOT NULL
                    GROUP BY source.company_id, source.responsible_user_id
                ),
                category_rank AS (
                    SELECT
                        source.company_id,
                        source.error_category_id,
                        SUM(source.rejected_transactions) AS rejection_count,
                        ROW_NUMBER() OVER (
                            PARTITION BY source.company_id
                            ORDER BY
                                SUM(source.rejected_transactions) DESC,
                                source.error_category_id
                        ) AS rn
                    FROM source
                    WHERE source.error_category_id IS NOT NULL
                    GROUP BY source.company_id, source.error_category_id
                )
                SELECT
                    ROW_NUMBER() OVER (ORDER BY company_stats.company_id) AS id,
                    company_stats.company_id,
                    company_stats.total_reviewed_transactions,
                    company_stats.passed_first_time,
                    company_stats.not_passed,
                    company_stats.accepted_after_correction,
                    company_stats.pending_re_review,
                    COALESCE(company_stats.average_correction_time_hours, 0.0) AS average_correction_time_hours,
                    CASE
                        WHEN company_stats.corrected_transactions_count > 0
                        THEN 100.0 * company_stats.corrected_within_sla_count::float / company_stats.corrected_transactions_count
                        ELSE 0.0
                    END AS sla_compliance_rate,
                    company_stats.missing_document_blocked_transactions,
                    COALESCE(company_stats.error_rate, 0.0) AS error_rate,
                    COALESCE(company_stats.first_pass_rate, 0.0) AS first_pass_rate,
                    COALESCE(company_stats.accepted_after_correction_rate, 0.0) AS accepted_after_correction_rate,
                    employee_rank.responsible_user_id AS top_employee_id,
                    COALESCE(employee_rank.error_rate, 0.0) AS top_employee_error_rate,
                    category_rank.error_category_id AS top_error_category_id,
                    COALESCE(category_rank.rejection_count, 0) AS top_error_category_count
                FROM company_stats
                LEFT JOIN employee_rank
                    ON employee_rank.company_id = company_stats.company_id
                   AND employee_rank.rn = 1
                LEFT JOIN category_rank
                    ON category_rank.company_id = company_stats.company_id
                   AND category_rank.rn = 1
            )
            """
        )
