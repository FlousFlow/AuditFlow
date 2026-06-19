Audit Review Control
====================

Audit Review Control adds an internal audit workflow to Odoo 19 documents.

Supported Documents
-------------------

* Accounting entries and invoices
* Stock pickings
* Manufacturing orders
* Purchase orders as a compatible extension

Workflow
--------

Reviewers use the single ``Auditing`` entrypoint to pass or reject a document.
Rejected documents are opened for correction, assigned to the responsible user,
and can be submitted back through ``Request Re-review`` only by the responsible
user or creator.

Audit Evidence
--------------

The module records immutable audit logs, rejection comments, severity, optional
error categories, chatter messages, activities, and audit notes.

Ownership
---------

Copyright (c) 2026 Flous Flow. All rights reserved.

