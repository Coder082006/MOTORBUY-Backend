# Codex Prompt: Link Frontend To Motorbuy CRM Django Backend

You are working in a separate VS Code window on the frontend for the Motorbuy CRM. Link the frontend to the existing Django REST Framework backend described below. Read the frontend codebase first, then implement API integration using the project's existing frontend patterns.

Backend base URL during local development:

```text
http://127.0.0.1:8000/api/
```

Auth model:

- Backend uses JWT via `rest_framework_simplejwt`.
- Login endpoint is `POST /api/auth/login/` with `{ "username": "...", "password": "..." }`.
- Successful login returns `{ access, refresh, user }`.
- Send authenticated requests with `Authorization: Bearer <access>`.
- Refresh endpoint is `POST /api/auth/token/refresh/` with `{ "refresh": "..." }`.
- Logout endpoint is `POST /api/auth/logout/` with `{ "refresh": "..." }`; it blacklists the refresh token.
- Current user endpoint is `GET/PUT /api/auth/profile/`.
- Admin-only staff creation is `POST /api/auth/register/`.

Backend structure:

- `motorbuy/motorbuy/settings.py`: global settings, installed apps, JWT, CORS, SQLite, media files.
- `motorbuy/motorbuy/urls.py`: mounts every app under `/api/`.
- `users`: custom user model, auth endpoints, role permissions.
- `customers`: customer CRM records.
- `inventory`: motorbike model templates and physical bikes in stock.
- `sales`: leads and confirmed sales; creating a sale marks the motorbike as `sold`.
- `financing`: loan applications, payments, M-Pesa STK push/callback.
- `advertising`: ad campaign tracking.
- `marketing`: SMS campaigns and promotions.
- `service`: service records and spare parts.
- `reports`: dashboard/report aggregate endpoints for frontend charts.

Important enums:

- User roles: `admin`, `sales`, `financing`, `advertising`, `marketing`, `service`.
- Customer status: `prospect`, `active`, `inactive`.
- Customer type: `individual`, `business`.
- Motorbike status: `available`, `reserved`, `sold`, `service`.
- Lead stage: `inquiry`, `showroom_visit`, `test_ride`, `negotiation`, `closed_won`, `closed_lost`.
- Sale payment method: `cash`, `mpesa`, `installment`, `bank_transfer`.
- Loan status: `pending`, `approved`, `rejected`, `active`, `completed`, `defaulted`.
- Payment status: `pending`, `confirmed`, `failed`.
- Payment method: `mpesa`, `cash`, `bank_transfer`.
- Ad platform: `facebook`, `instagram`, `google`, `tv`, `radio`, `newspaper`, `billboard`, `whatsapp`, `other`.
- Campaign status: `draft`, `active`, `paused`, `completed`.
- SMS status: `draft`, `scheduled`, `sent`, `failed`.
- Promotion status: `active`, `expired`, `upcoming`.
- Service type: `routine`, `repair`, `warranty`, `inspection`.
- Service status: `received`, `diagnosing`, `in_progress`, `waiting_parts`, `completed`, `delivered`.

API endpoints:

```text
POST   /api/auth/login/
POST   /api/auth/logout/
POST   /api/auth/register/
POST   /api/auth/token/refresh/
GET    /api/auth/profile/
PUT    /api/auth/profile/
POST   /api/auth/change-password/
GET    /api/users/
GET    /api/users/<id>/
PUT    /api/users/<id>/
DELETE /api/users/<id>/

GET    /api/customers/?status=&search=&ordering=
POST   /api/customers/
GET    /api/customers/<id>/
PUT    /api/customers/<id>/
DELETE /api/customers/<id>/

GET    /api/inventory/models/
POST   /api/inventory/models/
GET    /api/inventory/?status=&brand=&search=&ordering=
POST   /api/inventory/
GET    /api/inventory/<id>/
PUT    /api/inventory/<id>/
DELETE /api/inventory/<id>/

GET    /api/sales/leads/?stage=&assigned_to=&search=&ordering=
POST   /api/sales/leads/
GET    /api/sales/leads/<id>/
PUT    /api/sales/leads/<id>/
DELETE /api/sales/leads/<id>/
GET    /api/sales/?payment_method=
POST   /api/sales/
GET    /api/sales/<id>/
PUT    /api/sales/<id>/

GET    /api/financing/loans/?status=&customer=
POST   /api/financing/loans/
GET    /api/financing/loans/<id>/
PUT    /api/financing/loans/<id>/
GET    /api/financing/payments/?loan=
POST   /api/financing/payments/
POST   /api/financing/mpesa/stk-push/
POST   /api/financing/mpesa/callback/

GET    /api/advertising/campaigns/?status=&platform=&search=&ordering=
POST   /api/advertising/campaigns/
GET    /api/advertising/campaigns/<id>/
PUT    /api/advertising/campaigns/<id>/
DELETE /api/advertising/campaigns/<id>/

GET    /api/marketing/sms/?status=
POST   /api/marketing/sms/
GET    /api/marketing/sms/<id>/
PUT    /api/marketing/sms/<id>/
POST   /api/marketing/sms/<id>/send/
GET    /api/marketing/promotions/?status=
POST   /api/marketing/promotions/
GET    /api/marketing/promotions/<id>/
PUT    /api/marketing/promotions/<id>/
DELETE /api/marketing/promotions/<id>/

GET    /api/service/records/?status=&service_type=&technician=&search=&ordering=
POST   /api/service/records/
GET    /api/service/records/<id>/
PUT    /api/service/records/<id>/
GET    /api/service/spare-parts/?service_record=&search=&ordering=
POST   /api/service/spare-parts/
GET    /api/service/spare-parts/<id>/
PUT    /api/service/spare-parts/<id>/
DELETE /api/service/spare-parts/<id>/

GET    /api/reports/dashboard/
GET    /api/reports/sales/?year=&month=
GET    /api/reports/inventory/
GET    /api/reports/financing/
GET    /api/reports/advertising/
GET    /api/reports/marketing/
```

Pagination:

- List endpoints use DRF `PageNumberPagination` with page size 20.
- Expect list responses like `{ count, next, previous, results }`.

Frontend implementation request:

1. Create or update a central API client for this backend.
2. Add JWT token persistence, automatic `Authorization` headers, refresh-token handling, and logout behavior.
3. Build typed API functions/services for every module above.
4. Wire existing frontend screens/forms/tables/charts to these endpoints.
5. Use the report endpoints for dashboard cards and chart data.
6. Respect backend enum values exactly when sending form payloads.
7. Handle validation errors from DRF: field errors are returned as objects, generic errors usually use `detail`.
8. For file/image fields such as `profile_picture` and bike/customer images, use `multipart/form-data`.
9. Keep frontend changes consistent with the existing frontend architecture and styling.

Before finishing, run the frontend tests/build/lint available in the frontend project and note any backend URL environment variable that must be set.
