
from flask import Flask, render_template, request, redirect, url_for, flash
from config import Config
from models import db, Product
from decimal import Decimal, InvalidOperation

app = Flask(__name__)
app.config.from_object(Config)

db.init_app(app)

with app.app_context():
    db.create_all()



def validate_product_form():
    name = request.form.get("name", "").strip()
    description = request.form.get("description", "").strip()

    if not name:
        return None, "Название товара обязательно."

    if len(name) > 100:
        return None, "Название не должно превышать 100 символов."

    try:
        price = Decimal(request.form.get("price", ""))
        quantity = int(request.form.get("quantity", ""))

        if not price.is_finite() or price <= 0:
            return None, "Цена должна быть положительным числом."

        if quantity < 0:
            return None, "Количество не может быть отрицательным."

        if price.as_tuple().exponent < -2:
            return None, "Цена должна содержать не более двух знаков после запятой."

        if price >= Decimal("100000000"):
            return None, "Цена слишком большая."

    except (ValueError, InvalidOperation):
        return None, "Проверьте правильность цены и количества."

    return {
        "name": name,
        "description": description,
        "price": price,
        "quantity": quantity
    }, None

@app.route("/")
def index():
    search = request.args.get("search", "").strip()

    query = Product.query

    if search:
        query = query.filter(Product.name.ilike(f"%{search}%"))

    products = query.order_by(Product.id.desc()).all()

    return render_template(
        "index.html",
        products=products,
        search=search
    )


@app.route("/products/add", methods=["GET", "POST"])
def add_product():
    if request.method == "POST":
        data, error = validate_product_form()

        if error:
            flash(error, "danger")
            return render_template("add_product.html")

        product = Product(**data)

        db.session.add(product)
        db.session.commit()

        flash("Товар успешно добавлен!", "success")
        return redirect(url_for("index"))

    return render_template("add_product.html")


@app.route("/products/<int:product_id>")
def product_detail(product_id):
    product = db.get_or_404(Product, product_id)

    return render_template(
        "product_detail.html",
        product=product
    )


@app.route("/products/<int:product_id>/edit", methods=["GET", "POST"])
def edit_product(product_id):
    product = db.get_or_404(Product, product_id)

    if request.method == "POST":
        data, error = validate_product_form()

        if error:
            flash(error, "danger")
            return render_template(
                "edit_product.html",
                product=product
            )

        product.name = data["name"]
        product.description = data["description"]
        product.price = data["price"]
        product.quantity = data["quantity"]

        db.session.commit()

        flash("Товар успешно обновлён!", "success")
        return redirect(
            url_for("product_detail", product_id=product.id)
        )

    return render_template(
        "edit_product.html",
        product=product
    )


@app.route("/products/<int:product_id>/delete", methods=["POST"])
def delete_product(product_id):
    product = db.get_or_404(Product, product_id)

    db.session.delete(product)
    db.session.commit()

    flash("Товар успешно удалён!", "success")

    return redirect(url_for("index"))


@app.errorhandler(404)
def page_not_found(error):
    return render_template("404.html"), 404


@app.errorhandler(500)
def internal_error(error):
    db.session.rollback()
    return render_template("500.html"), 500

if __name__ == "__main__":
    app.run(debug=True)
