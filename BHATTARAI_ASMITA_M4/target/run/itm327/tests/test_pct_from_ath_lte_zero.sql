select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      -- Business rule: a stock's close can never be above its all-time high,
-- so PCT_FROM_ATH must always be zero or negative.
-- Returns violating rows; zero rows = pass.
select SYMBOL, TRADE_DATE, CLOSE, ALL_TIME_HIGH, PCT_FROM_ATH
from PROJECT_DB.MODELED.stock_news_daily_BHATTARAI_A
where PCT_FROM_ATH > 0
      
    ) dbt_internal_test