
  
    

        create or replace transient table PROJECT_DB.MODELED.stock_news_daily_BHATTARAI_A
         as
        (-- ============================================================
-- stock_news_daily
-- DA Mart: daily stock performance enriched with news coverage
-- Grain: SYMBOL + TRADE_DATE
-- Sources: PROJECT_DB.MODELED.fct_daily_stocks_BHATTARAI_A, PROJECT_DB.MODELED.dim_news_BHATTARAI_A,
--          PROJECT_DB.MODELED.dim_symbols_BHATTARAI_A, PROJECT_DB.MODELED.dim_date_BHATTARAI_A
-- Client: Data Analyst — queried in SQL and BI tools
-- ============================================================
--
-- This mart answers: "What happened in the market yesterday,
-- was it news-driven, and where does each stock sit relative
-- to its historical performance?"
--
-- COLUMNS TO BUILD:
--
--   From fct_daily_stocks:
--     SYMBOL, TRADE_DATE
--     OPEN, HIGH, LOW, CLOSE, VOLUME
--     DAILY_RANGE, DAILY_CHANGE, PCT_CHANGE, DIRECTION
--
--   From dim_news (aggregated to SYMBOL + DATE grain in a CTE):
--     NEWS_ARTICLE_COUNT  — total articles for this symbol today
--     HEADLINES           — all headlines concatenated as a string
--
--   From dim_symbols (joined on SYMBOL):
--     ALL_TIME_HIGH, ALL_TIME_LOW, AVG_CLOSE_PRICE
--
--   Calculated in this mart:
--     PCT_FROM_ATH  — how far today's close is from the all-time high
--                     always zero or negative — a singular test in
--                     Sprint 6 will verify this
--
-- GRAIN HINT:
--   dim_news is at article grain — one row per article.
--   You must aggregate it to SYMBOL + DATE grain in a CTE
--   before joining to fct_daily_stocks.
--   See models/marts/README.md for the CTE pattern.
--
-- JOIN HINT:
--   Use LEFT JOINs so stocks with no news that day and symbols
--   with no dimension record are not dropped from your results.
--
-- ============================================================

-- TODO: Write your CTEs and SELECT statement below
WITH news_by_day AS (
    -- dim_news is one row per article; collapse it to SYMBOL + DATE grain
    SELECT
        SYMBOL,
        DATE_KEY,
        COUNT(*) AS NEWS_ARTICLE_COUNT,
        LISTAGG(HEADLINE, ' | ') WITHIN GROUP (ORDER BY PUBLISHED_AT) AS HEADLINES
    FROM PROJECT_DB.MODELED.dim_news_BHATTARAI_A
    GROUP BY SYMBOL, DATE_KEY
)

SELECT
    -- Grain: one row per SYMBOL + TRADE_DATE
    f.SYMBOL,
    f.TRADE_DATE,

    -- Daily price performance
    f.OPEN,
    f.HIGH,
    f.LOW,
    f.CLOSE,
    f.VOLUME,
    f.DAILY_RANGE,
    f.DAILY_CHANGE,
    f.PCT_CHANGE,
    f.DIRECTION,

    -- News coverage that day (0 if no news)
    COALESCE(n.NEWS_ARTICLE_COUNT, 0) AS NEWS_ARTICLE_COUNT,
    n.HEADLINES,

    -- Historical context from dim_symbols
    s.ALL_TIME_HIGH,
    s.ALL_TIME_LOW,
    s.AVG_CLOSE_PRICE,

    -- Distance from all-time high (always <= 0)
    ROUND(DIV0(f.CLOSE - s.ALL_TIME_HIGH, s.ALL_TIME_HIGH) * 100, 4) AS PCT_FROM_ATH

FROM PROJECT_DB.MODELED.fct_daily_stocks_BHATTARAI_A f
LEFT JOIN news_by_day n
    ON  f.SYMBOL     = n.SYMBOL
    AND f.TRADE_DATE = n.DATE_KEY
LEFT JOIN PROJECT_DB.MODELED.dim_symbols_BHATTARAI_A s
    ON  f.SYMBOL = s.SYMBOL
        );
      
  