import html
import json
import os
import re
from flask import Blueprint, jsonify, request, abort, current_app
from sqlalchemy import (
    func, text as sql_text, or_, and_, cast, Text, select, literal, case, desc, asc, exists, Float
)
from sqlalchemy.orm import aliased, selectinload, load_only, joinedload
from sqlalchemy.exc import SQLAlchemyError

from .extensions import db
from .models import (
    Food, Brand, Ingredient, HarmfulIngredient,
    food_ingredients, brand_ingredients
)

api = Blueprint("api", __name__)

def _as_bool(v: str | None) -> bool:
    return v in {"1", "true", "True", "yes", "on", "Y", "True", "TRUE"}

def _like_pattern(q: str | None) -> str | None:
    if not q:
        return None
    q = q.strip()
    return f"%{q}%" if q else None

def _split_terms(q: str | None) -> list[str]:
    if not q:
        return []
    return [t for t in re.split(r"[,\s]+", q.strip()) if t]

def _want_highlight() -> bool:
    return (request.args.get("highlight") or request.form.get("highlight") or "").strip() in {"1", "true", "True"}

def _to_text(v):
    if v is None:
        return None
    if isinstance(v, (dict, list, tuple, set)):
        try:
            return json.dumps(v, ensure_ascii=False)
        except Exception:
            return str(v)
    return str(v)

def _make_highlights(text: str | None, terms: list[str], radius: int = 60, max_snippets: int = 2) -> str | None:
    if text is None or not terms:
        return None
    if not isinstance(text, str):
        text = _to_text(text)
    parts = [re.escape(t) for t in terms if t]
    if not parts:
        return None
    pattern = re.compile(r"(" + "|".join(parts) + r")", re.IGNORECASE)
    windows = []
    for m in pattern.finditer(text):
        s = max(0, m.start() - radius)
        e = min(len(text), m.end() + radius)
        windows.append((s, e))
        if len(windows) >= 50:
            break
    if not windows:
        return None
    merged = []
    for s, e in sorted(windows):
        if not merged or s > merged[-1][1] + 10:
            merged.append([s, e])
        else:
            merged[-1][1] = max(merged[-1][1], e)
    out = []
    for s, e in merged[:max_snippets]:
        chunk = text[s:e]
        chunk = html.escape(chunk)
        def _repl(m):
            return f"<mark>{html.escape(m.group(0))}</mark>"
        chunk = re.sub(pattern, _repl, chunk)
        prefix = "..." if s > 0 else ""
        suffix = "..." if e < len(text) else ""
        out.append(prefix + chunk + suffix)
    return " &nbsp;".join(out) if out else None

def _first_image(media):
    if not media:
        return None
    if isinstance(media, dict):
        if media.get("image"):
            return media["image"]
        imgs = media.get("images")
        if isinstance(imgs, list) and imgs:
            return imgs[0]
    if isinstance(media, str) and media.startswith(("http://", "https://")):
        return media
    return None

def _harm_text_expr(ing_alias, harm_alias):
    I, H = ing_alias, harm_alias
    def T(x): return cast(x, Text)
    if _is_postgres():
        return func.lower(func.unaccent(
            func.coalesce(T(I.name), '') + ' ' +
            func.coalesce(T(H.category), '') + ' ' +
            func.coalesce(T(H.why_harmful), '') + ' ' +
            func.coalesce(T(H.use_case), '') + ' ' +
            func.coalesce(T(H.description), '') + ' ' +
            func.coalesce(T(H.overconsumption), '') + ' ' +
            func.coalesce(T(H.where_produced), '') + ' ' +
            func.coalesce(T(H.alternatives), '') + ' ' +
            func.coalesce(T(H.specific_foods), '')
        ))
    else:
        return func.lower(
            func.coalesce(T(I.name), '') + ' ' +
            func.coalesce(T(H.category), '') + ' ' +
            func.coalesce(T(H.why_harmful), '') + ' ' +
            func.coalesce(T(H.use_case), '') + ' ' +
            func.coalesce(T(H.description), '') + ' ' +
            func.coalesce(T(H.overconsumption), '') + ' ' +
            func.coalesce(T(H.where_produced), '') + ' ' +
            func.coalesce(T(H.alternatives), '') + ' ' +
            func.coalesce(T(H.specific_foods), '')
        )

def _json_text(col, key: str):
    if _is_postgres():
        return cast(col.op("->>")(key), Text)
    else:
        return func.json_extract(col, f"$.{key}")
    
def _calories_expr():
    nv = getattr(Food, "nutritional_value", None)
    if nv is None:
        return literal(0.0)
    v1 = _json_text(nv, "energy_kcal")
    v2 = _json_text(nv, "energy_kcal_100g")
    v3 = _json_text(nv, "Energy")
    combined = func.coalesce(v1, v2, v3, literal("0"))
    return cast(func.nullif(combined, ""), Float)

def _harmful_count_subquery():
    fi = food_ingredients
    return (
        db.session.query(
            Food.id.label("food_id"),
            func.count(func.distinct(HarmfulIngredient.ingredient_id)).label("harmful_count"),
        )
        .select_from(Food)
        .outerjoin(fi, fi.c.food_id == Food.id)
        .outerjoin(Ingredient, Ingredient.id == fi.c.ingredient_id)
        .outerjoin(HarmfulIngredient, HarmfulIngredient.ingredient_id == Ingredient.id)
        .group_by(Food.id)
        .subquery("harmful_counts")
    )

def _brand_harmful_count_subquery():
    """Count distinct harmful ingredients associated with each brand."""
    bi = brand_ingredients
    return (
        db.session.query(
            Brand.id.label("brand_id"),
            func.count(func.distinct(HarmfulIngredient.ingredient_id)).label("harmful_count"),
        )
        .select_from(Brand)
        .outerjoin(bi, bi.c.brand_id == Brand.id)
        .outerjoin(Ingredient, Ingredient.id == bi.c.ingredient_id)
        .outerjoin(HarmfulIngredient, HarmfulIngredient.ingredient_id == Ingredient.id)
        .group_by(Brand.id)
        .subquery("brand_harmful_counts")
    )

    
def _calories_expr():
    nv = getattr(Food, "nutritional_value", None)
    if nv is None:
        return literal(0.0)

    v1 = _json_text(nv, "energy_kcal")
    v2 = _json_text(nv, "energy_kcal_100g")
    v3 = _json_text(nv, "Energy")
    combined = func.coalesce(v1, v2, v3, literal("0"))
    return cast(func.nullif(combined, ""), Float)


def _prefix_or_wordstart(term: str, *cols):
    t = (term or "").strip()
    if not t:
        return literal(True)
    pat_prefix = f"{t}%"
    pat_wordstart = r"\m" + re.escape(t)
    ors = []
    for c in cols:
        ct = cast(c, Text)
        if _is_postgres():
            ors.append(ct.op("~*")(pat_wordstart))
        ors.append(ct.ilike(pat_prefix))
    return or_(*ors)

def _exists_prefix_brand(term: str):
    if not term or not term.strip():
        return literal(False)
    pat_prefix = f"{term.strip()}%"
    pat_wordstart = r"\m" + re.escape(term.strip())
    ops = [cast(Brand.name, Text).ilike(pat_prefix)]
    if _is_postgres():
        ops.append(cast(Brand.name, Text).op("~*")(pat_wordstart))
    return db.session.query(literal(True)).select_from(Brand).filter(
        Brand.id == Food.brand_id,
        or_(*ops)
    ).correlate(Food).exists()

def _exists_prefix_ingredient(term: str):
    if not term or not term.strip():
        return literal(False)
    pat_prefix = f"{term.strip()}%"
    pat_wordstart = r"\m" + re.escape(term.strip())
    fi = food_ingredients.alias("fi_px")
    ops = [cast(Ingredient.name, Text).ilike(pat_prefix)]
    if _is_postgres():
        ops.append(cast(Ingredient.name, Text).op("~*")(pat_wordstart))
    return db.session.query(literal(True)).select_from(Ingredient).join(
        fi, fi.c.ingredient_id == Ingredient.id
    ).filter(
        fi.c.food_id == Food.id,
        or_(*ops)
    ).correlate(Food).exists()

def _is_postgres():
    return db.engine.dialect.name == 'postgresql'

def _normalize_sort(sort_by, sort_order, has_relevance=True):
    orig = (sort_by or "").strip().lower()
    so = (sort_order or "").strip().lower()

    if "commonality" in orig or ("common" in orig and "count" in orig):
        sb = "food_count"
    elif ("used in" in orig or "used_in" in orig) and "food" in orig:
        sb = "food_count"
    elif ("used by" in orig or "used_by" in orig) and "brand" in orig:
        sb = "brand_count"
    elif "calorie" in orig or "energy" in orig:
        sb = "calories"
    elif "food" in orig and "count" in orig:
        sb = "food_count"
    elif "brand" in orig and "count" in orig:
        sb = "brand_count"
    elif "harmful" in orig:
        sb = "harmful_count"
    elif "headquarter" in orig:
        sb = "headquarters"
    elif orig.startswith("name"):
        sb = "name"
    elif orig.startswith("id"):
        sb = "id"
    else:
        if "_" in orig:
            sb = orig.split("_", 1)[0]
        else:
            sb = orig

    valid = {"name", "id", "food_count", "brand_count", "calories", "harmful_count", "headquarters"}
    if has_relevance:
        valid.add("relevance")
    if sb not in valid:
        sb = "relevance" if has_relevance else "name"

    if any(k in orig for k in ["high_to_low", "high-to-low", "many_to_few", "many-to-few"]):
        so_norm = "desc"
    elif any(k in orig for k in ["low_to_high", "low-to-high", "few_to_many", "few-to-many"]):
        so_norm = "asc"
    elif "commonality" in orig and not so:
        so_norm = "desc"
    elif so in {"desc", "z-a", "za", "high-low", "high"}:
        so_norm = "desc"
    else:
        so_norm = "asc"

    return sb, so_norm


def _expr_text_vec_for(model):
    if _is_postgres():
        if model is Food:
            text_expr = func.lower(func.unaccent(
                func.coalesce(Food.name, '') + ' ' +
                func.coalesce(Food.category, '') + ' ' +
                func.coalesce(Food.ingredients_text, '')
            ))
        elif model is Brand:
            text_expr = func.lower(func.unaccent(
                func.coalesce(Brand.name, '') + ' ' +
                func.coalesce(Brand.description, '') + ' ' +
                func.coalesce(Brand.headquarters, '') + ' ' +
                func.coalesce(Brand.parent_company, '')
            ))
        else:
            text_expr = func.lower(func.unaccent(func.coalesce(Ingredient.name, '')))
        vec_expr = func.to_tsvector('english', text_expr)
    else:
        if model is Food:
            text_expr = func.lower(
                func.coalesce(Food.name, '') + ' ' +
                func.coalesce(Food.category, '') + ' ' +
                func.coalesce(Food.ingredients_text, '')
            )
        elif model is Brand:
            text_expr = func.lower(
                func.coalesce(Brand.name, '') + ' ' +
                func.coalesce(Brand.description, '') + ' ' +
                func.coalesce(Brand.headquarters, '') + ' ' +
                func.coalesce(Brand.parent_company, '')
            )
        else:
            text_expr = func.lower(func.coalesce(Ingredient.name, ''))
        vec_expr = None
    return text_expr, vec_expr

def _relevance_score_expr(model, q: str):
    if not _is_postgres():
        return (
            literal(0.0),
            literal("sqlite"),
            literal(False),
            literal(False),
            literal(False),
            literal(0.0),
            literal(0.0)
        )
    terms = [t for t in (q or "").split() if t]
    text_expr, vec_expr = _expr_text_vec_for(model)
    phrase_q = func.phraseto_tsquery('english', func.unaccent(func.lower(q)))
    all_q    = func.plainto_tsquery('english', func.unaccent(func.lower(q)))
    any_q    = (func.to_tsquery('english', ' | '.join(terms)) if terms else None)
    phrase_hit = vec_expr.op('@@')(phrase_q)
    all_hit    = vec_expr.op('@@')(all_q)
    any_hit    = (vec_expr.op('@@')(any_q) if any_q is not None else literal(False))
    sim_phrase = func.similarity(text_expr, func.unaccent(func.lower(q)))
    term_sims  = [func.similarity(text_expr, func.unaccent(func.lower(t))) for t in terms] or [literal(0.0)]
    sim_anyterm = func.greatest(*term_sims)
    prefix_bonus = literal(0.0)
    for t in terms:
        prefix_bonus = prefix_bonus + case(
            (func.strpos(text_expr, func.unaccent(func.lower(t))) > 0, 0.1), else_=0.0
        )
    r_phrase = func.ts_rank_cd(vec_expr, phrase_q)
    r_all    = func.ts_rank_cd(vec_expr, all_q)
    r_any    = (func.ts_rank(vec_expr, any_q) if any_q is not None else literal(0.0))
    exact_phrase_bonus = case(
        (func.strpos(text_expr, func.unaccent(func.lower(q))) > 0, 0.5),
        else_=0.0
    )
    score = (
        10.0 * r_phrase +
         5.0 * r_all +
         2.0 * r_any +
         1.0 * sim_phrase +
         0.9 * sim_anyterm +
         exact_phrase_bonus +
         prefix_bonus
    )
    matched = case(
        (phrase_hit, literal("phrase match")),
        (all_hit,    literal("all terms match")),
        (any_hit,    literal("partial (some terms)")),
        (sim_phrase > 0.25, literal("fuzzy phrase")),
        (sim_anyterm > 0.30, literal("fuzzy term")),
        else_=literal("no match")
    )
    return score, matched, phrase_hit, all_hit, any_hit, sim_phrase, sim_anyterm

@api.route("/", methods=["GET"])
@api.route("", methods=["GET"])
def api_index():
    return {"ok": True, "endpoints": ["/ping", "/brands", "/foods", "/ingredients"]}, 200

@api.get("/ping")
def ping():
    return jsonify({"ok": True})

@api.get("/brands/<path:name>")
def get_brand_by_name(name):
    b = Brand.query.filter(func.lower(Brand.name) == name.lower()).first()
    if not b:
        abort(404, description=f"Brand not found: {name}")
    include_ingredients = _as_bool(request.args.get("include_ingredients"))
    include_foods = _as_bool(request.args.get("include_foods"))
    return jsonify(b.to_dict(include_ingredients=include_ingredients, include_foods=include_foods))

@api.get("/brands")
def list_brands():
    try:
        q = (request.args.get("q") or "").strip()
        has_harmful = _as_bool(request.args.get("has_harmful") or request.args.get("hasHarmful"))
        raw_sort_by = request.args.get("sort_by") or request.args.get("sortBy") or request.args.get("sort") or ("relevance" if q else "name")
        raw_sort_order = request.args.get("sort_order") or request.args.get("sortOrder") or request.args.get("order") or ("desc" if str(raw_sort_by).lower().startswith("relevance") else "asc")
        sort_by, sort_order = _normalize_sort(raw_sort_by, raw_sort_order, has_relevance=bool(q))
        page = request.args.get("page", default=1, type=int)
        per_page = request.args.get("per_page", type=int) or request.args.get("page_size", default=24, type=int)
        brand_harm_sub = _brand_harmful_count_subquery()

        if q:
            qn = q
            terms = _split_terms(qn)
            score, matched, ph, ah, anyh, sim_p, sim_t = _relevance_score_expr(Brand, qn)
            like_pat = f"%{qn}%"
            like_any = or_(
                cast(Brand.name, Text).ilike(like_pat),
                cast(getattr(Brand, "description", None), Text).ilike(like_pat) if hasattr(Brand, "description") else literal(False),
                cast(getattr(Brand, "headquarters", None), Text).ilike(like_pat) if hasattr(Brand, "headquarters") else literal(False),
                cast(getattr(Brand, "parent_company", None), Text).ilike(like_pat) if hasattr(Brand, "parent_company") else literal(False),
            )
            px_ors = []
            for t in terms:
                px_ors.append(_prefix_or_wordstart(
                    t,
                    Brand.name,
                    getattr(Brand, "description", literal("")) if hasattr(Brand, "description") else literal(""),
                    getattr(Brand, "headquarters", literal("")) if hasattr(Brand, "headquarters") else literal(""),
                    getattr(Brand, "parent_company", literal("")) if hasattr(Brand, "parent_company") else literal(""),
                ))
            prefix_cond = or_(*px_ors) if px_ors else literal(False)
            cond = or_(
                ph, ah, anyh,
                sim_p > 0.10,
                sim_t > 0.20,
                like_any,
                prefix_cond,
            )
            query = (
                db.session.query(Brand, score.label("score"), matched.label("matched"))
                .filter(cond)
                .options(
                    selectinload(Brand.foods).load_only(Food.id, Food.name),
                    selectinload(Brand.ingredients).load_only(Ingredient.id, Ingredient.name),
                )
            )
            if has_harmful:
                fi = food_ingredients.alias("fi_h")
                harmful_exists = (
                    db.session.query(HarmfulIngredient.ingredient_id)
                    .select_from(Food)
                    .join(fi, fi.c.food_id == Food.id)
                    .join(Ingredient, Ingredient.id == fi.c.ingredient_id)
                    .join(HarmfulIngredient, HarmfulIngredient.ingredient_id == Ingredient.id)
                    .filter(Food.brand_id == Brand.id)
                    .correlate(Brand)
                    .exists()
                )
                query = query.filter(harmful_exists)

            if sort_by == "relevance":
                query = query.order_by(desc(score), Brand.name.asc())
            elif sort_by == "name":
                name_key = func.lower(Brand.name)
                query = query.order_by(
                    name_key.desc() if sort_order == "desc" else name_key.asc(),
                    Brand.name.asc()
                )
            elif sort_by == "id":
                query = query.order_by(Brand.id.desc() if sort_order == "desc" else Brand.id.asc())
            elif sort_by == "food_count":
                food_count = func.count(Food.id)
                query = (
                    query.outerjoin(Brand.foods)
                         .group_by(Brand.id, score, matched)
                         .order_by(
                             food_count.asc() if sort_order == "asc" else food_count.desc(),
                             Brand.name.asc()
                         )
                )
            elif sort_by == "harmful_count":
                query = (
                    query.outerjoin(brand_harm_sub, brand_harm_sub.c.brand_id == Brand.id)
                         .order_by(
                             brand_harm_sub.c.harmful_count.asc() if sort_order == "asc" else brand_harm_sub.c.harmful_count.desc(),
                             Brand.name.asc()
                         )
                )
            elif sort_by == "headquarters":
                query = query.order_by(
                    func.coalesce(Brand.headquarters, ""),
                    Brand.name.asc()
                ) if sort_order == "asc" else query.order_by(
                    func.coalesce(Brand.headquarters, "").desc(),
                    Brand.name.asc()
                )
            else:
                query = query.order_by(desc(score), Brand.name.asc())
            pagination = query.paginate(page=page, per_page=per_page, error_out=False)
            items, want_hl = [], _want_highlight()
            for b, scr, why in pagination.items:
                d = b.to_summary()
                d["score"] = float(scr) if scr is not None else None
                d["matched"] = why
                if want_hl and terms:
                    hl = {}
                    def set_html(k, v):
                        s = _make_highlights(v, terms)
                        if s:
                            d[f"{k}_html"] = s
                            hl[k] = s
                    set_html("name", b.name or "")
                    set_html("description", getattr(b, "description", None))
                    set_html("headquarters", getattr(b, "headquarters", None))
                    set_html("parent_company", getattr(b, "parent_company", None))
                    if hl:
                        d["highlights"] = hl
                items.append(d)
            return jsonify({
                "items": items,
                "page": pagination.page,
                "page_count": pagination.pages,
                "page_size": per_page,
                "count": pagination.total,
            })

        query = Brand.query.options(
            selectinload(Brand.foods).load_only(Food.id, Food.name),
            selectinload(Brand.ingredients).load_only(Ingredient.id, Ingredient.name),
        )

        if has_harmful:
            fi = food_ingredients.alias("fi_h")
            harmful_exists = (
                db.session.query(HarmfulIngredient.ingredient_id)
                .select_from(Food)
                .join(fi, fi.c.food_id == Food.id)
                .join(Ingredient, Ingredient.id == fi.c.ingredient_id)
                .join(HarmfulIngredient, HarmfulIngredient.ingredient_id == Ingredient.id)
                .filter(Food.brand_id == Brand.id)
                .correlate(Brand)
                .exists()
            )
            query = query.filter(harmful_exists)

        if sort_by == "name":
            name_key = func.lower(Brand.name)
            query = query.order_by(
                name_key.desc() if sort_order == "desc" else name_key.asc(),
                Brand.name.asc()
            )
        elif sort_by == "id":
            query = query.order_by(Brand.id.desc() if sort_order == "desc" else Brand.id.asc())
        elif sort_by == "food_count":
            food_count = func.count(Food.id)
            query = (
                query.outerjoin(Brand.foods)
                     .group_by(Brand.id)
                     .order_by(
                         food_count.asc() if sort_order == "asc" else food_count.desc(),
                         Brand.name.asc()
                     )
            )
        elif sort_by == "harmful_count":
            query = (
                query.outerjoin(brand_harm_sub, brand_harm_sub.c.brand_id == Brand.id)
                     .order_by(
                         brand_harm_sub.c.harmful_count.asc() if sort_order == "asc" else brand_harm_sub.c.harmful_count.desc(),
                         Brand.name.asc()
                     )
            )
        elif sort_by == "headquarters":
            query = query.order_by(
                func.coalesce(Brand.headquarters, ""),
                Brand.name.asc()
            ) if sort_order == "asc" else query.order_by(
                func.coalesce(Brand.headquarters, "").desc(),
                Brand.name.asc()
            )
        else:
            query = query.order_by(Brand.name.asc())

        pagination = query.paginate(page=page, per_page=per_page, error_out=False)
        items = [b.to_summary() for b in pagination.items]
        return jsonify({
            "items": items,
            "page": pagination.page,
            "page_count": pagination.pages,
            "page_size": per_page,
            "count": pagination.total,
        })

    except Exception as e:
        current_app.logger.exception("/brands failed")
        return {"error": f"Internal Server Error: {e}"}, 500

@api.get("/brands/<int:brand_id>")
def get_brand(brand_id):
    try:
        b = Brand.query.get_or_404(brand_id)
        data = b.to_dict()
        foods = [f.to_dict(include_brand=True) for f in b.foods[:2000]]
        data["foods"] = foods
        ingredients = []
        all_ing_ids = [ing.id for ing in b.ingredients[:2000]]
        harmful_map = {}
        if all_ing_ids:
            rows = HarmfulIngredient.query.filter(HarmfulIngredient.ingredient_id.in_(all_ing_ids)).all()
            harmful_map = {row.ingredient_id: row.to_dict() for row in rows}
        for ing in b.ingredients[:2000]:
            base = ing.to_dict()
            harm = harmful_map.get(ing.id)
            if harm and harm.get("media"):
                base["media"] = harm.get("media") or {}
            ingredients.append(base)
        data["ingredients"] = ingredients
        return jsonify(data)
    except Exception:
        current_app.logger.exception("/brands/<id> failed")
        return {"error": "Internal Server Error"}, 500

@api.get("/foods")
def list_foods():
    try:
        q = request.args.get("q", type=str)
        brand_id = request.args.get("brand_id", type=int) or request.args.get("brandId", type=int)
        ingredient = request.args.get("ingredient", type=str)
        has_harmful = _as_bool(request.args.get("has_harmful") or request.args.get("hasHarmful"))
        raw_sort_by = request.args.get("sort_by") or request.args.get("sortBy") or request.args.get("sort") or ("relevance" if (q and q.strip()) else "name")
        raw_sort_order = request.args.get("sort_order") or request.args.get("sortOrder") or request.args.get("order") or ("desc" if str(raw_sort_by).lower().startswith("relevance") else "asc")
        sort_by, sort_order = _normalize_sort(raw_sort_by, raw_sort_order, has_relevance=bool(q and q.strip()))

        filters = []
        if brand_id is not None:
            filters.append(Food.brand_id == brand_id)
        if ingredient:
            filters.append(Food.ingredients.any(Ingredient.name.ilike(f"%{ingredient}%")))
        if has_harmful:
            fi = food_ingredients.alias("fi_hf")
            harmful_exists = (
                db.session.query(literal(True))
                .select_from(Ingredient)
                .join(fi, fi.c.ingredient_id == Ingredient.id)
                .join(HarmfulIngredient, HarmfulIngredient.ingredient_id == Ingredient.id)
                .filter(fi.c.food_id == Food.id)
                .correlate(Food)
                .exists()
            )
            filters.append(harmful_exists)

        cal_expr = _calories_expr()
        harm_sub = _harmful_count_subquery()
        harm_count_expr = func.coalesce(harm_sub.c.harmful_count, 0)

        if q and q.strip():
            qn = q.strip()
            score, matched, ph, ah, anyh, sim_p, sim_t = _relevance_score_expr(Food, qn)

            like_pat = f"%{qn}%"
            like_food = or_(
                cast(Food.name, Text).ilike(like_pat),
                cast(Food.category, Text).ilike(like_pat),
                cast(Food.ingredients_text, Text).ilike(like_pat),
            )

            def exists_brand_like(pat: str):
                return db.session.query(literal(True)).select_from(Brand).filter(
                    Brand.id == Food.brand_id,
                    cast(Brand.name, Text).ilike(pat)
                ).correlate(Food).exists()

            def exists_ing_like(pat: str):
                fi = food_ingredients.alias("fi_like")
                return db.session.query(literal(True)).select_from(Ingredient) \
                    .join(fi, fi.c.ingredient_id == Ingredient.id) \
                    .filter(fi.c.food_id == Food.id,
                            cast(Ingredient.name, Text).ilike(pat)) \
                    .correlate(Food).exists()

            terms = _split_terms(qn)
            prefix_ors = []
            for t in terms:
                prefix_ors.append(_prefix_or_wordstart(t, Food.name))
                prefix_ors.append(_exists_prefix_brand(t))
                prefix_ors.append(_exists_prefix_ingredient(t))
            prefix_cond = or_(*prefix_ors) if prefix_ors else literal(False)

            cond = or_(
                ph, ah, anyh,
                sim_p > 0.10,
                sim_t > 0.20,
                like_food,
                exists_brand_like(like_pat),
                exists_ing_like(like_pat),
                prefix_cond
            )

            base_filter = and_(cond, *(filters or [literal(True)]))

            ranked = (
                db.session.query(
                    Food.id.label("food_id"),
                    score.label("score"),
                    matched.label("matched"),
                    func.row_number().over(
                        partition_by=Food.id,
                        order_by=(desc(score), asc(Food.name))
                    ).label("rn")
                )
                .select_from(Food)
                .outerjoin(Food.brand)
                .filter(base_filter)
            ).subquery("ranked_foods")

            query = (
                db.session.query(Food, ranked.c.score, ranked.c.matched)
                .join(ranked, ranked.c.food_id == Food.id)
                .filter(ranked.c.rn == 1)
                .options(
                    load_only(
                        Food.id, Food.name, Food.brand_id, Food.average_price,
                        Food.characteristics, Food.nutritional_value, Food.ingredients_text,
                        Food.media, Food.upc, Food.category, Food.serving_size,
                        Food.food_attributes, Food.scores
                    ),
                    selectinload(Food.brand).load_only(Brand.id, Brand.name),
                    selectinload(Food.ingredients).load_only(Ingredient.id, Ingredient.name),
                )
                .outerjoin(harm_sub, harm_sub.c.food_id == Food.id)
            )

            if sort_by == "relevance":
                query = query.order_by(desc(ranked.c.score), Food.name.asc())
            elif sort_by == "name":
                name_key = func.lower(Food.name)
                if sort_order == "desc":
                    query = query.order_by(name_key.desc(), Food.name.asc())
                else:
                    query = query.order_by(name_key.asc(), Food.name.asc())
            elif sort_by == "id":
                query = query.order_by(Food.id.desc() if sort_order == "desc" else Food.id.asc())
            elif sort_by == "calories":
                query = query.order_by(cal_expr.asc() if sort_order == "asc" else cal_expr.desc(), Food.name.asc())
            elif sort_by == "harmful_count":
                query = query.order_by(
                    harm_count_expr.asc() if sort_order == "asc" else harm_count_expr.desc(),
                    Food.name.asc()
                )
            else:
                query = query.order_by(desc(ranked.c.score), Food.name.asc())

            page = request.args.get("page", default=1, type=int)
            page_size = request.args.get("page_size", default=24, type=int)
            pagination = query.paginate(page=page, per_page=page_size, error_out=False)

            harmfulIDs = {row.ingredient_id for row in HarmfulIngredient.query.with_entities(HarmfulIngredient.ingredient_id).all()}
            items, terms, want_hl = [], _split_terms(qn), _want_highlight()

            for food, scr, why in pagination.items:
                d = food.to_summary()
                d["score"] = float(scr) if scr is not None else None
                d["matched"] = why
                d["harmful_ingredients"] = [{"id": ing.id, "name": ing.name}
                                            for ing in food.ingredients if ing.id in harmfulIDs]
                d["characteristics"] = food.characteristics or []
                d["nutritional_value"] = food.nutritional_value or {}
                d["ingredients_text"] = food.ingredients_text
                if want_hl and terms:
                    hl = {}
                    def set_html(k, v):
                        s = _make_highlights(v, terms)
                        if s:
                            d[f"{k}_html"] = s
                            hl[k] = s
                    set_html("name", food.name or "")
                    set_html("ingredients_text", getattr(food, "ingredients_text", None))
                    set_html("category", getattr(food, "category", None))
                    set_html("serving_size", getattr(food, "serving_size", None))
                    set_html("upc", getattr(food, "upc", None))
                    if food.brand and food.brand.name:
                        set_html("brand_name", food.brand.name)
                    if getattr(food, "ingredients", None):
                        ing_names = ", ".join(sorted({i.name for i in food.ingredients if i and i.name})[:10])
                        set_html("ingredient_names", ing_names)
                    if hl:
                        d["highlights"] = hl
                items.append(d)

            return jsonify({
                "items": items,
                "page": pagination.page,
                "page_count": pagination.pages,
                "page_size": page_size,
                "count": pagination.total,
            })

        base = Food.query.options(
            selectinload(Food.brand).load_only(Brand.id, Brand.name),
            selectinload(Food.ingredients).load_only(Ingredient.id, Ingredient.name),
        )

        if filters:
            base = base.filter(and_(*filters))

        base = base.outerjoin(harm_sub, harm_sub.c.food_id == Food.id)

        if sort_by == "name":
            name_key = func.lower(Food.name)
            if sort_order == "desc":
                base = base.order_by(name_key.desc(), Food.name.asc())
            else:
                base = base.order_by(name_key.asc(), Food.name.asc())

        elif sort_by == "id":
            base = base.order_by(Food.id.desc() if sort_order == "desc" else Food.id.asc())
        elif sort_by == "calories":
            base = base.order_by(cal_expr.asc() if sort_order == "asc" else cal_expr.desc(), Food.name.asc())
        elif sort_by == "harmful_count":
            base = base.order_by(
                harm_count_expr.asc() if sort_order == "asc" else harm_count_expr.desc(),
                Food.name.asc()
            )
        else:
            base = base.order_by(Food.name.asc())

        page = request.args.get("page", default=1, type=int)
        page_size = request.args.get("page_size", default=24, type=int)
        pagination = base.paginate(page=page, per_page=page_size, error_out=False)

        harmfulIDs = {row.ingredient_id for row in HarmfulIngredient.query.with_entities(HarmfulIngredient.ingredient_id).all()}
        items, terms, want_hl = [], _split_terms(q), _want_highlight()
        for f in pagination.items:
            d = f.to_summary()
            raw_harmful_names = d.get("harmfulIngredients") or d.get("harmful_ingredients") or []
            d["harmful_ingredients"] = [
                {"id": ing.id, "name": ing.name}
                for ing in f.ingredients if ing.id in harmfulIDs
            ]
            d["characteristics"] = f.characteristics or []
            d["nutritional_value"] = f.nutritional_value or {}
            d["ingredients_text"] = f.ingredients_text
            d["harmfulIngredientNames"] = raw_harmful_names
            d["harmfulIngredients"] = raw_harmful_names
            if want_hl and terms:
                hl = {}
                def set_html(k, v):
                    s = _make_highlights(v, terms)
                    if s:
                        d[f"{k}_html"] = s
                        hl[k] = s
                set_html("name", f.name or "")
                set_html("ingredients_text", getattr(f, "ingredients_text", None))
                set_html("category", getattr(f, "category", None))
                set_html("serving_size", getattr(f, "serving_size", None))
                set_html("upc", getattr(f, "upc", None))
                if f.brand and f.brand.name:
                    set_html("brand_name", f.brand.name)
                if getattr(f, "ingredients", None):
                    ing_names = ", ".join(sorted({i.name for i in f.ingredients if i and i.name})[:10])
                    set_html("ingredient_names", ing_names)
                if hl:
                    d["highlights"] = hl
            items.append(d)

        return jsonify({
            "items": items,
            "page": pagination.page,
            "page_count": pagination.pages,
            "page_size": page_size,
            "count": pagination.total,
        })
    except Exception as e:
        current_app.logger.exception("/foods failed")
        return {"error": f"Internal Server Error: {str(e)}"}, 500

@api.get("/foods/<int:food_id>")
def get_food(food_id):
    try:
        f = Food.query.get_or_404(food_id)
        data = f.to_dict(include_brand=True, include_ingredients=True)
        raw_harmful_names = data.get("harmfulIngredients") or data.get("harmful_ingredients") or []
        harmful = []
        for ing in f.ingredients:
            hi = HarmfulIngredient.query.filter_by(ingredient_id=ing.id).first()
            if hi:
                harmful.append(hi.to_dict())
        data["harmful_ingredients"] = harmful
        data["harmfulIngredientNames"] = raw_harmful_names
        data["harmfulIngredients"] = raw_harmful_names
        return jsonify(data)
    except Exception:
        current_app.logger.exception("/foods/<id> failed")
        return {"error": "Internal Server Error"}, 500

@api.get("/ingredients")
def list_ingredients():
    try:
        q = request.args.get("q", type=str)
        used_in_foods = _as_bool(request.args.get("used_in_foods") or request.args.get("usedInFoods"))
        raw_sort_by = request.args.get("sort_by") or request.args.get("sortBy") or request.args.get("sort") or ("relevance" if (q and q.strip()) else "name")
        raw_sort_order = request.args.get("sort_order") or request.args.get("sortOrder") or request.args.get("order") or ("desc" if str(raw_sort_by).lower().startswith("relevance") else "asc")
        sort_by, sort_order = _normalize_sort(raw_sort_by, raw_sort_order, has_relevance=bool(q and q.strip()))

        qn = (q or "").strip()

        if qn:
            I = aliased(Ingredient, name="I")
            H = aliased(HarmfulIngredient, name="H")
            text_expr = _harm_text_expr(I, H)
            if _is_postgres():
                vec_expr  = func.to_tsvector('english', text_expr)
                phrase_q = func.phraseto_tsquery('english', func.unaccent(func.lower(qn)))
                all_q    = func.plainto_tsquery('english', func.unaccent(func.lower(qn)))
                terms    = _split_terms(qn)
                any_q    = (func.to_tsquery('english', ' | '.join(terms)) if terms else None)
                phrase_hit = vec_expr.op('@@')(phrase_q)
                all_hit    = vec_expr.op('@@')(all_q)
                any_hit    = vec_expr.op('@@')(any_q) if any_q is not None else literal(False)
                sim_phrase = func.similarity(text_expr, func.unaccent(func.lower(qn)))
                term_sims  = [func.similarity(text_expr, func.unaccent(func.lower(t))) for t in terms] or [literal(0.0)]
                sim_any    = func.greatest(*term_sims)
            else:
                vec_expr = None
                phrase_q = None
                all_q = None
                any_q = None
                terms = _split_terms(qn)
                phrase_hit = literal(False)
                all_hit = literal(False)
                any_hit = literal(False)
                sim_phrase = literal(0.0)
                sim_any = literal(0.0)

            px_ors = [ _prefix_or_wordstart(t, I.name, H.category, H.why_harmful, H.use_case, H.description) for t in terms ] if terms else []
            like_pat = f"%{qn}%"
            like_all = text_expr.ilike(like_pat)
            cond = or_(
                phrase_hit, all_hit, any_hit,
                sim_phrase > 0.10,
                sim_any    > 0.20,
                like_all,
                *(px_ors or [literal(False)])
            )

            if _is_postgres():
                r_phrase = func.ts_rank_cd(vec_expr, phrase_q)
                r_all    = func.ts_rank_cd(vec_expr, all_q)
                r_any    = (func.ts_rank(vec_expr, any_q) if any_q is not None else literal(0.0))
                score    = 10.0*r_phrase + 5.0*r_all + 2.0*r_any + 1.0*sim_phrase + 0.9*sim_any
            else:
                score = literal(0.0)

            sub = (
                db.session.query(
                    I.id.label("ing_id"),
                    score.label("score"),
                    func.row_number().over(
                        partition_by=I.id,
                        order_by=(desc(score), asc(I.name))
                    ).label("rn")
                )
                .select_from(I)
                .outerjoin(H, H.ingredient_id == I.id)
                .filter(cond)
            ).subquery("ranked_ing")

            query = (
                db.session.query(Ingredient, sub.c.score)
                .join(sub, sub.c.ing_id == Ingredient.id)
                .filter(sub.c.rn == 1)
                .options(
                    selectinload(Ingredient.foods).load_only(Food.id, Food.name, Food.brand_id),
                    selectinload(Ingredient.brands).load_only(Brand.id, Brand.name),
                )
            )
            if used_in_foods:
                query = query.join(Ingredient.foods).distinct(Ingredient.id)

            if sort_by == "relevance":
                query = query.order_by(desc(sub.c.score), Ingredient.name.asc())

            elif sort_by == "name":
                name_key = func.lower(Ingredient.name)
                if sort_order == "desc":
                    query = query.order_by(name_key.desc(), Ingredient.name.asc())
                else:
                    query = query.order_by(name_key.asc(), Ingredient.name.asc())

            elif sort_by == "id":
                query = query.order_by(
                    Ingredient.id.desc() if sort_order == "desc" else Ingredient.id.asc()
                )

            elif sort_by == "food_count":
                food_count = func.count(Food.id)
                query = (
                    query.outerjoin(Ingredient.foods)
                         .group_by(Ingredient.id, sub.c.score)
                         .order_by(
                             food_count.asc() if sort_order == "asc" else food_count.desc(),
                             Ingredient.name.asc()
                         )
                )

            elif sort_by == "brand_count":
                brand_count = func.count(Brand.id)
                query = (
                    query.outerjoin(Ingredient.brands)
                         .group_by(Ingredient.id, sub.c.score)
                         .order_by(
                             brand_count.asc() if sort_order == "asc" else brand_count.desc(),
                             Ingredient.name.asc()
                         )
                )

            else:
                query = query.order_by(desc(sub.c.score), Ingredient.name.asc())

            page = request.args.get("page", default=1, type=int)
            page_size = request.args.get("page_size", default=24, type=int)
            pagination = query.paginate(page=page, per_page=page_size, error_out=False)

            ids = [i.id for (i, _) in pagination.items]
            harmful_map = {}
            if ids:
                hrows = HarmfulIngredient.query.filter(HarmfulIngredient.ingredient_id.in_(ids)).all()
                harmful_map = {h.ingredient_id: h.to_dict() for h in hrows}

            items, terms2, want_hl = [], _split_terms(qn), _want_highlight()
            for ing, scr in pagination.items:
                harm = harmful_map.get(ing.id)
                d = ing.to_summary(harm) if hasattr(ing, "to_summary") else ing.to_dict()
                d["is_harmful"] = bool(harm)
                d["media"] = (harm.get("media") if harm and isinstance(harm, dict) else None) or d.get("media")
                d["image"] = _first_image(d.get("media"))
                d["score"] = float(scr) if scr is not None else None

                if want_hl and terms2:
                    hl = {}
                    def add(k, v):
                        s = _make_highlights(v, terms2) if v else None
                        if s:
                            d[f"{k}_html"] = s
                            hl[k] = s
                    add("name", ing.name)
                    if harm:
                        add("category", harm.get("category"))
                        add("why_harmful", harm.get("why_harmful") or harm.get("whyHarmful"))
                        add("use_case", harm.get("use_case") or harm.get("useCase"))
                        add("description", harm.get("description"))
                        add("alternatives", harm.get("alternatives"))
                        add("specific_foods", harm.get("specific_foods") or harm.get("specificFoods"))
                    if hl:
                        d["highlights"] = hl
                items.append(d)

            return jsonify({
                "items": items,
                "page": pagination.page,
                "page_count": pagination.pages,
                "page_size": page_size,
                "count": pagination.total,
            })

        query = Ingredient.query.options(
            selectinload(Ingredient.foods).load_only(Food.id, Food.name, Food.brand_id),
            selectinload(Ingredient.brands).load_only(Brand.id, Brand.name),
        )
        if used_in_foods:
            query = query.join(Ingredient.foods).distinct(Ingredient.id)

        if sort_by == "name":
            name_key = func.lower(Ingredient.name)
            if sort_order == "desc":
                query = query.order_by(name_key.desc(), Ingredient.name.asc())
            else:
                query = query.order_by(name_key.asc(), Ingredient.name.asc())

        elif sort_by == "food_count":
            query = query.outerjoin(Ingredient.foods)\
                         .group_by(Ingredient.id)\
                         .order_by(func.count(Food.id).desc() if sort_order == "desc" else func.count(Food.id).asc())
        elif sort_by == "brand_count":
            query = query.outerjoin(Ingredient.brands)\
                         .group_by(Ingredient.id)\
                         .order_by(func.count(Brand.id).desc() if sort_order == "desc" else func.count(Brand.id).asc())
        elif sort_by == "id":
            query = query.order_by(Ingredient.id.desc() if sort_order == "desc" else Ingredient.id.asc())
        else:
            query = query.order_by(Ingredient.name.asc())

        page = request.args.get("page", default=1, type=int)
        page_size = request.args.get("page_size", default=24, type=int)
        pagination = query.paginate(page=page, per_page=page_size, error_out=False)

        ids = [i.id for i in pagination.items]
        harmful_map = {}
        if ids:
            hrows = HarmfulIngredient.query.filter(HarmfulIngredient.ingredient_id.in_(ids)).all()
            harmful_map = {h.ingredient_id: h.to_dict() for h in hrows}

        items = []
        for ing in pagination.items:
            harm = harmful_map.get(ing.id)
            d = ing.to_summary(harm) if hasattr(ing, "to_summary") else ing.to_dict()
            d["is_harmful"] = bool(harm)
            d["media"] = (harm.get("media") if harm and isinstance(harm, dict) else None) or d.get("media")
            d["image"] = _first_image(d.get("media"))
            items.append(d)

        return jsonify({
            "items": items,
            "page": pagination.page,
            "page_count": pagination.pages,
            "page_size": page_size,
            "count": pagination.total,
        })
    except Exception as e:
        current_app.logger.exception("/ingredients failed")
        return {"error": f"Internal Server Error: {e}"}, 500

@api.get("/ingredients/<int:ingredient_id>")
def get_ingredient(ingredient_id):
    try:
        ing = Ingredient.query.get_or_404(ingredient_id)
        data = ing.to_dict()
        foods = [f.to_dict(include_brand=True) for f in ing.foods[:2000]]
        data["foods"] = foods
        hi = HarmfulIngredient.query.filter_by(ingredient_id=ing.id).first()
        if hi:
            harm = hi.to_dict()
            data["whyHarmful"] = harm.get("why_harmful")
            data["useCase"] = harm.get("use_case")
            data["overconsumption"] = harm.get("overconsumption")
            data["whereProduced"] = harm.get("where_produced")
            data["alternatives"] = harm.get("alternatives")
            data["specificFoods"] = harm.get("specificFoods")
            data["media"] = harm.get("media")
        return jsonify(data)
    except Exception:
        current_app.logger.exception("/ingredients/<id> failed")
        return {"error": "Internal Server Error"}, 500

@api.get("/search")
def global_search():
    q = (request.args.get("q") or "").strip()
    if not q:
        return jsonify({"foods": [], "brands": [], "ingredients": []})

    page_size = request.args.get("page_size", default=10, type=int)
    page_size = max(1, min(page_size, 50))

    qn = q

    f_score, f_matched, f_ph, f_ah, f_anyh, f_sim_p, f_sim_t = _relevance_score_expr(Food, qn)
    f_text_expr, _ = _expr_text_vec_for(Food)

    f_like_pat = f"%{qn}%"
    f_like_any = or_(
        cast(Food.name, Text).ilike(f_like_pat),
        cast(Food.category, Text).ilike(f_like_pat),
        cast(Food.ingredients_text, Text).ilike(f_like_pat),
    )

    f_terms = _split_terms(qn)
    f_prefix_ors = []
    for t in f_terms:
        f_prefix_ors.append(_prefix_or_wordstart(t, Food.name))
        f_prefix_ors.append(_exists_prefix_brand(t))
        f_prefix_ors.append(_exists_prefix_ingredient(t))
    f_prefix_cond = or_(*f_prefix_ors) if f_prefix_ors else literal(False)

    f_cond = or_(
        f_ph, f_ah, f_anyh,
        f_sim_p > 0.10,
        f_sim_t > 0.20,
        f_like_any,
        f_prefix_cond,
    )

    food_q = (
        db.session.query(Food, f_score.label("score"), f_matched.label("matched"))
        .filter(f_cond)
        .order_by(desc(f_score), Food.name.asc())
        .limit(page_size)
        .options(
            selectinload(Food.brand).load_only(Brand.id, Brand.name),
            selectinload(Food.ingredients).load_only(Ingredient.id, Ingredient.name),
        )
    ).all()

    b_score, b_matched, b_ph, b_ah, b_anyh, b_sim_p, b_sim_t = _relevance_score_expr(Brand, qn)
    b_text_expr, _ = _expr_text_vec_for(Brand)

    b_like_pat = f"%{qn}%"
    b_like_any = or_(
        cast(Brand.name, Text).ilike(b_like_pat),
        cast(getattr(Brand, "description", None), Text).ilike(b_like_pat) if hasattr(Brand, "description") else literal(False),
        cast(getattr(Brand, "headquarters", None), Text).ilike(b_like_pat) if hasattr(Brand, "headquarters") else literal(False),
        cast(getattr(Brand, "parent_company", None), Text).ilike(b_like_pat) if hasattr(Brand, "parent_company") else literal(False),
    )

    b_terms = _split_terms(qn)
    b_prefix_ors = []
    for t in b_terms:
        b_prefix_ors.append(_prefix_or_wordstart(
            t,
            Brand.name,
            getattr(Brand, "description", literal("")) if hasattr(Brand, "description") else literal(""),
            getattr(Brand, "headquarters", literal("")) if hasattr(Brand, "headquarters") else literal(""),
            getattr(Brand, "parent_company", literal("")) if hasattr(Brand, "parent_company") else literal(""),
        ))
    b_prefix_cond = or_(*b_prefix_ors) if b_prefix_ors else literal(False)

    b_cond = or_(
        b_ph, b_ah, b_anyh,
        b_sim_p > 0.10,
        b_sim_t > 0.20,
        b_like_any,
        b_prefix_cond,
    )

    brand_q = (
        db.session.query(Brand, b_score.label("score"), b_matched.label("matched"))
        .filter(b_cond)
        .order_by(desc(b_score), Brand.name.asc())
        .limit(page_size)
        .options(
            selectinload(Brand.foods).load_only(Food.id, Food.name),
            selectinload(Brand.ingredients).load_only(Ingredient.id, Ingredient.name),
        )
    ).all()

    I = aliased(Ingredient, name="I_gs")
    H = aliased(HarmfulIngredient, name="H_gs")

    ing_text_expr = _harm_text_expr(I, H)

    if _is_postgres():
        vec_expr = func.to_tsvector('english', ing_text_expr)
        phrase_q = func.phraseto_tsquery('english', func.unaccent(func.lower(qn)))
        all_q    = func.plainto_tsquery('english', func.unaccent(func.lower(qn)))
        terms    = _split_terms(qn)
        any_q    = func.to_tsquery('english', ' | '.join(terms)) if terms else None

        phrase_hit = vec_expr.op('@@')(phrase_q)
        all_hit    = vec_expr.op('@@')(all_q)
        any_hit    = vec_expr.op('@@')(any_q) if any_q is not None else literal(False)

        sim_phrase = func.similarity(ing_text_expr, func.unaccent(func.lower(qn)))
        term_sims  = [func.similarity(ing_text_expr, func.unaccent(func.lower(t))) for t in terms] or [literal(0.0)]
        sim_any    = func.greatest(*term_sims)

        r_phrase = func.ts_rank_cd(vec_expr, phrase_q)
        r_all    = func.ts_rank_cd(vec_expr, all_q)
        r_any    = func.ts_rank(vec_expr, any_q) if any_q is not None else 0.0
        i_score  = 10.0*r_phrase + 5.0*r_all + 2.0*r_any + 1.0*sim_phrase + 0.9*sim_any
    else:
        terms    = _split_terms(qn)
        phrase_hit = literal(False)
        all_hit    = literal(False)
        any_hit    = literal(False)
        sim_phrase = literal(0.0)
        sim_any    = literal(0.0)
        i_score    = literal(0.0)

    i_px_ors = [ _prefix_or_wordstart(t, I.name, H.category, H.why_harmful, H.use_case, H.description) for t in terms ] if terms else []
    i_like_pat = f"%{qn}%"
    i_like_all = ing_text_expr.ilike(i_like_pat)

    i_cond = or_(
        phrase_hit, all_hit, any_hit,
        sim_phrase > 0.10,
        sim_any    > 0.20,
        i_like_all,
        *(i_px_ors or [literal(False)]),
    )

    ing_sub = (
        db.session.query(
            I.id.label("ing_id"),
            i_score.label("score"),
            func.row_number().over(
                partition_by=I.id,
                order_by=(desc(i_score), asc(I.name))
            ).label("rn")
        )
        .select_from(I)
        .outerjoin(H, H.ingredient_id == I.id)
        .filter(i_cond)
    ).subquery("ranked_ing_gs")

    ing_q = (
        db.session.query(Ingredient, ing_sub.c.score)
        .join(ing_sub, ing_sub.c.ing_id == Ingredient.id)
        .filter(ing_sub.c.rn == 1)
        .order_by(desc(ing_sub.c.score), Ingredient.name.asc())
        .limit(page_size)
        .options(
            selectinload(Ingredient.foods).load_only(Food.id, Food.name, Food.brand_id),
            selectinload(Ingredient.brands).load_only(Brand.id, Brand.name),
        )
    ).all()

    want_hl = _want_highlight()
    terms_all = _split_terms(qn)

    foods_out = []
    for f, score_val, why in food_q:
        d = f.to_summary()
        d["score"] = float(score_val) if score_val is not None else None
        d["matched"] = why
        d["type"] = "food"
        if want_hl and terms_all:
            hl = {}
            def set_html(k, v):
                s = _make_highlights(v, terms_all)
                if s:
                    d[f"{k}_html"] = s
                    hl[k] = s
            set_html("name", f.name or "")
            set_html("ingredients_text", getattr(f, "ingredients_text", None))
            set_html("category", getattr(f, "category", None))
            if f.brand and f.brand.name:
                set_html("brand_name", f.brand.name)
            if hl:
                d["highlights"] = hl
        foods_out.append(d)

    brands_out = []
    for b, score_val, why in brand_q:
        d = b.to_summary()
        d["score"] = float(score_val) if score_val is not None else None
        d["matched"] = why
        d["type"] = "brand"
        if want_hl and terms_all:
            hl = {}
            def set_html(k, v):
                s = _make_highlights(v, terms_all)
                if s:
                    d[f"{k}_html"] = s
                    hl[k] = s
            set_html("name", b.name or "")
            set_html("description", getattr(b, "description", None))
            set_html("headquarters", getattr(b, "headquarters", None))
            set_html("parent_company", getattr(b, "parent_company", None))
            if hl:
                d["highlights"] = hl
        brands_out.append(d)

    ing_ids = [i.id for (i, _) in ing_q]
    harmful_map = {}
    if ing_ids:
        hrows = HarmfulIngredient.query.filter(HarmfulIngredient.ingredient_id.in_(ing_ids)).all()
        harmful_map = {h.ingredient_id: h.to_dict() for h in hrows}

    ingredients_out = []
    for ing, score_val in ing_q:
        harm = harmful_map.get(ing.id)
        d = ing.to_summary(harm) if hasattr(ing, "to_summary") else ing.to_dict()
        d["score"] = float(score_val) if score_val is not None else None
        d["type"] = "ingredient"
        d["is_harmful"] = bool(harm)
        d["media"] = (harm.get("media") if harm and isinstance(harm, dict) else None) or d.get("media")
        d["image"] = _first_image(d.get("media"))

        if want_hl and terms_all:
            hl = {}
            def add(k, v):
                s = _make_highlights(v, terms_all) if v else None
                if s:
                    d[f"{k}_html"] = s
                    hl[k] = s
            add("name", ing.name)
            if harm:
                add("category", harm.get("category"))
                add("why_harmful", harm.get("why_harmful") or harm.get("whyHarmful"))
                add("use_case", harm.get("use_case") or harm.get("useCase"))
                add("description", harm.get("description"))
                add("alternatives", harm.get("alternatives"))
                add("specific_foods", harm.get("specific_foods") or harm.get("specificFoods"))
            if hl:
                d["highlights"] = hl

        ingredients_out.append(d)

    return jsonify({
        "q": qn,
        "foods": foods_out,
        "brands": brands_out,
        "ingredients": ingredients_out,
    })

@api.get("/diag")
def diag():
    try:
        url = str(db.engine.url).replace(db.engine.url.password or "", "****")
        brands = db.session.execute(sql_text("select count(*) from brands")).scalar()
        foods  = db.session.execute(sql_text("select count(*) from foods")).scalar()
        return {"engine": url, "brands": brands, "foods": foods}
    except Exception as e:
        return {"error": str(e)}, 500

@api.post("/images/enrich")
def images_enrich():
    try:
        payload = request.get_json(silent=True) or {}
        typ = (payload.get("type") or "").strip().lower()
        limit = payload.get("limit")
        if isinstance(limit, str):
            try:
                limit = int(limit)
            except ValueError:
                limit = None
        from .services.enrich import enrich_brand_images, enrich_ingredient_images, enrich_food_images
        updated = 0
        if typ == "brand":
            updated = enrich_brand_images(limit, logger=current_app.logger)
        elif typ == "ingredient":
            updated = enrich_ingredient_images(limit, logger=current_app.logger)
        elif typ == "food":
            updated = enrich_food_images(limit, logger=current_app.logger)
        else:
            updated += enrich_brand_images(limit, logger=current_app.logger)
            updated += enrich_ingredient_images(limit, logger=current_app.logger)
            updated += enrich_food_images(limit, logger=current_app.logger)
        return {"updated": updated}
    except Exception:
        current_app.logger.exception("/images/enrich failed")
        return {"error": "Internal Server Error"}, 500

@api.post("/off/foods")
def ingest_off_foods():
    try:
        from .ingest.off import ingest_from_off_search
    except ImportError:
        ingest_from_off_search = None
    if ingest_from_off_search is None:
        return {"error": "Ingest functionality not available due to missing dependencies"}, 503

    payload = request.get_json(silent=True) or {}
    qtext = payload.get("q") or request.args.get("q") or ""
    try:
        page_size = int(payload.get("page_size") or request.args.get("page_size") or 24)
    except ValueError:
        page_size = 24
    page_size = max(1, min(page_size, 24))
    try:
        pages = int(payload.get("pages") or request.args.get("pages") or 8)
    except ValueError:
        pages = 8
    pages = max(1, min(pages, 24))

    harmful_map = {}
    try:
        repo_root = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
        candidates = [
            os.path.join(repo_root, "snacktruth-app", "public", "harmfulIngredients.json"),
            os.path.join(repo_root, "snacktruth-backend", "app", "data", "harmfulIngredients.json"),
        ]
        for p in candidates:
            if os.path.exists(p):
                with open(p, "r", encoding="utf-8") as f:
                    arr = json.load(f)
                    for row in arr:
                        k = (row.get("cleanName") or row.get("name") or "").strip().lower()
                        if k:
                            harmful_map[k] = row
                break
    except Exception as e:
        current_app.logger.warning("Failed loading harmful map: %s", e)

    current_app.logger.info("ingest_off_foods start q=%r page_size=%d pages=%d db=%s", qtext, page_size, pages, db.engine.url)
    stored = ingest_from_off_search(qtext, page_size, pages, current_app.logger, harmful_map)
    return jsonify([g.to_dict() for g in stored])
