# Deshio Foods Marketplace

A Django + MySQL online store for Deshio banana chips.

## Public customer experience
- Premium storefront with a fixed-size automatic promotional image slider.
- Product catalogue, search, categories and product detail pages.
- Customer registration and login only.
- Shopping cart with quantity controls and stock validation.
- Checkout with delivery address and Cash on Delivery or Razorpay online payment.
- Customer order history and order tracking.
- Products with zero stock display as **Out of stock** and cannot be added to cart.

## Private administrator workspace
- Private sign-in: `/control-room/`
- Private additional administrator registration: `/control-room/register/`
- Multiple administrator accounts are supported. Additional admins must use the invitation code configured in `.env`.
- Manage products, product photos, categories, prices, stock, active status and featured products.
- View and update customer orders and payment status.
- Internal notifications are created for every active administrator when a new order is placed.
- View customers and other administrator accounts.
- No seller/shopkeeper login, registration, dashboard or seller navigation is exposed in the customer website.

## Windows PowerShell setup
1. Extract this ZIP.
2. Open PowerShell in the `DeshioFoods_Marketplace` folder.
3. Create and activate a virtual environment:
   ```powershell
   python -m venv venv
   .\venv\Scripts\Activate.ps1
   ```
4. Install dependencies:
   ```powershell
   pip install -r requirements.txt
   ```
5. Copy `.env.example` to `.env`, then fill in your MySQL app-user credentials, a Django secret key and a private `ADMIN_INVITE_CODE`. Do not share `.env`.
6. Create the database if it does not already exist. Keep your existing database and backup; do not drop or reset it.
7. Run:
   ```powershell
   python manage.py check
   python manage.py migrate --plan
   python manage.py migrate
   python manage.py createsuperuser
   python manage.py runserver
   ```
8. Open `http://127.0.0.1:8000/`.

The first administrator can be created with `createsuperuser`; use the same credentials at `/control-room/`. To register additional administrators, configure `ADMIN_INVITE_CODE` in `.env` and share that code only with trusted administrators.

## Important setup notes
- The ZIP does not include `.env`, local database contents or a virtual environment. Existing uploaded media files found in the supplied project archive are retained.
- Existing Django migrations and application data are retained. One new migration creates the internal admin notification table; run `python manage.py migrate` to apply it.
- Razorpay online checkout requires `RAZORPAY_KEY_ID` and `RAZORPAY_KEY_SECRET`. Use test credentials while testing. COD remains available without Razorpay keys.
- Product/category images uploaded through admin are stored in `media/`; static promotional banner images are included under `static/images/banners/`.
- Do not make unverified nutrition or ingredient claims on the public site.
