# Software Development Life Cycle (SDLC) Plan — E-Commerce Backend API

**Project:** E-Commerce Backend REST API  
**Tech Stack:** Python 3.14, Django, Django REST Framework (DRF), SimpleJWT, Razorpay  
**Process Model:** Iterative & Gate-Reviewed SDLC (each phase requires stakeholder review and approval before execution)

---

## Phase Overview & Approval Gates

| Phase | Name | Key Deliverables | Gate Status |
| :--- | :--- | :--- | :--- |
| **Phase 1** | **Requirement Analysis & Project Structure** | SDLC Plan, SRS Document, System Architecture & DB Design, API Specification, Base Directory Structure | **Completed & Approved** |
| **Phase 2** | **Environment Setup & Core Configuration** | Virtual environment (`venv`), `requirements.txt`, Django project (`config`), DRF + JWT + Razorpay settings, `.env` configuration | **Completed & Approved** |
| **Phase 3** | **Database Models & Migrations** | Models for `catalog`, `cart`, `orders`, `payments`, and `Address` (linked to Django default `User`), Django Admin registration, initial migrations | **Completed & Approved** |
| **Phase 4** | **Authentication & User Management (JWT)** | Registration, JWT Token Obtain/Refresh/Verify, Logout (token blacklisting), User Profile & Address APIs using default DRF/Django `User` | **Completed & Approved** |
| **Phase 5** | **Catalog, Cart & Order Management APIs** | Category & Product CRUD/filtering/pagination, Cart add/update/remove, Order creation from cart with stock validation & atomic transactions | **Completed (Awaiting Review)** |
| **Phase 6** | **Razorpay Payment Integration** | Create Razorpay Order endpoint, Payment signature verification (`HMAC-SHA256`), Webhook handler, Order status & stock confirmation | Pending Approval |
| **Phase 7** | **Testing, Security Review & OpenAPI Docs** | Unit & integration tests (mocked Razorpay), permission/auth audits, Swagger/ReDoc API docs (`drf-spectacular`) | Pending Approval |
| **Phase 8** | **Final Verification & Handover** | Full test suite run, Postman/API usage guide, deployment checklist | Pending Approval |

---

## Execution Rules
1. **Review Gate:** No code for the next phase is executed until the current phase deliverables are reviewed and approved.
2. **Traceability:** Every API endpoint and model must map back to a requirement ID in [02_SRS_Requirements.md](./02_SRS_Requirements.md).
3. **Security First:** All protected endpoints require valid JWT Bearer tokens; payment verification strictly validates Razorpay signatures server-side before marking orders paid.
