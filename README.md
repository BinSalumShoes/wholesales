# WholesalePro ERP

A commercial-grade **Wholesale & Inventory Management System** designed for wholesalers, distributors, and hybrid wholesale/retail businesses operating in Tanzania and Zanzibar.

- **Default Currency:** Tanzanian Shillings (`TZS`)
- **Default Timezone:** `Africa/Dar_es_Salaam`
- **Architecture:** Multi-branch, multi-warehouse, multi-tenant business isolation with immutable stock and audit ledgers.

---

## Technology Stack

- **Frontend:** Next.js, React, TypeScript, Tailwind CSS
- **Backend:** Python, Django, Django REST Framework (DRF), SimpleJWT
- **Database:** PostgreSQL
- **Infrastructure:** Docker, Docker Compose, Git & GitHub

---

## Project Folder Structure

```text
wholesalepro-erp/
├── .env.example
├── .gitignore
├── docker-compose.yml
├── README.md
├── backend/
│   ├── manage.py
│   ├── requirements.txt
│   ├── config/
│   │   ├── __init__.py
│   │   ├── settings.py
│   │   ├── urls.py
│   │   └── wsgi.py
│   └── apps/
│       ├── __init__.py
│       ├── core/
│       │   ├── __init__.py
│       │   ├── models.py
│       │   ├── permissions.py
│       │   └── serializers.py
│       └── accounts/
│           ├── __init__.py
│           ├── admin.py
│           ├── models.py
│           ├── permissions.py
│           ├── serializers.py
│           ├── urls.py
│           └── views.py
├── frontend/
│   ├── package.json
│   ├── tsconfig.json
│   ├── next.config.ts
│   └── src/
│       ├── app/
│       │   ├── layout.tsx
│       │   ├── page.tsx
│       │   └── login/
│       │       └── page.tsx
│       ├── lib/
│       │   └── api.ts
│       └── types/
│           └── auth.ts
├── database/
│   └── init/
│       └── 01_extensions.sql
├── documentation/
│   └── architecture.md
└── tests/
    └── backend/
        └── test_auth_isolation.py
