from app import create_app, db
from app.models import Brand, Food

def main():
    app = create_app()
    with app.app_context():
        db.create_all()
        if not Brand.query.first():
            b = Brand(id=175, name="YOGURT")
            f = Food(id=1, name="YOGURT", brand_id=175)
            db.session.add_all([b, f])
            db.session.commit()

if __name__ == "__main__":
    main()
