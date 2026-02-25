from flask import Flask, render_template, request, redirect, session
import sqlite3

app = Flask(__name__)
app.secret_key = "supersecretkey"   # REQUIRED for login sessions


# ---------------- DATABASE ----------------
def get_db():
    return sqlite3.connect("shop.db")


# ---------------- LOGIN ----------------
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        if username == 'admin' and password == 'admin123':
            session['admin'] = True
            return redirect('/')
        else:
            return render_template('login.html', error="Invalid credentials")

    return render_template('login.html')


@app.route('/logout')
def logout():
    session.pop('admin', None)
    return redirect('/login')


# ---------------- DASHBOARD ----------------
@app.route('/')
def home():
    if not session.get('admin'):
        return redirect('/login')

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM products")
    total_products = cursor.fetchone()[0]

    cursor.execute("SELECT SUM(quantity) FROM products")
    total_stock = cursor.fetchone()[0] or 0

    cursor.execute("SELECT SUM(price * quantity) FROM products")
    inventory_value = cursor.fetchone()[0] or 0

    conn.close()

    return render_template(
        'index.html',
        total_products=total_products,
        total_stock=total_stock,
        inventory_value=inventory_value
    )


# ---------------- ADD PRODUCT ----------------
@app.route('/add', methods=['GET', 'POST'])
def add():
    if not session.get('admin'):
        return redirect('/login')

    if request.method == 'POST':
        name = request.form['name']
        price = request.form['price']
        quantity = request.form['quantity']

        if not name or not price or not quantity:
            return "All fields are required"

        conn = get_db()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO products (name, price, quantity) VALUES (?, ?, ?)",
            (name, price, quantity)
        )
        conn.commit()
        conn.close()

        return redirect('/view')

    return render_template('add.html')


# ---------------- VIEW PRODUCTS ----------------
@app.route('/view')
def view():
    if not session.get('admin'):
        return redirect('/login')

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM products")
    products = cursor.fetchall()
    conn.close()

    return render_template('view.html', products=products)


# ---------------- EDIT PRODUCT ----------------
@app.route('/edit/<int:id>', methods=['GET', 'POST'])
def edit(id):
    if not session.get('admin'):
        return redirect('/login')

    conn = get_db()
    cursor = conn.cursor()

    if request.method == 'POST':
        name = request.form['name']
        price = request.form['price']
        quantity = request.form['quantity']

        cursor.execute(
            "UPDATE products SET name=?, price=?, quantity=? WHERE id=?",
            (name, price, quantity, id)
        )
        conn.commit()
        conn.close()
        return redirect('/view')

    cursor.execute("SELECT * FROM products WHERE id=?", (id,))
    product = cursor.fetchone()
    conn.close()

    return render_template('edit.html', product=product)


# ---------------- DELETE PRODUCT ----------------
@app.route('/delete/<int:id>')
def delete(id):
    if not session.get('admin'):
        return redirect('/login')

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM products WHERE id=?", (id,))
    conn.commit()
    conn.close()

    return redirect('/view')


# ---------------- SELL PRODUCT ----------------
@app.route('/sell/<int:id>', methods=['GET', 'POST'])
def sell(id):
    if not session.get('admin'):
        return redirect('/login')

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM products WHERE id=?", (id,))
    product = cursor.fetchone()

    if not product:
        conn.close()
        return "Product not found"

    if request.method == 'POST':
        qty = int(request.form['quantity'])

        if qty <= 0:
            conn.close()
            return "Invalid quantity"

        if qty > product[3]:
            conn.close()
            return "Not enough stock"

        total = qty * product[2]

        cursor.execute(
            "INSERT INTO sales (product_id, quantity_sold, total_price) VALUES (?, ?, ?)",
            (id, qty, total)
        )

        cursor.execute(
            "UPDATE products SET quantity=? WHERE id=?",
            (product[3] - qty, id)
        )

        conn.commit()
        conn.close()

        return redirect(f"/bill/{id}/{qty}")

    conn.close()
    return render_template("sell.html", product=product)


# ---------------- BILL ----------------
@app.route('/bill/<int:id>/<int:qty>')
def bill(id, qty):
    if not session.get('admin'):
        return redirect('/login')

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM products WHERE id=?", (id,))
    product = cursor.fetchone()
    conn.close()

    if not product:
        return "Product not found"

    total = qty * product[2]

    return render_template(
        "bill.html",
        product=product,
        qty=qty,
        total=total
    )


# ---------------- SALES HISTORY ----------------
@app.route('/sales')
def sales():
    if not session.get('admin'):
        return redirect('/login')

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT sales.id, products.name, sales.quantity_sold, sales.total_price
        FROM sales
        JOIN products ON sales.product_id = products.id
    """)
    records = cursor.fetchall()
    conn.close()

    return render_template('sales.html', sales=records)


# ---------------- RUN ----------------
if __name__ == '__main__':
    app.run(debug=True)