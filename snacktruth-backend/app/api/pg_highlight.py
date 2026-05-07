from sqlalchemy import text as sql_text

def pg_headline_snippet(session, text_column_sql, query_str):
    """
    text_column_sql: e.g., "foods.ingredients_text"
    query_str: raw user query string (we'll use plainto_tsquery)
    """
    sql = sql_text(f"""
        SELECT ts_headline(
            'simple',
            {text_column_sql},
            plainto_tsquery('simple', :q),
            'StartSel=<mark>,StopSel=</mark>,MaxFragments=2,MinWords=5,MaxWords=20'
        ) AS snippet
    """)
    row = session.execute(sql, {"q": query_str}).first()
    return row and row.snippet
