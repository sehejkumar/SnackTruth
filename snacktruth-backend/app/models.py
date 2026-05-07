from sqlalchemy.dialects.postgresql import TSVECTOR
from sqlalchemy import TypeDecorator, Text
from .extensions import db


class DialectAwareTSVECTOR(TypeDecorator):
    """A type that uses TSVECTOR for PostgreSQL and Text for other databases (like SQLite)."""
    impl = Text
    cache_ok = True

    def load_dialect_impl(self, dialect):
        if dialect.name == 'postgresql':
            return dialect.type_descriptor(TSVECTOR())
        else:
            return dialect.type_descriptor(Text())

brand_ingredients = db.Table(
    "brand_ingredients",
    db.Column("brand_id", db.Integer,
              db.ForeignKey("brands.id", ondelete="CASCADE"), primary_key=True),
    db.Column("ingredient_id", db.Integer,
              db.ForeignKey("ingredients.id", ondelete="CASCADE"), primary_key=True),
)

food_ingredients = db.Table(
    "food_ingredients",
    db.Column("food_id", db.Integer,
              db.ForeignKey("foods.id", ondelete="CASCADE"), primary_key=True),
    db.Column("ingredient_id", db.Integer,
              db.ForeignKey("ingredients.id", ondelete="CASCADE"), primary_key=True),
)

food_brands = db.Table(
    "food_brands",
    db.Column("food_id", db.Integer,
              db.ForeignKey("foods.id", ondelete="CASCADE"), primary_key=True),
    db.Column("brand_id", db.Integer,
              db.ForeignKey("brands.id", ondelete="CASCADE"), primary_key=True),
)

class Brand(db.Model):
    __tablename__ = "brands"

    id   = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(255), unique=True, nullable=False, index=True)


    founded        = db.Column(db.String(255))
    headquarters   = db.Column(db.String(255))
    parent_company = db.Column(db.String(255))
    products_sold  = db.Column(db.JSON)
    description    = db.Column(db.Text)
    media          = db.Column(db.JSON)
    social_links   = db.Column(db.JSON)
    search_text    = db.Column(db.Text)

    # Relationship for many-to-many via food_brands (primary relationship now)
    # Note: The single brand FK relationship is kept for backward compatibility
    foods = db.relationship(
        "Food", secondary=food_brands, back_populates="brands", lazy="selectin",
        passive_deletes=True
    )
    ingredients = db.relationship(
        "Ingredient", secondary=brand_ingredients,
        back_populates="brands", lazy="selectin", passive_deletes=True
    )

    def __repr__(self):
        return f"<Brand {self.id} {self.name!r}>"

    @property
    def foods_count(self):
        return len(self.foods) if self.foods else 0

    @property
    def harmful_ingredients_count(self):
        from .models import HarmfulIngredient
        if not self.foods:
            return 0
        harmful_ids = {
            row.ingredient_id
            for row in HarmfulIngredient.query.with_entities(HarmfulIngredient.ingredient_id).all()
        }
        return sum(1 for f in self.foods for ing in f.ingredients if ing.id in harmful_ids)

    def to_dict(self, include_ingredients=False, include_foods=False):
        data = {
            "id": self.id,
            "name": self.name,
            "founded": self.founded,
            "headquarters": self.headquarters,
            "parentCompany": self.parent_company,
            "productsSold": self.products_sold or [],
            "description": self.description,
            "media": self.media or {},
            "socialLinks": self.social_links or {},
        }
        if include_ingredients:
            data["ingredients"] = [ing.to_dict() for ing in self.ingredients]
        if include_foods:
            data["foods"] = [f.to_dict(include_brand=False) for f in self.foods]
        return data

    def to_summary(self):
        return {
            "id": self.id,
            "name": self.name,
            "founded": self.founded,
            "headquarters": self.headquarters,
            "parentCompany": self.parent_company,
            "description": self.description,
            "media": self.media or {},
            "socialLinks": self.social_links or {},
        }


class Food(db.Model):
    """Food item that can be associated with multiple brands."""
    __tablename__ = "foods"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(255), nullable=False, index=True)
    # Keep single brand_id for backward compatibility (primary brand)
    brand_id = db.Column(db.Integer, db.ForeignKey("brands.id"), nullable=True)
    # Display-related fields expected by the frontend
    average_price = db.Column(db.Float, nullable=True)
    characteristics = db.Column(db.JSON, nullable=True)
    nutritional_value = db.Column(db.JSON, nullable=True)
    ingredients_text = db.Column(db.Text, nullable=True)
    media = db.Column(db.JSON, nullable=True)
    upc = db.Column(db.String(64), nullable=True)
    category = db.Column(db.String(512), nullable=True)
    serving_size = db.Column(db.JSON, nullable=True)
    food_attributes = db.Column(db.JSON, nullable=True)
    scores = db.Column(db.JSON, nullable=True)
    harmful_ingredients = db.Column(db.JSON, nullable=True)
    brand_name = db.Column(db.String(255), nullable=True)
    youtube_video_id = db.Column(db.String(128), nullable=True)
    search_vector     = db.Column(DialectAwareTSVECTOR)
    search_text       = db.Column(db.Text)

    # Single brand relationship (kept for backward compatibility, no backref)
    # The primary relationship is now the many-to-many 'brands' below
    brand = db.relationship(
        "Brand",
        foreign_keys=[brand_id],
        lazy="joined",
        passive_deletes=True
    )

    brands = db.relationship(
        "Brand", secondary=food_brands,
        back_populates="foods", lazy="selectin",
        passive_deletes=True
    )

    ingredients = db.relationship(
        "Ingredient", secondary=food_ingredients,
        back_populates="foods", lazy="selectin", passive_deletes=True
    )

    def __repr__(self):
        return f"<Food {self.id} {self.name!r}>"

    def to_dict(self, include_brand=False, include_ingredients=False):
        data = {"id": self.id, "name": self.name, "brand_id": self.brand_id}
        # Include display fields by default for list views
        data.update({
            "average_price": getattr(self, "average_price", None),
            "characteristics": getattr(self, "characteristics", None) or [],
            "nutritional_value": getattr(self, "nutritional_value", None) or {},
            # legacy key expected by some consumers
            "ingredients": getattr(self, "ingredients_text", None),
            "ingredients_text": getattr(self, "ingredients_text", None),
            "media": getattr(self, "media", None) or {},
            "upc": getattr(self, "upc", None),
            "category": getattr(self, "category", None),
            "serving_size": getattr(self, "serving_size", None) or {},
            "food_attributes": getattr(self, "food_attributes", None) or [],
            "scores": getattr(self, "scores", None) or {},
            "harmful_ingredients": getattr(self, "harmful_ingredients", None) or [],
            "brand_name": getattr(self, "brand_name", None),
            "youtube_video_id": getattr(self, "youtube_video_id", None),
            # provide brand list from many-to-many relationship (with full objects for linking)
            "brands": [{"id": b.id, "name": b.name, "media": getattr(b, "media", None) or {}} for b in self.brands] if self.brands else [],
        })
        data["harmfulIngredients"] = data["harmful_ingredients"]
        data["harmfulIngredientNames"] = data["harmful_ingredients"]
        data["brandName"] = data["brand_name"]
        data["youtubeVideoId"] = data["youtube_video_id"]
        if include_brand and self.brand:
            data["brand"] = self.brand.to_dict()
            data["brands"] = [b.to_dict() for b in self.brands]
        if include_ingredients:
            data["ingredient_list"] = [ing.to_dict() for ing in self.ingredients]
        return data

    def to_summary(self):
        bname = getattr(self, "brand_name", None)
        if not bname and self.brand:
            bname = self.brand.name
            
        return {
            "id": self.id,
            "name": self.name,
            "brand_id": self.brand_id,
            "media": getattr(self, "media", None) or {},
            "average_price": getattr(self, "average_price", None),
            "characteristics": getattr(self, "characteristics", None) or [],
            "nutritional_value": getattr(self, "nutritional_value", None) or {},
            "upc": getattr(self, "upc", None),
            "category": getattr(self, "category", None),
            "serving_size": getattr(self, "serving_size", None) or {},
            "food_attributes": getattr(self, "food_attributes", None) or [],
            "scores": getattr(self, "scores", None) or {},
            "harmful_ingredients": getattr(self, "harmful_ingredients", None) or [],
            "brand_name": bname,
            "youtube_video_id": getattr(self, "youtube_video_id", None),
            "harmfulIngredients": getattr(self, "harmful_ingredients", None) or [],
            "harmfulIngredientNames": getattr(self, "harmful_ingredients", None) or [],
            "brandName": bname,
            "youtubeVideoId": getattr(self, "youtube_video_id", None),
        }


class Ingredient(db.Model):
    __tablename__ = "ingredients"

    id   = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(255), unique=True, nullable=False, index=True)
    clean_name = db.Column(db.String(255), nullable=True)
    why_harmful = db.Column(db.Text, nullable=True)
    use_case = db.Column(db.String(256), nullable=True)
    overconsumption = db.Column(db.Text, nullable=True)
    where_produced = db.Column(db.String(256), nullable=True)
    alternatives = db.Column(db.JSON, nullable=True)
    media = db.Column(db.JSON, nullable=True)
    specific_foods = db.Column(db.JSON, nullable=True)
    # Store scraped brand names separately from the M2M relationship
    brands_json = db.Column(db.JSON, nullable=True)
    youtube_video_id = db.Column(db.String(128), nullable=True)

    brands = db.relationship(
        "Brand", secondary=brand_ingredients,
        back_populates="ingredients", lazy="selectin", passive_deletes=True
    )
    foods = db.relationship(
        "Food", secondary=food_ingredients,
        back_populates="ingredients", lazy="selectin", passive_deletes=True
    )

    def __repr__(self): return f"<Ingredient {self.id} {self.name!r}>"
    def to_dict(self):
        clean_value = getattr(self, "clean_name", None) or self.name
        return {
            "id": self.id,
            "name": self.name,
            "clean_name": clean_value,
            "cleanName": clean_value,
            "why_harmful": getattr(self, "why_harmful", None),
            "use_case": getattr(self, "use_case", None),
            "overconsumption": getattr(self, "overconsumption", None),
            "where_produced": getattr(self, "where_produced", None),
            "alternatives": getattr(self, "alternatives", None) or [],
            "media": getattr(self, "media", None) or {},
            "specific_foods": getattr(self, "specific_foods", None) or [],
            "youtube_video_id": getattr(self, "youtube_video_id", None),
            # Use association table relationship instead of brands_json
            "brands": [{"id": b.id, "name": b.name, "media": getattr(b, "media", None) or {}} for b in self.brands],
            # camelCase for frontend
            "whyHarmful": getattr(self, "why_harmful", None),
            "useCase": getattr(self, "use_case", None),
            "whereProduced": getattr(self, "where_produced", None),
            "specificFoods": getattr(self, "specific_foods", None) or [],
            "youtubeVideoId": getattr(self, "youtube_video_id", None),
        }

    def to_summary(self, harmful: dict | None = None):
        clean_value = getattr(self, "clean_name", None) or self.name
        data = {
            "id": self.id,
            "name": self.name,
            "clean_name": clean_value,
            "cleanName": clean_value,
            "why_harmful": getattr(self, "why_harmful", None),
            "use_case": getattr(self, "use_case", None),
            "overconsumption": getattr(self, "overconsumption", None),
            "where_produced": getattr(self, "where_produced", None),
            "alternatives": getattr(self, "alternatives", None) or [],
            "media": getattr(self, "media", None) or {},
            "specific_foods": getattr(self, "specific_foods", None) or [],
            "youtube_video_id": getattr(self, "youtube_video_id", None),
            "brands": getattr(self, "brands_json", None) or [],
            # camelCase mirrors
            "whyHarmful": getattr(self, "why_harmful", None),
            "useCase": getattr(self, "use_case", None),
            "whereProduced": getattr(self, "where_produced", None),
            "specificFoods": getattr(self, "specific_foods", None) or [],
            "youtubeVideoId": getattr(self, "youtube_video_id", None),
        }
        if harmful:
            data.update({
                "whyHarmful": harmful.get("whyHarmful"),
                "useCase": harmful.get("useCase"),
                "media": harmful.get("media") or {},
                "specificFoods": harmful.get("specificFoods") or [],
                "brands": harmful.get("brands") or [],
            })
        return data


class HarmfulIngredient(db.Model):
    __tablename__ = "harmful_ingredients"

    ingredient_id = db.Column(db.Integer, db.ForeignKey("ingredients.id"), primary_key=True)
    
    category = db.Column(db.String(128), nullable=True)
    why_harmful = db.Column(db.Text, nullable=True)
    use_case = db.Column(db.String(256), nullable=True)
    overconsumption = db.Column(db.Text, nullable=True)
    where_produced = db.Column(db.String(256), nullable=True)
    alternatives = db.Column(db.JSON, nullable=True)
    media = db.Column(db.JSON, nullable=True)
    description = db.Column(db.Text, nullable=True)
    source_url = db.Column(db.String(1024), nullable=True)
    specific_foods = db.Column(db.JSON, nullable=True)
    brands = db.Column(db.JSON, nullable=True)
    youtube_video_id = db.Column(db.String(128), nullable=True)

    ingredient = db.relationship(
        "Ingredient",
        backref=db.backref("harmful_info", uselist=False, cascade="all, delete-orphan"),
        lazy="joined",
    )

    def to_dict(self):
        stored_specific = self.specific_foods or []
        stored_brands = self.brands or []
        related_foods = [food.name for food in self.ingredient.foods] if self.ingredient else []
        related_brands = [brand.name for brand in self.ingredient.brands] if self.ingredient else []

        return {
            "id": self.ingredient_id,
            "name": self.ingredient.name if self.ingredient else None,
            "category": self.category,
            "description": self.description,
            "source_url": self.source_url,
            "whyHarmful": self.why_harmful,
            "useCase": self.use_case,
            "overconsumption": self.overconsumption,
            "whereProduced": self.where_produced,
            "alternatives": self.alternatives or [],
            "media": self.media or {},
            "specificFoods": stored_specific or related_foods,
            "brands": stored_brands or related_brands,
            "youtube_video_id": self.youtube_video_id,
            "youtubeVideoId": self.youtube_video_id,
        }
