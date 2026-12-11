-- Business rule: a stock's close can never be above its all-time high,
-- so PCT_FROM_ATH must always be zero or negative.
-- Returns violating rows; zero rows = pass.
select SYMBOL, TRADE_DATE, CLOSE, ALL_TIME_HIGH, PCT_FROM_ATH
from {{ ref('stock_news_daily') }}
where PCT_FROM_ATH > 0