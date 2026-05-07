# run_sql.py
# Usage (PowerShell):
#   $env:DATABASE_URL = "postgresql+psycopg2://neondb_owner:PASS@ep-XXXX-pooler.us-east-1.aws.neon.tech/neondb?sslmode=require"
#   python run_sql.py

from sqlalchemy import text
from app import create_app
from app.extensions import db

def main():
    app = create_app()
    with app.app_context():

        db.session.execute(text("CREATE EXTENSION IF NOT EXISTS unaccent;"))
        db.session.execute(text("CREATE EXTENSION IF NOT EXISTS pg_trgm;"))

        db.session.execute(text("""
            ALTER TABLE public.foods
              ADD COLUMN IF NOT EXISTS search_vector tsvector,
              ADD COLUMN IF NOT EXISTS search_text   text;
        """))

        db.session.execute(text("""
            ALTER TABLE public.brands
              ADD COLUMN IF NOT EXISTS search_text   text;
        """))

        has_category = db.session.execute(text("""
            SELECT EXISTS (
              SELECT 1
              FROM information_schema.columns
              WHERE table_schema = 'public'
                AND table_name   = 'foods'
                AND column_name  = 'category'
            );
        """)).scalar()

        if has_category:
            update_sql = """
            WITH newvals AS (
              SELECT
                id,
                lower(unaccent(coalesce(name,'') || ' ' || coalesce(ingredients_text,'') || ' ' || coalesce(category,''))) AS new_text,
                setweight(to_tsvector('english', unaccent(coalesce(name,''))), 'A')
                || setweight(to_tsvector('english', unaccent(coalesce(category,''))), 'B')
                || setweight(to_tsvector('english', unaccent(coalesce(ingredients_text,''))), 'C') AS new_vec
              FROM public.foods
            )
            UPDATE public.foods f
            SET search_text   = n.new_text,
                search_vector = n.new_vec
            FROM newvals n
            WHERE n.id = f.id
              AND (
                    f.search_text   IS DISTINCT FROM n.new_text
                 OR f.search_vector IS DISTINCT FROM n.new_vec
                 OR f.search_text IS NULL
                 OR f.search_vector IS NULL
              );
            """
        else:
            update_sql = """
            WITH newvals AS (
              SELECT
                id,
                lower(unaccent(coalesce(name,'') || ' ' || coalesce(ingredients_text,''))) AS new_text,
                setweight(to_tsvector('english', unaccent(coalesce(name,''))), 'A')
                || setweight(to_tsvector('english', unaccent(coalesce(ingredients_text,''))), 'B') AS new_vec
              FROM public.foods
            )
            UPDATE public.foods f
            SET search_text   = n.new_text,
                search_vector = n.new_vec
            FROM newvals n
            WHERE n.id = f.id
              AND (
                    f.search_text   IS DISTINCT FROM n.new_text
                 OR f.search_vector IS DISTINCT FROM n.new_vec
                 OR f.search_text IS NULL
                 OR f.search_vector IS NULL
              );
            """

        result = db.session.execute(text(update_sql))
        db.session.commit()
        updated_rows = getattr(result, "rowcount", None)

        # Update brands search_text
        brands_update_sql = """
        WITH newvals AS (
          SELECT
            id,
            lower(unaccent(coalesce(name,'') || ' ' || coalesce(description,''))) AS new_text
          FROM public.brands
        )
        UPDATE public.brands b
        SET search_text = n.new_text
        FROM newvals n
        WHERE n.id = b.id
          AND (
                b.search_text IS DISTINCT FROM n.new_text
             OR b.search_text IS NULL
          );
        """

        result_brands = db.session.execute(text(brands_update_sql))
        db.session.commit()
        updated_brands_rows = getattr(result_brands, "rowcount", None)

        with db.engine.connect().execution_options(isolation_level="AUTOCOMMIT") as conn:
            conn.execute(text("""
              CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_foods_search_vector
              ON public.foods USING GIN (search_vector);
            """))
            conn.execute(text("""
              CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_foods_search_text_trgm
              ON public.foods USING GIN (search_text gin_trgm_ops);
            """))

        print("Search prep complete on Neon.")
        if updated_rows is not None:
            print(f"   Foods rows updated: {updated_rows}")
        if updated_brands_rows is not None:
            print(f"   Brands rows updated: {updated_brands_rows}")

if __name__ == "__main__":
    main()
