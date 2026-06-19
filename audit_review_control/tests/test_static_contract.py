import ast
import unittest
from html.parser import HTMLParser
from pathlib import Path
from xml.etree import ElementTree as ET


MODULE_DIR = Path(__file__).resolve().parents[1]


class ImageReferenceParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.images = []

    def handle_starttag(self, tag, attrs):
        if tag == "img":
            self.images.append(dict(attrs))


class TestStaticContract(unittest.TestCase):
    def _read(self, relative_path):
        return (MODULE_DIR / relative_path).read_text(encoding="utf-8")

    def test_project_documentation_declares_canonical_states(self):
        docs = self._read("docs/PROJECT_DOCUMENTATION.md")
        for state in (
            "not_reviewed",
            "passed",
            "not_passed",
            "open_for_correction",
            "pending_re_review",
            "accepted_after_correction",
            "review_invalidated",
        ):
            self.assertIn(state, docs)

    def test_manifest_declares_primary_model_dependencies(self):
        manifest = ast.literal_eval(self._read("__manifest__.py"))
        for dependency in ("mail", "account", "stock", "mrp"):
            self.assertIn(dependency, manifest["depends"])

    def test_manifest_is_ready_for_odoo_apps_listing(self):
        manifest = ast.literal_eval(self._read("__manifest__.py"))
        self.assertLessEqual(len(manifest["name"]), 25)
        self.assertNotIn("Flous Flow", manifest["name"])
        self.assertEqual(manifest["author"], "Flous Flow")
        self.assertEqual(manifest["website"], "https://flousflow.com")
        self.assertEqual(manifest["license"], "OPL-1")
        self.assertIn("description", manifest)

    def test_static_description_assets_are_available(self):
        index_path = MODULE_DIR / "static" / "description" / "index.html"
        icon_path = MODULE_DIR / "static" / "description" / "icon.png"
        self.assertTrue(index_path.exists(), "static/description/index.html is required for Odoo Apps")
        self.assertIn("Audit Review Control", index_path.read_text(encoding="utf-8"))
        self.assertTrue(icon_path.exists(), "static/description/icon.png is required for Odoo Apps")
        self.assertEqual(icon_path.read_bytes()[:8], b"\x89PNG\r\n\x1a\n")

    def test_manifest_declares_odoo_apps_cover_and_gallery(self):
        manifest = ast.literal_eval(self._read("__manifest__.py"))
        images = manifest.get("images", [])
        self.assertTrue(images, "Odoo Apps requires a cover image in manifest['images']")
        self.assertEqual(
            images[0],
            "static/description/images/cover_screenshot.png",
            "The branded cover must be the first Odoo Apps image",
        )
        self.assertTrue(images[0].endswith("_screenshot.png"))
        for image in images:
            image_path = MODULE_DIR / image
            self.assertTrue(image_path.exists(), f"Missing manifest image: {image}")
            self.assertEqual(image_path.read_bytes()[:8], b"\x89PNG\r\n\x1a\n")

    def test_apps_description_references_available_local_images(self):
        parser = ImageReferenceParser()
        parser.feed(self._read("static/description/index.html"))
        self.assertGreaterEqual(len(parser.images), 6)
        for image in parser.images:
            self.assertIn("src", image)
            self.assertTrue(image.get("alt", "").strip())
            src = image["src"]
            self.assertFalse(src.startswith(("http://", "https://", "//")))
            self.assertTrue((MODULE_DIR / "static" / "description" / src).exists())

    def test_apps_description_uses_odoo_store_safe_markup(self):
        source = self._read("static/description/index.html")
        for unsupported in (
            "<!DOCTYPE",
            "<html",
            "<head",
            "<body",
            "<style",
            ":root",
            "var(--",
        ):
            self.assertNotIn(unsupported, source)
        for required_class in (
            'class="oe_container',
            'class="oe_row',
            'class="oe_slogan',
            'class="oe_picture oe_screenshot',
        ):
            self.assertIn(required_class, source)

    def test_apps_description_is_a_well_formed_fragment(self):
        source = self._read("static/description/index.html")
        try:
            ET.fromstring(f"<root>{source}</root>")
        except ET.ParseError as error:
            self.fail(f"Odoo Apps description must be a well-formed fragment: {error}")

    def test_apps_description_uses_encoding_safe_separators(self):
        source = self._read("static/description/index.html")
        self.assertNotIn("·", source)
        self.assertIn("&#183;", source)

    def test_copyright_documentation_identifies_flous_flow(self):
        copyright_source = self._read("docs/COPYRIGHT.md")
        for token in (
            "Copyright (c) 2026 Flous Flow",
            "https://flousflow.com",
            "https://www.linkedin.com/company/flous-flow/",
            "https://www.linkedin.com/in/mohamed-gamal-a83898271",
            "https://github.com/FlousFlow",
        ):
            self.assertIn(token, copyright_source)

    def test_primary_model_extensions_are_imported(self):
        init_source = self._read("models/__init__.py")
        for model_file in ("account_move", "stock_picking", "mrp_production"):
            self.assertIn(f"from . import {model_file}", init_source)

    def test_mixin_exposes_canonical_audit_fields(self):
        mixin_source = self._read("models/audit_review_mixin.py")
        for field_name in (
            "audit_review_state",
            "audit_reviewed_by_id",
            "audit_reviewed_date",
            "audit_last_reviewer_id",
            "audit_rejection_reason",
            "audit_severity",
            "audit_is_locked",
            "audit_has_rejection_history",
            "audit_can_review",
            "audit_can_request_re_review",
        ):
            self.assertIn(field_name, mixin_source)

    def test_audit_log_tracks_required_action_types(self):
        log_source = self._read("models/audit_log.py")
        for action_type in (
            "review_passed",
            "review_rejected",
            "opened_for_correction",
            "re_review_requested",
            "accepted_after_correction",
            "rejected_again",
            "review_invalidated",
            "reset_to_draft",
            "lock_override",
        ):
            self.assertIn(action_type, log_source)

    def test_error_category_supports_optional_scope(self):
        category_source = self._read("models/audit_error_category.py")
        self.assertIn("applicable_model", category_source)
        self.assertIn("company_id", category_source)

    def test_default_config_parameters_enable_core_workflow_on_clean_install(self):
        manifest = ast.literal_eval(self._read("__manifest__.py"))
        self.assertIn("data/audit_config_parameter_data.xml", manifest["data"])
        config_source = self._read("data/audit_config_parameter_data.xml")
        config_model_source = self._read("models/ir_config_parameter.py")
        model_init_source = self._read("models/__init__.py")
        self.assertIn('<odoo noupdate="1">', config_source)
        self.assertIn('model="ir.config_parameter"', config_source)
        self.assertIn('name="audit_apply_default_parameters"', config_source)
        self.assertNotIn("<record", config_source)
        self.assertIn("from . import ir_config_parameter", model_init_source)
        self.assertIn("def audit_apply_default_parameters", config_model_source)
        self.assertIn("if key not in existing_keys", config_model_source)
        for key in (
            "audit_review_control.enable_chatter_notifications",
            "audit_review_control.enable_activities",
            "audit_review_control.enable_error_categories",
            "audit_review_control.enable_document_locking",
            "audit_review_control.require_rejection_comment",
        ):
            self.assertIn(key, config_model_source)
        self.assertNotIn('"False"', config_model_source)

    def test_mixin_exposes_phase_2_workflow_methods(self):
        mixin_source = self._read("models/audit_review_mixin.py")
        for method_name in (
            "action_audit_open_review_wizard",
            "action_audit_pass",
            "action_audit_not_pass",
            "action_audit_open_for_correction",
            "action_audit_request_re_review",
            "action_audit_accept_after_correction",
            "action_audit_invalidate_review",
            "_audit_create_log",
            "_audit_get_responsible_user",
            "_audit_check_user_can_review",
            "_audit_check_lock_write",
            "_audit_post_message",
            "_audit_create_activity",
        ):
            self.assertIn(f"def {method_name}", mixin_source)

    def test_review_wizard_supports_pass_and_not_pass_results(self):
        wizard_source = self._read("wizard/audit_reject_wizard.py")
        self.assertIn("result = fields.Selection", wizard_source)
        self.assertIn('"pass"', wizard_source)
        self.assertIn('"not_pass"', wizard_source)
        self.assertIn("rejection_comment", wizard_source)
        self.assertIn("severity = fields.Selection", wizard_source)
        self.assertIn("action_confirm_review", wizard_source)

    def test_review_wizard_exposes_single_review_comment_field(self):
        wizard_source = self._read("wizard/audit_reject_wizard.py")
        view_source = self._read("wizard/audit_reject_wizard_views.xml")
        self.assertIn('rejection_comment = fields.Text(string="Review Comment")', wizard_source)
        self.assertIn('name="rejection_comment"', view_source)
        self.assertNotIn("review_note = fields.Text", wizard_source)
        self.assertNotIn("audit_comment = fields.Text", wizard_source)
        self.assertNotIn('name="review_note"', view_source)
        self.assertNotIn('name="audit_comment"', view_source)

    def test_review_comment_translates_to_arabic(self):
        for po_path in ("i18n/ar.po", "i18n/ar_001.po"):
            source = self._read(po_path)
            self.assertIn('msgid "Review Comment"', source)
            self.assertIn('msgstr "تعليق المراجعة"', source)
            self.assertNotIn('msgid "Audit Comment"', source)
            self.assertNotIn('msgid "Rejection Comment"', source)

    def test_review_notifications_target_responsible_and_last_reviewer(self):
        mixin_source = self._read("models/audit_review_mixin.py")
        self.assertIn("def _audit_get_re_review_reviewer", mixin_source)

        reject_block = mixin_source.split("def action_audit_not_pass", 1)[1].split(
            "def action_audit_open_for_correction", 1
        )[0]
        self.assertIn("responsible_user = record._audit_get_responsible_user()", reject_block)
        self.assertIn('_("Transaction rejected - correction required")', reject_block)
        self.assertIn("record._audit_create_activity(", reject_block)

        rereview_block = mixin_source.split("def action_audit_request_re_review", 1)[1].split(
            "def action_request_re_review", 1
        )[0]
        self.assertIn("reviewer_user = record._audit_get_re_review_reviewer()", rereview_block)
        self.assertIn('_("Corrected transaction needs re-review")', rereview_block)
        self.assertNotIn("record.audit_reviewer_id,", rereview_block)

    def test_account_move_view_uses_canonical_workflow(self):
        view_source = self._read("views/account_move_views.xml")
        for token in (
            "action_audit_open_review_wizard",
            "action_audit_request_re_review",
            "audit_review_state",
            "audit_can_request_re_review",
            'string="Auditing"',
        ):
            self.assertIn(token, view_source)

    def test_native_reset_forms_do_not_expose_duplicate_audit_return_button(self):
        for view_file in ("views/account_move_views.xml", "views/purchase_order_views.xml"):
            source = self._read(view_file)
            self.assertNotIn("action_audit_return_to_draft", source)
            self.assertNotIn('string="Return to Draft"', source)

    def test_forms_without_native_reset_keep_controlled_audit_return_button(self):
        for view_file in ("views/stock_picking_views.xml", "views/mrp_production_views.xml"):
            source = self._read(view_file)
            self.assertIn("action_audit_return_to_draft", source)
            self.assertIn('string="Return to Draft"', source)

    def test_stock_and_mrp_views_are_declared(self):
        manifest = ast.literal_eval(self._read("__manifest__.py"))
        for view_file in ("views/stock_picking_views.xml", "views/mrp_production_views.xml"):
            self.assertIn(view_file, manifest["data"])

    def test_stock_and_mrp_models_define_responsible_and_reset_hooks(self):
        for model_file in ("models/stock_picking.py", "models/mrp_production.py"):
            source = self._read(model_file)
            self.assertIn("def _audit_get_responsible_user", source)
            self.assertIn("def _audit_reset_to_draft", source)

    def test_stock_and_mrp_views_use_canonical_workflow(self):
        for view_file in ("views/stock_picking_views.xml", "views/mrp_production_views.xml"):
            source = self._read(view_file)
            for token in (
                "action_audit_open_review_wizard",
                "action_audit_request_re_review",
                "audit_review_state",
                "audit_can_request_re_review",
                'string="Auditing"',
            ):
                self.assertIn(token, source)

    def test_supported_forms_expose_single_auditing_entrypoint(self):
        for view_file in (
            "views/account_move_views.xml",
            "views/stock_picking_views.xml",
            "views/mrp_production_views.xml",
            "views/purchase_order_views.xml",
        ):
            source = self._read(view_file)
            self.assertIn('string="Auditing"', source)
            for obsolete_button in (
                'string="Review"',
                'string="Pass"',
                'string="Not Pass"',
                'string="Accept After Correction"',
                'string="Reject Again"',
                'string="Approve"',
                'string="Reject"',
            ):
                self.assertNotIn(obsolete_button, source)

    def test_request_rereview_visibility_is_responsible_only(self):
        mixin_source = self._read("models/audit_review_mixin.py")
        self.assertIn("def _audit_is_current_user_responsible_for_re_review", mixin_source)
        permission_block = mixin_source.split("record.audit_can_request_re_review =")[1].split("\n\n")[0]
        self.assertNotIn("can_review", permission_block)
        self.assertIn("_audit_is_current_user_responsible_for_re_review", permission_block)

    def test_arabic_translation_file_covers_audit_ui(self):
        ar_source = self._read("i18n/ar.po")
        for source_text in (
            'msgid "Auditing"',
            'msgid "Request Re-review"',
            'msgid "Audit Review"',
            'msgid "Not Reviewed"',
            'msgid "Open for Correction"',
        ):
            self.assertIn(source_text, ar_source)

    def test_arabic_po_files_use_odoo_importable_entries(self):
        for po_path in sorted((MODULE_DIR / "i18n").glob("ar*.po")):
            source = po_path.read_text(encoding="utf-8")
            entries = [entry for entry in source.split("\n\n") if entry.strip()]
            translated_entries = [entry for entry in entries if 'msgid ""' not in entry]
            self.assertTrue(translated_entries, f"{po_path.name} has no translation entries")
            for entry in translated_entries:
                self.assertIn("#. module: audit_review_control", entry, f"{po_path.name} has an Odoo-incompatible PO entry")
                self.assertIn("#:", entry, f"{po_path.name} has no Odoo occurrence for a translation entry")

    def test_phase_4_settings_are_available(self):
        settings_source = self._read("models/res_config_settings.py")
        for field_name in (
            "audit_enable_review",
            "audit_enable_chatter_notifications",
            "audit_enable_activities",
            "audit_enable_document_locking",
            "audit_require_rejection_comment",
            "audit_enable_error_categories",
            "audit_enable_severity",
            "audit_enable_account_move",
            "audit_enable_stock_picking",
            "audit_enable_mrp_production",
        ):
            self.assertIn(field_name, settings_source)

    def test_supported_forms_include_status_ribbons(self):
        for view_file in (
            "views/account_move_views.xml",
            "views/stock_picking_views.xml",
            "views/mrp_production_views.xml",
        ):
            source = self._read(view_file)
            for token in ("web_ribbon", "PASS", "NOT PASS", "ACCEPTED", "PENDING", "NOT REVIEWED"):
                self.assertIn(token, source)

    def test_reports_include_stock_and_mrp_sources(self):
        for model_file in ("models/audit_performance_report.py", "models/audit_performance_dashboard.py"):
            source = self._read(model_file)
            self.assertIn("stock_picking", source)
            self.assertIn("mrp_production", source)

    def test_reports_derive_correction_acceptance_from_canonical_state(self):
        for model_file in ("models/audit_performance_report.py", "models/audit_performance_dashboard.py"):
            source = self._read(model_file)
            self.assertIn("audit_review_state = 'accepted_after_correction'", source)

    def test_menu_exposes_required_review_queues(self):
        menu_source = self._read("views/audit_review_menu.xml")
        for token in ("Pending Reviews", "Rejected Documents", "Pending Re-reviews"):
            self.assertIn(token, menu_source)

    def test_audit_log_search_has_core_filters(self):
        log_view_source = self._read("views/audit_log_views.xml")
        for token in ("High Severity", "Critical Errors", "Pending Re-review", "Review Invalidated"):
            self.assertIn(token, log_view_source)

    def test_search_views_do_not_use_legacy_group_expand_attribute(self):
        for path in (MODULE_DIR / "views").glob("*.xml"):
            tree = ET.parse(path)
            for search in tree.findall(".//search"):
                for group in search.findall("group"):
                    self.assertNotIn("expand", group.attrib, f"{path.name} uses unsupported search group expand")
                    self.assertNotIn("string", group.attrib, f"{path.name} uses unsupported search group string")

    def test_phase_5_reset_settings_are_available(self):
        settings_source = self._read("models/res_config_settings.py")
        for field_name in (
            "audit_allow_reset_unreviewed",
            "audit_block_reset_reviewed",
            "audit_reset_invalidates_review",
            "audit_manager_override_allowed",
            "audit_override_reason_required",
        ):
            self.assertIn(field_name, settings_source)

    def test_mixin_contains_reset_control_hooks(self):
        mixin_source = self._read("models/audit_review_mixin.py")
        for method_name in (
            "_audit_review_requires_reset_control",
            "_audit_model_reset_block_param",
            "_audit_check_reset_to_draft_allowed",
            "_audit_after_native_reset_to_draft",
        ):
            self.assertIn(f"def {method_name}", mixin_source)

    def test_account_move_controls_native_reset_to_draft(self):
        source = self._read("models/account_move.py")
        self.assertIn("def button_draft", source)
        self.assertIn("audit_skip_reset_control", source)

    def test_exception_reset_updates_canonical_fields(self):
        source = self._read("wizard/audit_exception_action_wizard.py")
        for token in ("audit_review_state", "audit_rejection_reason", "audit_is_locked"):
            self.assertIn(token, source)


if __name__ == "__main__":
    unittest.main()
