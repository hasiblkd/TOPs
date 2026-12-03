# System Architecture & Database Design

## 1. Modular Django Architecture

The project is organized into focused domain apps under `apps/`:

| App | Responsibility |
| :--- | :--- |
| `apps.accounts` | Registration, JWT login/refresh/logout, profile view/update (uses `django.contrib.auth.models.User`), and `ShippingAddress` CRUD |
| `apps.catalog` | `Category` and `Product` models, filtering, search, pagination, and Admin management |
| `apps.cart` | `Cart` and `CartItem` management for authenticated customers |
| `apps.orders` | `Order` and `OrderItem` creation, price/address snapshotting, status lifecycle, and order history |
| `apps.payments` | `Payment` records, Razorpay order creation, HMAC-SHA256 signature verification, and webhook handling |

---

## 2. Entity-Relationship Diagram (ERD)

```mermaid
erDiagram
    AUTH_USER ||--o{ SHIPPING_ADDRESS : "has many"
    AUTH_USER ||--|| CART : "has one"
    AUTH_USER ||--o{ ORDER : "places"

    CATEGORY ||--o{ PRODUCT : "contains"
    CART ||--o{ CART_ITEM : "contains"
    PRODUCT ||--o{ CART_ITEM : "referenced in"

    ORDER ||--o{ ORDER_ITEM : "contains"
    PRODUCT ||--o{ ORDER_ITEM : "ordered as"
    ORDER ||--o{ PAYMENT : "paid via"

    AUTH_USER {
        int id PK
        string username
        string email
        string password
        string first_name
        string last_name
        bool is_staff
    }

    SHIPPING_ADDRESS {
        int id PK
        int user_id FK
        string full_name
        string phone
        string address_line_1
        string address_line_2
        string city
        string state
        string postal_code
        string country
        bool is_default
    }

    CATEGORY {
        int id PK
        string name
        string slug
        text description
        bool is_active
    }

    PRODUCT {
        int id PK
        int category_id FK
        string name
        string slug
        string sku
        text description
        decimal price
        int stock
        string image
        bool is_active
        datetime created_at
    }

    CART {
        int id PK
        int user_id FK
        datetime updated_at
    }

    CART_ITEM {
        int id PK
        int cart_id FK
        int product_id FK
        int quantity
    }

    ORDER {
        int id PK
        int user_id FK
        string order_number
        string status
        decimal total_amount
        json shipping_address_snapshot
        datetime created_at
    }

    ORDER_ITEM {
        int id PK
        int order_id FK
        int product_id FK
        string product_name
        decimal unit_price
        int quantity
    }

    PAYMENT {
        int id PK
        int order_id FK
        string razorpay_order_id
        string razorpay_payment_id
        string razorpay_signature
        decimal amount
        string currency
        string status
        datetime created_at
    }
```

---

## 3. Razorpay Payment Sequence Flow

```mermaid
sequenceDiagram
    actor Client as Client / Frontend
    participant API as Django DRF API
    participant DB as Database
    participant RZP as Razorpay Gateway

    Client->>API: POST /api/orders/checkout/ (JWT)
    API->>DB: Validate cart & stock, create Order (status=PENDING)
    API-->>Client: 201 Created (order_id, total_amount)

    Client->>API: POST /api/payments/create-order/ (order_id, JWT)
    API->>DB: Fetch PENDING Order & verify ownership
    API->>RZP: client.order.create(amount_paise, currency="INR", receipt)
    RZP-->>API: razorpay_order_id
    API->>DB: Save Payment (status=CREATED, razorpay_order_id)
    API-->>Client: 200 OK (razorpay_order_id, razorpay_key_id, amount)

    Client->>RZP: User completes Checkout UI
    RZP-->>Client: razorpay_payment_id, razorpay_order_id, razorpay_signature

    Client->>API: POST /api/payments/verify/ (JWT + Razorpay payload)
    API->>API: Verify HMAC-SHA256 signature via Razorpay SDK
    alt Signature Valid
        API->>DB: Atomic: Payment=SUCCESS, Order=PAID, Deduct Product Stock, Clear Cart
        API-->>Client: 200 OK (Payment verified)
    else Signature Invalid
        API->>DB: Update Payment=FAILED
        API-->>Client: 400 Bad Request (Verification failed)
    end
```
