# Django & DRF E-Commerce Backend API

A modular, production-structured E-Commerce REST API built with **Django**, **Django REST Framework**, **JWT (`SimpleJWT`)**, and **Razorpay** payments, following an SDLC gate-reviewed workflow.

## Project Structure

```text
E-commerce/
├── docs/
│   ├── 01_SDLC_Plan.md
│   ├── 02_SRS_Requirements.md
│   ├── 03_System_Architecture_and_DB_Design.md
│   └── 04_API_Specification.md
├── config/                     # Django project configuration & root URLs
│   └── settings/               # Environment-split settings (base, dev, prod)
├── apps/
│   ├── accounts/               # JWT Auth, User Profile & Shipping Addresses (default User)
│   ├── catalog/                # Categories & Products
│   ├── cart/                   # Shopping Cart & Cart Items
│   ├── orders/                 # Checkout, Orders & Order Items
│   └── payments/               # Razorpay Orders, Signature Verification & Webhooks
├── tests/                      # Integration & API tests
├── media/                      # Uploaded product media
├── .env.example                # Environment variable template
├── .gitignore
└── README.md
```

## Current SDLC Status
- **Phase 1 (Requirements & Structure):** Completed & Approved
- **Phase 2 (Environment Setup & Core Configuration):** Completed & Approved
- **Phase 3 (Database Models & Migrations):** Completed & Approved
- **Phase 4 (Authentication & User Management):** Completed & Approved
- **Phase 5 (Catalog, Cart & Order Management APIs):** Completed — awaiting stakeholder review and approval to begin **Phase 6 (Razorpay Payment Integration)**.
