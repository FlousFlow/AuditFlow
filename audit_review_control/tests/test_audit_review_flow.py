from odoo import Command, fields
from odoo.exceptions import AccessError
from odoo.tests import tagged
from odoo.addons.account.tests.common import AccountTestInvoicingCommon


@tagged("post_install", "-at_install")
class TestAuditReviewFlow(AccountTestInvoicingCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.audit_user_group = cls.env.ref("audit_review_control.group_audit_user")
        cls.audit_reviewer_group = cls.env.ref("audit_review_control.group_audit_reviewer")
        cls.audit_manager_group = cls.env.ref("audit_review_control.group_audit_manager")
        cls.error_category = cls.env.ref("audit_review_control.audit_error_wrong_account")

        cls.responsible_user = cls.env["res.users"].create(
            {
                "name": "Responsible User",
                "login": "audit_responsible_user",
                "password": "audit_responsible_user",
                "group_ids": [
                    Command.link(cls.env.ref("account.group_account_user").id),
                    Command.link(cls.audit_user_group.id),
                ],
            }
        )
        cls.reviewer_user = cls.env["res.users"].create(
            {
                "name": "Reviewer User",
                "login": "audit_reviewer_user",
                "password": "audit_reviewer_user",
                "group_ids": [
                    Command.link(cls.env.ref("account.group_account_manager").id),
                    Command.link(cls.audit_reviewer_group.id),
                ],
            }
        )
        cls.assigned_reviewer_user = cls.env["res.users"].create(
            {
                "name": "Assigned Reviewer User",
                "login": "audit_assigned_reviewer_user",
                "password": "audit_assigned_reviewer_user",
                "group_ids": [
                    Command.link(cls.env.ref("account.group_account_manager").id),
                    Command.link(cls.audit_reviewer_group.id),
                ],
            }
        )
        cls.audit_manager = cls.env["res.users"].create(
            {
                "name": "Audit Manager",
                "login": "audit_manager_user",
                "password": "audit_manager_user",
                "group_ids": [
                    Command.link(cls.env.ref("account.group_account_manager").id),
                    Command.link(cls.audit_manager_group.id),
                ],
            }
        )

    def _create_move(self):
        move = (
            self.env["account.move"]
            .with_user(self.responsible_user)
            .create(
                {
                    "move_type": "in_invoice",
                    "partner_id": self.partner_a.id,
                    "invoice_date": fields.Date.today(),
                    "audit_reviewer_id": self.assigned_reviewer_user.id,
                    "audit_responsible_user_id": self.responsible_user.id,
                    "invoice_line_ids": [
                        Command.create(
                            {
                                "name": "Audit review line",
                                "quantity": 1,
                                "price_unit": 100,
                                "product_id": self.product_a.id,
                            }
                        )
                    ],
                }
            )
        )
        move.action_post()
        return move

    def test_reject_locks_attachments_and_notifies_responsible_user(self):
        move = self._create_move()
        attachment = self.env["ir.attachment"].create(
            {
                "name": "existing-proof.pdf",
                "type": "binary",
                "datas": "dGVzdA==",
                "res_model": move._name,
                "res_id": move.id,
            }
        )

        move.with_user(self.reviewer_user).action_audit_submit_for_review()
        self.env["audit.reject.wizard"].with_user(self.reviewer_user).create(
            {
                "res_model": move._name,
                "res_id": move.id,
                "rejection_comment": "Wrong GL mapping",
                "error_category_id": self.error_category.id,
            }
        ).action_confirm_rejection()
        move.invalidate_recordset()
        attachment.invalidate_recordset()

        self.assertEqual(move.audit_state, "rejected_correction_allowed")
        self.assertTrue(attachment.audit_locked)
        self.assertEqual(move.audit_error_category_id, self.error_category)
        self.assertTrue(
            self.env["mail.activity"].search_count(
                [
                    ("res_model", "=", move._name),
                    ("res_id", "=", move.id),
                    ("user_id", "=", self.responsible_user.id),
                ]
            )
        )
        with self.assertRaises(AccessError):
            attachment.with_user(self.responsible_user).unlink()

    def test_responsible_user_can_correct_and_request_rereview(self):
        move = self._create_move()
        move.with_user(self.reviewer_user).action_audit_submit_for_review()
        self.env["audit.reject.wizard"].with_user(self.reviewer_user).create(
            {
                "res_model": move._name,
                "res_id": move.id,
                "reason": "Correction needed",
                "error_category_id": self.error_category.id,
            }
        ).action_confirm_rejection()

        move.with_user(self.responsible_user).action_audit_return_to_draft()
        move.with_user(self.responsible_user).write({"ref": "Corrected Ref"})
        self.env["ir.attachment"].with_user(self.responsible_user).create(
            {
                "name": "new-support.pdf",
                "type": "binary",
                "datas": "bmV3",
                "res_model": move._name,
                "res_id": move.id,
            }
        )
        with self.assertRaises(AccessError):
            move.with_user(self.responsible_user).write({"audit_state": "approved"})

        move.with_user(self.responsible_user).action_request_re_review()
        move.invalidate_recordset()
        self.assertEqual(move.audit_state, "pending_re_review")
        self.assertTrue(
            self.env["mail.activity"].search_count(
                [
                    ("res_model", "=", move._name),
                    ("res_id", "=", move.id),
                    ("user_id", "=", self.reviewer_user.id),
                ]
            )
        )
        self.assertFalse(
            self.env["mail.activity"].search_count(
                [
                    ("res_model", "=", move._name),
                    ("res_id", "=", move.id),
                    ("user_id", "=", self.assigned_reviewer_user.id),
                    ("summary", "=", "Corrected transaction needs re-review"),
                ]
            )
        )

    def test_manager_can_delete_locked_attachment_with_reason_and_report_metrics_exist(self):
        move = self._create_move()
        attachment = self.env["ir.attachment"].create(
            {
                "name": "delete-me.pdf",
                "type": "binary",
                "datas": "ZGF0YQ==",
                "res_model": move._name,
                "res_id": move.id,
            }
        )
        move.with_user(self.reviewer_user).action_audit_submit_for_review()
        self.env["audit.reject.wizard"].with_user(self.reviewer_user).create(
            {
                "res_model": move._name,
                "res_id": move.id,
                "reason": "Wrong account",
                "error_category_id": self.error_category.id,
            }
        ).action_confirm_rejection()

        self.env["audit.attachment.delete.wizard"].with_user(self.audit_manager).create(
            {
                "res_model": move._name,
                "res_id": move.id,
                "attachment_id": attachment.id,
                "reason": "Tampered file replaced by manager",
            }
        ).action_delete_attachment()

        self.assertFalse(attachment.exists())
        move.with_user(self.responsible_user).action_audit_return_to_draft()
        move.with_user(self.responsible_user).action_request_re_review()
        move.with_user(self.reviewer_user).action_audit_approve()
        self.env.flush_all()
        move.invalidate_recordset()

        report_row = self.env["audit.performance.report"].sudo().search(
            [("res_model", "=", move._name), ("res_id", "=", move.id)],
            limit=1,
        )
        self.assertTrue(report_row)
        self.assertEqual(report_row.accepted_after_correction, 1)
        self.assertGreaterEqual(report_row.error_rate, 100.0)

    def test_dashboard_kpis_available(self):
        move = self._create_move()
        move.with_user(self.reviewer_user).action_audit_submit_for_review()
        self.env["audit.reject.wizard"].with_user(self.reviewer_user).create(
            {
                "res_model": move._name,
                "res_id": move.id,
                "reason": "Missing support",
                "error_category_id": self.env.ref("audit_review_control.audit_error_missing_supporting_document").id,
            }
        ).action_confirm_rejection()
        move.with_user(self.responsible_user).action_audit_return_to_draft()
        move.with_user(self.responsible_user).action_request_re_review()
        move.with_user(self.reviewer_user).action_audit_approve()
        self.env.flush_all()

        dashboard = self.env["audit.performance.dashboard"].sudo().search(
            [("company_id", "=", self.env.company.id)],
            limit=1,
        )
        self.assertTrue(dashboard)
        self.assertGreaterEqual(dashboard.total_reviewed_transactions, 1)
        self.assertGreaterEqual(dashboard.accepted_after_correction, 1)
        self.assertGreaterEqual(dashboard.missing_document_blocked_transactions, 1)
