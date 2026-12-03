# Software Requirements Specification (SRS) — E-Commerce Backend API

## 1. Introduction

### 1.1 Purpose
This document defines the functional and non-functional requirements for a RESTful E-Commerce Backend API built with Django and Django REST Framework (DRF). It serves as the baseline contract for design, implementation, and testing.

### 1.2 Scope
The backend API enables customer registration, JWT-based authentication, product catalog browsing, shopping cart management, order placement, and online payment processing via Razorpay, along with administrative management of products, categories, and orders.

### 1.3 Core Technology Constraints
- **Language & Framework:** Python 3.14, Django, Django REST Framework (DRF)
- **User Model:** Default Django/DRF `User` model (`django.contrib.auth.models.User`)
- **Authentication & Security:** JSON Web Tokens (JWT) via `djangorestframework-simplejwt`
- **Payment Gateway:** Razorpay (`razorpay` Python SDK)
- **Database:** SQLite (local development), PostgreSQL-compatible schema

---

## 2. User Roles & Personas

| Role | Identification (Default `User`) | Capabilities |
| :--- | :--- | :--- |
| **Guest** | Unauthenticated | Register account, login, browse categories and active products |
| **Customer** | `is_authenticated=True`, `is_staff=False` | Manage own profile & shipping addresses, manage own cart, place orders, initiate & verify Razorpay payments, view/cancel own pending orders |
| **Admin / Staff** | `is_staff=True` or `is_superuser=True` | Full CRUD on categories and products, manage inventory/stock, view all orders, update order fulfillment status, view payment records |

---

## 3. Functional Requirements

### FR-1: Authentication & User Management (Default `User` + JWT)
- **FR-1.1 User Registration:** Allow new customers to register with `username`, `email`, `password`, `first_name`, and `last_name` using Django's built-in `User` model with password hashing and validation.
- **FR-1.2 JWT Login:** Authenticate via credentials (`username` & `password`) and return `access` and `refresh` JWT tokens.
- **FR-1.3 Token Refresh & Verify:** Support refreshing expired access tokens using a valid refresh token.
- **FR-1.4 Logout (Token Blacklist):** Support invalidating a refresh token on logout.
- **FR-1.5 Profile & Shipping Addresses:** Authenticated users can view/update their profile details and manage saved shipping addresses.

### FR-2: Product Catalog
- **FR-2.1 Categories:** List all active categories and view category details (Admin can create/update/delete).
- **FR-2.2 Products:** List active products with pagination, search (`name`, `description`), filtering (`category`, price range, availability), and ordering (`price`, `created_at`).
- **FR-2.3 Product Detail:** Retrieve full product details including price, stock count, SKU, category, and image URL.
- **FR-2.4 Admin Inventory Management:** Staff users can create, update, deactivate, or delete products and manage stock quantities.

### FR-3: Shopping Cart
- **FR-3.1 Cart Auto-Provisioning:** Each authenticated customer has a persistent shopping cart.
- **FR-3.2 Add / Update Item:** Add a product to the cart or update item quantity; validate that requested quantity does not exceed available stock.
- **FR-3.3 Remove / Clear Cart:** Remove a specific item or clear the entire cart.
- **FR-3.4 Cart Summary:** Return line items, item subtotals, total items, and computed cart total server-side.

### FR-4: Order Management
- **FR-4.1 Checkout / Create Order:** Convert the customer's cart into an `Order` with `OrderItem` snapshots (preserving product name and unit price at time of purchase) and a shipping address snapshot.
- **FR-4.2 Stock Reservation / Validation:** Verify stock availability inside an atomic database transaction (`transaction.atomic`) at checkout and deduct stock upon successful payment confirmation (or reserve with rollback on failure).
- **FR-4.3 Order History & Detail:** Customers can list and view only their own orders (`IsOwner` permission).
- **FR-4.4 Order Cancellation:** Customers can cancel orders that are still in `PENDING` status; Admins can update order statuses (`PENDING`, `PAID`, `PROCESSING`, `SHIPPED`, `DELIVERED`, `CANCELLED`).

### FR-5: Razorpay Payment Integration
- **FR-5.1 Create Razorpay Order:** For a `PENDING` order belonging to the authenticated user, generate a Razorpay order via the Razorpay Orders API (amount in paise, i.e., `INR * 100`) and return `razorpay_order_id`, `amount`, `currency`, and public `razorpay_key_id`.
- **FR-5.2 Verify Payment Signature:** Accept `razorpay_order_id`, `razorpay_payment_id`, and `razorpay_signature` from the client; verify HMAC-SHA256 signature using the Razorpay Key Secret on the backend.
- **FR-5.3 Payment Finalization:** On valid signature, mark Payment as `CAPTURED`/`SUCCESS`, mark Order as `PAID`, deduct product stock atomically, and clear the customer's cart. On invalid signature, mark Payment as `FAILED` and return `400 Bad Request`.
- **FR-5.4 Razorpay Webhook:** Provide an endpoint to receive Razorpay webhook events (`payment.captured`, `payment.failed`) verified with the webhook secret for asynchronous reliability.

---

## 4. Non-Functional Requirements

- **NFR-1 Security:**
  - All sensitive keys (`SECRET_KEY`, `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET`, `RAZORPAY_WEBHOOK_SECRET`) must be loaded from environment variables (`.env`), never hardcoded.
  - JWT access tokens must be short-lived (e.g., 30 minutes) with refresh token rotation and blacklisting enabled.
  - Strict object-level permissions so users can never access another user's cart, addresses, orders, or payments.
  - Server-side price and total calculations only (never trust client-submitted prices or amounts).
- **NFR-2 Data Integrity:**
  - Use `DecimalField` for all monetary values (`price`, `total_amount`).
  - Wrap checkout and payment confirmation in `django.db.transaction.atomic()` with `select_for_update()` on product stock rows to prevent race conditions.
- **NFR-3 Performance & Usability:**
  - Standard JSON error responses, HTTP status codes, and DRF pagination on list endpoints.
  - Auto-generated OpenAPI/Swagger documentation for frontend integration and testing.
- **NFR-4 Maintainability:**
  - Modular Django app structure (`accounts`, `catalog`, `cart`, `orders`, `payments`) with clean separation of serializers, views, permissions, and service helpers.
