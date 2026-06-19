# Audit Review & Internal Control Project Documentation

This file is the mandatory project reference for `audit_review_control`.
Read it before continuing implementation work so new code stays aligned with
the product direction.

## Product Identity

- Commercial name: Flous Flow Audit Review & Internal Control
- Odoo Apps listing name: Audit Review Control
- Technical module in this repository: `audit_review_control`
- Target Odoo version: 19.0
- Owner / author: Flous Flow
- Quality target: production-ready Odoo Apps Store module
- Copyright: Copyright (c) 2026 Flous Flow. All rights reserved.
- Website: https://flousflow.com
- Company LinkedIn: https://www.linkedin.com/company/flous-flow/
- Founder LinkedIn: https://www.linkedin.com/in/mohamed-gamal-a83898271
- GitHub organization: https://github.com/FlousFlow
- License: Odoo Proprietary License v1.0 (`OPL-1`)

The original requested technical name was `flous_flow_audit_review`. This
repository already contains `audit_review_control`, so development continues
on the existing module to avoid duplicate audit modules and migration risk.

## Code Intent

The module exists to make internal document review explicit, auditable, and
hard to bypass without controlled manager override. It should protect financial,
stock, and manufacturing workflows by recording reviewer decisions, assigning
correction work to the responsible user, and preserving immutable audit history.
The code should remain focused on Odoo-native ORM workflows and must not collect
external telemetry, download executable code, or hide behavior outside the
documented audit process.

## Safety Rules

- Do not edit Odoo core files.
- Do not change unrelated modules.
- Do not bypass the Odoo ORM.
- Do not hardcode company-specific IDs.
- Do not create unsafe access rules.
- Do not add unnecessary external dependencies.
- Do not use destructive database changes.
- Keep audit history immutable for normal users.
- Keep business workflow overrides minimal and model-specific.

## Current Scope

Initial supported models:

- `account.move`
- `stock.picking`
- `mrp.production`

Existing `purchase.order` support is preserved as a compatible extension, but
new primary work must follow the initial supported models above.

Future candidates:

- `account.payment`
- `purchase.order`
- `sale.order`

## Canonical Audit States

Use `audit_review_state` for the canonical workflow:

- `not_reviewed`: Not Reviewed
- `passed`: Passed
- `not_passed`: Not Passed
- `open_for_correction`: Open for Correction
- `pending_re_review`: Pending Re-review
- `accepted_after_correction`: Accepted After Correction
- `review_invalidated`: Review Invalidated

The legacy `audit_state` field may remain only as a compatibility alias while
existing code and reports are migrated.

## Required Common Fields

The audit mixin should centralize:

- `audit_review_state`
- `audit_reviewed_by_id`
- `audit_reviewed_date`
- `audit_last_reviewer_id`
- `audit_rejection_reason`
- `audit_error_category_id`
- `audit_severity`
- `audit_is_locked`
- `audit_has_rejection_history`
- `audit_log_count`
- `audit_can_review`
- `audit_can_request_re_review`

Existing metric fields may stay if they support reports.

## Workflow

Reviewer flow:

1. Open a supported document.
2. Review it from the single form `Auditing` entrypoint or review wizard.
3. Pass creates an audit log and chatter message.
4. Not Pass requires one visible `Review Comment` field only; do not expose
   separate rejection, review-note, or audit-comment inputs for the same text.
5. Not Pass may store category and severity, creates an audit log, chatter
   message, and activity for the responsible user or document creator.
6. Passing after rejection sets `accepted_after_correction`.
7. Rejecting again keeps previous history and creates a new log.

Responsible user flow:

1. Receives rejection message/activity.
2. Corrects the document if rules allow it.
3. Requests re-review only while the document is open for correction.
4. The last reviewer who actually reviewed/rejected the document receives the
   re-review activity; fall back to the assigned reviewer only when no last
   reviewer is available.

`Request Re-review` must be visible only to the responsible user or creator of
the document after a Not Pass opens it for correction. Reviewer permission alone
must not make this button visible or usable.

Reset/invalidating flow:

- Returning reviewed documents to draft should be controlled.
- Do not expose a separate audit `Return to Draft` button on models that
  already provide an Odoo-native reset-to-draft button; hook the native action
  instead so users see one clear reset path.
- A dedicated audit return button is only acceptable for supported models that
  do not expose a reliable native reset-to-draft action.
- If a review is invalidated, keep history and create a log.
- Audit managers may override only through controlled paths with reasons where
  configured.

## Security Groups

- Audit User: readonly audit visibility.
- Audit Reviewer: can review and request/open correction.
- Audit Manager: reviewer rights plus settings, categories, overrides, and
  reports.

Normal users cannot manually edit audit fields, delete audit logs, or bypass
review methods.

## Phase Plan

Phase 1:

- Align manifest/scaffold.
- Preserve security groups.
- Align audit log, error category, and mixin fields.
- Add/update tests before production behavior changes.

Phase 2:

- Implement `account.move` review workflow, wizard, chatter/activity, locking.

Phase 3:

- Extend the same workflow to `stock.picking` and `mrp.production`.

Phase 4:

- Add/update form ribbons, filters, menus, reports, and settings.

Phase 5:

- Harden reset-to-draft controls, security, and tests.

Phase 6 optional:

- Supporting Documents Validation / Document Gate.

## Current Implementation Status

Completed in this phased upgrade:

- Canonical audit fields and states are available on the shared mixin.
- `account.move`, `stock.picking`, and `mrp.production` inherit the audit mixin.
- Existing `purchase.order` support is preserved.
- Review wizard supports Pass and Not Pass from a single `Auditing` button.
- Rejection comments, severity, optional error categories, chatter messages,
  activities, and immutable audit logs are wired through the mixin.
- Form buttons and status ribbons are available for accounting, stock, and
  manufacturing documents.
- The re-review request action is restricted to the responsible user or creator
  while the document is open for correction.
- Arabic translations are provided in `i18n/ar.po`; Odoo displays translated UI
  labels according to the current user's language.
- Arabic translation files are generated in Odoo-importable PO format with
  module comments and occurrences, including `ar_001.po` for Odoo's Arabic
  language code.
- Odoo Apps metadata is available through `__manifest__.py`,
  `static/description/index.html`, `static/description/icon.png`,
  `doc/index.rst`, `README.md`, `LICENSE`, and `docs/COPYRIGHT.md`.
- Clean installs load documented default audit settings through
  `data/audit_config_parameter_data.xml` and `models/ir_config_parameter.py`.
  The loader only creates missing `ir.config_parameter` keys so chatter
  notifications, activities, locking, comments, supported models, and reset
  controls are enabled without manual setup while existing administrator
  choices are not overwritten during upgrades.
- Audit queues, log filters, settings, and reporting SQL include the primary
  supported models.
- `account.move` native reset-to-draft is controlled and can invalidate reviews.
- `account.move` and `purchase.order` rely on their native Odoo draft reset
  buttons instead of displaying duplicate audit return buttons.
- Static contract tests document the expected module structure.

Deferred:

- Advanced Supporting Documents Validation / Document Gate models and blocking
  rules.

## Verification Rule

Before reporting a phase complete:

- Re-read this file.
- Run available automated checks.
- If Odoo is unavailable, say so and run static checks such as Python compile
  and XML parsing.
- Report what passed, what could not be run, and what remains deferred.
