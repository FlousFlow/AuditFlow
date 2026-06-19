# Audit Review Control Requirements

## Mandatory Implementation Reference

Before continuing implementation work, read:

`docs/PROJECT_DOCUMENTATION.md`

That file is the canonical project direction for the current phased upgrade to
Flous Flow Audit Review & Internal Control.

## Copyright

This module is developed for and owned by `Flous Flow`.

## Module Identity

- Module name: `audit_review_control`
- Target version: `Odoo 19`
- Owner / Copyright: `Flous Flow`

## Required Odoo Dependencies

The module depends on the following Odoo modules:

- `mail`
- `account`
- `purchase`

## Supported Business Models In Current Scope

The current implementation supports audit workflow and reporting for:

- `account.move`
- `purchase.order`

## Functional Scope Implemented

### Rejection and correction workflow

- Reviewer can reject a transaction with mandatory error category.
- Responsible user or creator receives an internal activity after rejection.
- Rejected transaction moves to `rejected_correction_allowed`.
- Responsible user can return the transaction to draft for correction.
- Responsible user can submit the corrected transaction using `Request Re-review`.
- Transaction moves to `pending_re_review`.
- Reviewer receives an internal activity for re-review.

### Tamper protection and audit controls

- Normal users cannot delete audited transactions.
- Normal users cannot directly modify protected audit fields.
- Audit notes and audit logs are protected from unauthorized edit or deletion.
- `audit.review.log` is immutable for normal users.
- Attachments existing at rejection time are locked.
- Only Audit Managers can delete locked attachments.
- Locked attachment deletion requires a reason and creates a permanent audit log.
- Exceptional manager actions require a reason and create a permanent log entry.

### Reporting and dashboard

- Employee error rate
- First pass rate
- Accepted after correction count and rate
- Average correction time
- SLA compliance using configurable correction SLA
- Error category and severity analysis
- Reporting by employee, reviewer, category, severity, document model, company, and date
- Dashboard KPIs for review volume and correction performance

## Error Categories Included

- Missing supporting document
- Wrong account
- Wrong tax
- Wrong analytic account/project
- Wrong quantity
- Wrong price
- Document mismatch
- Missing purchase order
- Missing stock receipt
- Manufacturing consumption variance

## Notes

- Current supported models are the models implemented above.
- If you want the same audit workflow extended to additional models such as `stock.picking` or `mrp.production`, that would be a scoped extension on top of this module.
