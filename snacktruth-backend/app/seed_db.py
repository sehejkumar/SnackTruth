from app import create_app
from app.extensions import db
from app.models import Brand, Food, Ingredient, HarmfulIngredient

def get_or_create(model, defaults=None, **kwargs):
    obj = model.query.filter_by(**kwargs).first()
    if obj:
        return obj
    obj = model(**{**(defaults or {}), **kwargs})
    db.session.add(obj)
    return obj

def run():
    app = create_app()
    with app.app_context():
        db.create_all()

        sugar = get_or_create(Ingredient, name="Sugar")
        salt  = get_or_create(Ingredient, name="Salt")
        oil   = get_or_create(Ingredient, name="Vegetable Oil")

        acme  = get_or_create(Brand, name="ACME Foods")
        zen   = get_or_create(Brand, name="Zen Snacks")

        acme.ingredients = list({*acme.ingredients, sugar, oil})
        zen.ingredients  = list({*zen.ingredients,  salt})

        chips = get_or_create(Food, name="ACME Classic Chips", brand_id=acme.id)
        bar   = get_or_create(Food, name="Zen Energy Bar",     brand_id=zen.id)

        chips.ingredients = list({*chips.ingredients, oil, salt})
        bar.ingredients   = list({*bar.ingredients, sugar, oil})

        get_or_create(HarmfulIngredient, name="Red 40",
                      defaults={"category":"Artificial dye","description":"Synthetic azo dye."})
        get_or_create(HarmfulIngredient, name="Partially Hydrogenated Oil",
                      defaults={"category":"Trans fat","description":"Elevates LDL; heart risk."})

        db.session.commit()
        print("Seed complete.")

if __name__ == "__main__":
    run()
