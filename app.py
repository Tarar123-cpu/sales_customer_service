from flask import Flask, render_template, request, redirect, url_for
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import os

app = Flask(__name__)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///" + os.path.join(BASE_DIR, "db.sqlite3")
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)

# ------------------ DATABASE MODELS ------------------

class Customer(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120))
    phone = db.Column(db.String(50))
    loyalty_points = db.Column(db.Integer, default=0)

class Product(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120))
    price = db.Column(db.Float)
    stock = db.Column(db.Integer)

class Sale(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    customer_id = db.Column(db.Integer)
    sales_rep = db.Column(db.String(120))
    total_amount = db.Column(db.Float)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class SaleItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    sale_id = db.Column(db.Integer)
    product_id = db.Column(db.Integer)
    quantity = db.Column(db.Integer)
    price = db.Column(db.Float)

class Complaint(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    customer_name = db.Column(db.String(120))
    complaint_text = db.Column(db.String(500))
    status = db.Column(db.String(50), default="Received")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class ReturnItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    sale_id = db.Column(db.Integer)
    product_id = db.Column(db.Integer)
    reason = db.Column(db.String(300))
    status = db.Column(db.String(50), default="Pending")

class Inquiry(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    customer_name = db.Column(db.String(120))
    message = db.Column(db.String(400))
    status = db.Column(db.String(50), default="Pending")

# ------------------ ROUTES ------------------

from sqlalchemy import extract, func

@app.route("/")
def dashboard():
    total_sales = db.session.query(func.sum(Sale.total_amount)).scalar() or 0
    pending_inquiries = Inquiry.query.filter_by(status="Pending").count()
    total_complaints = Complaint.query.count()
    total_customers = Customer.query.count()

    # Monthly sales chart
    import calendar
    months = []
    monthly_sales = []
    for month in range(1, 13):
        months.append(calendar.month_abbr[month])
        month_sales = db.session.query(func.sum(Sale.total_amount))\
            .filter(extract('month', Sale.created_at) == month)\
            .scalar() or 0
        monthly_sales.append(month_sales)

    # Complaint status chart
    complaint_statuses = ['Received', 'In Progress', 'Resolved']
    complaint_counts = [Complaint.query.filter_by(status=status).count() for status in complaint_statuses]

    return render_template(
        "dashboard.html",
        total_sales=total_sales,
        pending_complaints=pending_inquiries,
        total_customers=total_customers,
        months=months,
        monthly_sales=monthly_sales,
        complaint_status=complaint_counts
    )


@app.route("/sales", methods=["GET", "POST"])
def sales():
    customers = Customer.query.all()
    products = Product.query.all()

    if request.method == "POST":
        customer_id = request.form["customer_id"]
        sales_rep = request.form["sales_rep"]
        total_amount = 0

        sale = Sale(customer_id=customer_id, sales_rep=sales_rep)
        db.session.add(sale)
        db.session.flush()

        # Add sale items
        for p in products:
            qty = int(request.form.get(f"qty_{p.id}", 0))
            if qty > 0:
                total_amount += p.price * qty
                sale_item = SaleItem(
                    sale_id=sale.id,
                    product_id=p.id,
                    quantity=qty,
                    price=p.price
                )
                db.session.add(sale_item)
                p.stock -= qty

        sale.total_amount = total_amount
        db.session.commit()

        return redirect(url_for("sales"))

    # Fetch sales with products
    sales_data = db.session.query(
        Sale, Customer, SaleItem, Product
    ).join(Customer, Sale.customer_id==Customer.id)\
     .join(SaleItem, SaleItem.sale_id==Sale.id)\
     .join(Product, SaleItem.product_id==Product.id)\
     .all()

    return render_template("sales.html", customers=customers, products=products, sales_data=sales_data)



# ------------------ CUSTOMERS ------------------

@app.route("/customers", methods=["GET", "POST"])
def customers():
    if request.method == "POST":
        name = request.form["name"]
        phone = request.form["phone"]
        customer = Customer(name=name, phone=phone)
        db.session.add(customer)
        db.session.commit()

    customers = Customer.query.all()
    return render_template("customers.html", customers=customers)

# ------------------ COMPLAINTS ------------------

@app.route("/complaints", methods=["GET", "POST"])
def complaints():
    if request.method == "POST":
        name = request.form["name"]
        text = request.form["text"]
        c = Complaint(customer_name=name, complaint_text=text)
        db.session.add(c)
        db.session.commit()
        return redirect(url_for("complaints"))

    complaints = Complaint.query.all()
    return render_template("complaints.html", complaints=complaints)

# ------------------ RETURNS ------------------

@app.route("/returns", methods=["GET", "POST"])
def returns():
    if request.method == "POST":
        sale_id = request.form["sale_id"]
        product_id = request.form["product_id"]
        reason = request.form["reason"]

        r = ReturnItem(sale_id=sale_id, product_id=product_id, reason=reason)
        db.session.add(r)
        db.session.commit()

        return redirect(url_for("returns"))

    returns = ReturnItem.query.all()
    return render_template("returns.html", returns=returns)

# ------------------ INQUIRIES ------------------

@app.route("/inquiries", methods=["GET", "POST"])
def inquiries():
    if request.method == "POST":
        name = request.form["name"]
        msg = request.form["message"]
        q = Inquiry(customer_name=name, message=msg)
        db.session.add(q)
        db.session.commit()

    inquiries = Inquiry.query.all()
    return render_template("inquiries.html", inquiries=inquiries)

# ------------------ REPORTS ------------------

@app.route("/reports")
def reports():
    sales = Sale.query.all()
    complaints = Complaint.query.all()
    inquiries = Inquiry.query.all()
    return render_template("reports.html",
                           sales=sales,
                           complaints=complaints,
                           inquiries=inquiries)

# -----------------------------------------------------

if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=True)

