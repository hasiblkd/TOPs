# API Endpoint Specification — E-Commerce Backend

**Base URL:** `/api/v1/`  
**Authentication Header:** `Authorization: Bearer <access_token>`

---

## 1. Authentication & Accounts (`/api/v1/auth/` & `/api/v1/accounts/`)

| Method | Endpoint | Auth | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/auth/register/` | Public | Register a new user (Django default `User`) |
| `POST` | `/api/v1/auth/login/` | Public | Obtain JWT `access` and `refresh` tokens |
| `POST` | `/api/v1/auth/token/refresh/` | Public | Refresh JWT `access` token |
| `POST` | `/api/v1/auth/logout/` | JWT | Blacklist `refresh` token |
| `GET/PATCH` | `/api/v1/accounts/profile/` | JWT | View or update authenticated user's profile |
| `GET/POST` | `/api/v1/accounts/addresses/` | JWT | List or create user's shipping addresses |
| `GET/PATCH/DELETE` | `/api/v1/accounts/addresses/{id}/` | JWT | Retrieve, update, or delete own address |

---

## 2. Catalog (`/api/v1/catalog/`)

| Method | Endpoint | Auth | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/catalog/categories/` | Public | List active categories |
| `POST` | `/api/v1/catalog/categories/` | Admin | Create category |
| `GET/PATCH/DELETE` | `/api/v1/catalog/categories/{slug}/` | Public (GET) / Admin | View, update, or delete category |
| `GET` | `/api/v1/catalog/products/` | Public | List active products (filter, search, sort, paginate) |
| `POST` | `/api/v1/catalog/products/` | Admin | Create product |
| `GET/PATCH/DELETE` | `/api/v1/catalog/products/{slug}/` | Public (GET) / Admin | View, update, or delete product |

---

## 3. Shopping Cart (`/api/v1/cart/`)

| Method | Endpoint | Auth | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/cart/` | JWT | Retrieve current user's cart with items and computed totals |
| `POST` | `/api/v1/cart/items/` | JWT | Add a product to cart (`product_id`, `quantity`) |
| `PATCH` | `/api/v1/cart/items/{id}/` | JWT | Update cart item quantity |
| `DELETE` | `/api/v1/cart/items/{id}/` | JWT | Remove item from cart |
| `DELETE` | `/api/v1/cart/clear/` | JWT | Remove all items from cart |

---

## 4. Orders (`/api/v1/orders/`)

| Method | Endpoint | Auth | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/orders/checkout/` | JWT | Create `PENDING` order from cart + selected `address_id` |
| `GET` | `/api/v1/orders/` | JWT | List current user's orders (Admin sees all) |
| `GET` | `/api/v1/orders/{order_number}/` | JWT | View order detail (owner or Admin) |
| `POST` | `/api/v1/orders/{order_number}/cancel/` | JWT | Cancel a `PENDING` order |
| `PATCH` | `/api/v1/orders/{order_number}/status/` | Admin | Update fulfillment status (`PROCESSING`, `SHIPPED`, `DELIVERED`) |

---

## 5. Payments — Razorpay (`/api/v1/payments/`)

| Method | Endpoint | Auth | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/payments/create-order/` | JWT | Create Razorpay order for a `PENDING` order |
| `POST` | `/api/v1/payments/verify/` | JWT | Verify Razorpay payment signature & mark order `PAID` |
| `POST` | `/api/v1/payments/webhook/` | Razorpay Signature | Handle asynchronous Razorpay webhook events |
| `GET` | `/api/v1/payments/` | JWT | List payment records for current user's orders |

---

## 6. API Documentation (`/api/schema/` & `/api/docs/`)

| Method | Endpoint | Auth | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/schema/` | Public | OpenAPI 3.0 schema JSON/YAML |
| `GET` | `/api/docs/` | Public | Interactive Swagger UI |
