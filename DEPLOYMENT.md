# WholesalePro ERP — Production & Deployment Guide

## 1. Architecture Summary
- **Backend:** Django + Django REST Framework + SimpleJWT + PostgreSQL (`apps.core`, `apps.accounts`, `apps.inventory`, `apps.sales`, `apps.purchases`, `apps.expenses`, `apps.parties`, `apps.reports`, `apps.security`).
- **Frontend:** Next.js (App Router) + TypeScript + Tailwind CSS.
- **Concurrency & Ledger Integrity:** Atomic transactions (`transaction.atomic()`), row-level locking (`select_for_update()`), permanent `StockMovement` ledger, Weighted Average Costing (WAC), and immutable `AuditLog` entries.

## 2. Running Automated Tests
From the `backend` directory with your virtual environment active:
```bash
python manage.py test tests
