# Tideline - freight route comparison and quotation platform

FastAPI backend + React (Vite) frontend. Customers compare **every** route for a trip, pick one, tick their customs documents and submit a quote.
Admins review, adjust the price, approve or reject, and track shipments. Real e-mail one-time codes are used for every sign-in (no demo OTP anywhere).

## 1. Run it (about 5 minutes)

**Backend** (Python 3.10+)
```
cd backend
python -m venv venv && venv\Scripts\activate        # Mac/Linux: source venv/bin/activate
pip install -r requirements.txt
copy .env.example .env                               # Mac/Linux: cp .env.example .env   -> then edit .env
uvicorn app.main:app --reload --port 8000
```
**Frontend** (Node 18+), in a second terminal
```
cd frontend
npm install
npm run dev
```
Open http://localhost:5173

## 2. Fill in `backend/.env` (required for sign-in)
| Setting | What to do |
|---|---|
| `JWT_SECRET` | Any long random text |
| `ADMIN_INITIAL_PASSWORD` | Password of the main admin (`MAIN_ADMIN_EMAIL`, default tideline.ai@gmail.com). Only used the first time the database is created |
| E-mail | **Needed for OTP.** Easiest: Gmail SMTP. Turn on 2-step verification on the sender account, create an *App password* and put it in `SMTP_PASSWORD`. Or use Brevo / Resend (`EMAIL_PROVIDER=brevo` or `resend` + API key) |
| `GEMINI_API_KEY` | Free key from https://aistudio.google.com/apikey - powers the chatbot and the natural-language quote builder. Without it the chat says it needs a key, and the quote builder falls back to a simple pattern reader |

If e-mail is not set up the app refuses to send codes and says so. It never shows a code on screen.

## 3. Logins
* **Customers**: `/login` - *Create account* (e-mail, password, company, phone) -> code by e-mail -> in. Later: e-mail + password -> code by e-mail.
* **Admin**: `/admin/login`. One main admin (`tideline.ai@gmail.com`). The main admin adds more admins on **People**; each new admin is e-mailed a temporary password and then signs in with an e-mail code.

## 4. What is inside
**Customer** (left menu): Home, New Quote (3 steps), My Quotes (status timeline, cancel, quote again, PDF), Track Shipment (Ordered > Shipped / In Transit > Out for Delivery > Delivered, plus exceptions), Weather Check, Help, My Profile, notification bell, floating Gemini assistant with context chips.
* All routes for the trip in one table with badges (Best overall, Cheapest, Fastest, Lowest CO2, Lowest risk), difference vs best, a plain-words "why the best is ranked first", and sort buttons (sorting never changes the recommendation).
* Leaflet map of every route (chosen one highlighted), clickable transshipment hubs with estimated port congestion and weather.
* Carbon footprint on every quote, optional Green Offset (default $15 per tonne CO2).
* Customs checklist (Commercial Invoice, Packing List, Certificate of Origin, HS code) that clears warnings. Restricted cargo cannot be cleared by documents.
* Branded PDF for approved quotes with cost breakdown, carbon certificate, customs checklist and a QR code that opens `/verify`.

**Admin** (left menu): Dashboard (status cards, **monthly revenue chart**, sustainability widget), Requests (search/filter, CSV export, price simulator, ready-made remarks, approve/reject with e-mail to the customer, tracking updates, audit trail), Pricing (global or per-route profit margin and surcharges with an effect preview, optional write-back to `pricing.csv`, Green Offset rate, quote validity, announcement bar), People, **Database** (browse, search, add, edit and delete rows in every table and in routes / pricing / weather / customs; checked before saving, every change logged, CSV export, full backup zip for the main admin), Agent Health (Route, Pricing, Margin, Customs, Weather agents plus e-mail / Gemini / database / map / PDF), Activity Log.

Customers never see our cost or profit. Prices are always recalculated on the server.

## 5. Data and agents
`backend/app/data`: `routes.csv`, `weather.csv`, `customs.csv`, `pricing.csv`.
* `customs.csv` in your upload was cut off at row C2048; `python generate_customs.py` completes it to 3,900 rows (650 routes x 6 cargos) and keeps your original rows untouched.
* `pricing.csv` (new) follows the Milestone 2 layout and is made by `python generate_pricing.py`. Margin is a share of the selling price: selling = cost / (1 - margin).
* Route score = Transit 40% + Distance 25% + Stops 35% (0-100). `python validate_data.py` checks that all files line up.

## 6. Honest limits
* Sea lanes are **estimated** from a waypoint graph (Suez, Malacca, Cape, Panama...). The `distance_nm` values in `routes.csv` are teaching data and do not match real geography, so a drawn lane's length differs from them. Routes that share a lane are drawn identically and the app says so.
* Port congestion is a repeatable **estimate**, not live data. Weather comes from `weather.csv`.
* CO2 = distance x 0.045 kg per container-km + 0.02 t per stop (editable in `quotation_service.py`).
* Document "upload" only records that the customer has the document. It is not a legal compliance check.
* AIS is not included (removed as requested).

## 7. Try it with sample data (optional)
`python seed_sample_data.py` adds clearly fake customers (`@sample.tideline.test`) and about 36 quotes so the charts have something to show. Delete `tideline.db` to remove them.

## 8. Tests
`python tests/test_flow.py` runs the whole flow (sign-up, OTP, compare, quote, approve, PDF, tracking, margins, admins) with e-mail captured in memory.

## Tideline Project Screenshots

### Home Page
![Home Page](screenshots/home.png)

### Admin Dashboard
![Admin Dashboard](screenshots/admin.png)

### Quotation Page
![Quotation Page](screenshots/quote.png)

### Route Comparison
![Route Comparison](screenshots/routes.png)
