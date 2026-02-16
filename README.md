

# SmartOrder Demo

**SmartOrder** is a multi-tenant SaaS system for restaurant digital ordering, integrated with **AKANA POS**.

It enables customers to order from their table using QR codes, pay via QRIS (Xendit), and automatically sync transactions to the POS system. The system also includes real-time kitchen monitoring, office dashboards, and payout tracking.

---

## 🚀 Features

### 👤 Customer (Web)
- Scan QR code from table
- Browse menu and add items to cart
- Add notes and quantities
- Pay via QRIS (Xendit)
- View order history and status

### 🍳 Kitchen / Cashier (Internal)
- Secure login for kitchen staff
- Real-time order monitoring (WebSocket + polling fallback)
- Audio notification for new orders
- Print kitchen receipts (thermal printer ready)
- Prevent duplicate printing

### 🏢 Office Dashboard
- Transaction monitoring (read-only)
- Payment status filtering
- AKANA POS sync tracking
- Payout (withdrawal) summary with fee calculation
- QR Code generator for table/location setup
- User & role management (AKANA integrated)

---

## 🧠 Architecture Overview

**Backend:**
- Python Flask
- PostgreSQL (multi-tenant per database)
- Redis (session storage)
- JWT authentication for API
- REST API + WebSocket (real-time kitchen)

**Frontend:**
- Jinja2 templates
- Mobile-first responsive design
- Dark/light dashboard UI

**Integrations:**
- Xendit (QRIS payment)
- AKANA POS (transaction sync)

---

## 🧩 Multi-Tenant Design

Each tenant (restaurant) uses a separate PostgreSQL database.

Flow:
1. User accesses SmartOrder via QR link
2. System resolves tenant DB from master database
3. Requests are executed against the tenant database

This ensures data isolation between restaurants.

---

## 💳 Payment Flow (QRIS)

1. Customer places order
2. System generates QRIS via Xendit
3. Customer pays using e-wallet (GoPay, OVO, DANA, etc.)
4. Webhook updates payment status
5. Order becomes available in kitchen dashboard

---

## 💸 Payout Flow

1. Payment received via QRIS
2. Funds enter clearing period (~2 business days)
3. System reconciles transactions
4. Funds transferred to restaurant account
5. Platform fee (2%) deducted automatically

---

## 🔄 Real-Time Kitchen Monitoring

- WebSocket for live updates
- Polling fallback for reliability
- Audio notifications for new orders
- Print-ready receipt page

---

## 🛠️ Project Structure

```
smart_order_demo/
├── app.py
├── db.py
├── module/
│   ├── auth/
│   ├── tenant/
│   ├── product/
│   ├── order/
│   ├── payment/
│   ├── kitchen/
│   └── office/
├── templates/
│   ├── customer/
│   ├── kitchen/
│   └── office/
├── utils/
└── script.py
```

---

## ⚙️ Environment Variables

Create a `.env` file with:

```
DATABASE_URL=...
REDIS_URL=...
JWT_SECRET_KEY=...
XENDIT_API_KEY=...
MAIL_USERNAME=...
MAIL_FROM=...
```

Sensitive credentials must never be committed to version control.

---

## ▶️ Running the Project

```bash
pip install -r requirements.txt
flask run
```

Open in browser:

```
http://localhost:5000
```

---

## 🧪 Test Script

Quick test script available:

```bash
python script.py
```

Used for testing repository/service functions without running full server.

---

## 🌍 Production Considerations

- Gunicorn for production server
- Caddy server for reverse proxy
- Redis session store
- HTTPS via Cloudflare
- Horizontal scaling ready

---

## 🏢 About

Developed by **PT Medinta Ara Mandiri (Medintara)**

SmartOrder is designed as a **companion system for AKANA POS**, enabling restaurants to adopt digital ordering and cashless payments easily.

---

## 📬 Contact

For demo, partnership, or integration:

- Email: medintaaramandiri@gmail.com
- WhatsApp: +62 812 8795 7985

---

## 📄 License

This project is for demonstration and portfolio purposes.

---

## ⭐ Notes

This project demonstrates:
- Multi-tenant SaaS architecture
- Payment gateway integration
- Real-time system design
- Clean service/repository pattern
- Full-stack production-ready system

---

**Author:** Medi Ginanjar (Software Engineer)