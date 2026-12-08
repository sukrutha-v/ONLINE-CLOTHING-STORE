# API Documentation

Base URL: `http://127.0.0.1:5000`. Request bodies are JSON.
Protected routes need the header `Authorization: Bearer <token>` (token comes from login).
The code is in [`Source-Code/app.py`](../Source-Code/app.py).

| Method | Endpoint | Access | Body / query | Purpose |
|---|---|---|---|---|
| POST | /api/register | Public | username, password (6+) | Create customer |
| POST | /api/login | Public | username, password | Get token |
| GET | /api/products | Public | ?search, category, size, colour, max_price | Browse and filter |
| GET | /api/cart | Logged in | | View cart and total |
| PUT | /api/cart/{product_id} | Logged in | quantity (0 removes) | Add, update, remove |
| POST | /api/checkout | Logged in | address, payment: "success" | Place order (payment simulated) |
| GET | /api/orders | Logged in | | History and tracking |
| POST | /api/admin/products | Admin | name, category, size, colour, price, stock | Add product |
| PUT | /api/admin/products/{id}/stock | Admin | stock | Update stock |
| PUT | /api/admin/orders/{id}/status | Admin | Confirmed, Packed, Shipped, Delivered | Update delivery status |
| GET | /api/admin/report | Admin | | Order count and revenue |

Example:

```
POST /api/login
{"username": "abc", "password": "secret1"}
-> 200 {"token": "<token>", "role": "customer"}
```

Error codes: 400 bad input, 401 not logged in, 402 payment failed, 403 not allowed, 404 not found, 409 conflict.
