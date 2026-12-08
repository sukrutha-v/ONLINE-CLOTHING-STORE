# Online Clothing Store

Software Engineering PBL, II B.Tech I Semester, CSE (2026-27).
Vasireddy Venkatadri International Technological University.
Supervisor: Mr. B. Avinash, Assistant Professor.

## Team
- Thottempudi Neha Sai
- Sure Lakshmi Lahari
- Shaik Shaheen
- Sivaratri Venkata Siva Bhramari
- Vadlamudi Sukrutha(Team Leader)

## About
A web-based store where customers browse and order clothing and an administrator manages stock and orders.

## Contents
| Folder | What is inside |
|---|---|
| Documentation | Project report |
| Presentation | Project slides |
| Source-Code | Flask backend, product page, tests |
| API | API documentation |

## Run it
```
cd Source-Code
pip install -r requirements.txt
python app.py
```
Open http://127.0.0.1:5000

To enable the admin account, set the `ADMIN_PASSWORD` environment variable before the first run. The username is `admin`.

Run tests: `python -m unittest`

## Prototype status
- Working: registration, login, product search and filter, cart, checkout, stock update, order status, sales summary.
- The web page shows product browsing and filtering. The other features are used through the API.
- Payment is simulated. No real gateway is connected.
- The database is SQLite for easy setup. The report proposes MySQL.
- Not built yet: staff role, editing and deleting products, customer management, delivery partner integration, deployment.

AI tools were used to help develop the code, API and presentation.
