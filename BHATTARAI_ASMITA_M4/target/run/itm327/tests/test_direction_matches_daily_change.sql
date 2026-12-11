select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      -- Business rule: DIRECTION must agree with DAILY_CHANGE.
-- UP => DAILY_CHANGE > 0, DOWN => DAILY_CHANGE < 0, FLAT => DAILY_CHANGE = 0.
-- Returns violating rows; zero rows = pass.
select SYMBOL, TRADE_DATE, OPEN, CLOSE, DAILY_CHANGE, DIRECTION
from PROJECT_DB.MODELED.fct_daily_stocks_BHATTARAI_A
where (DIRECTION = 'UP'   and DAILY_CHANGE <= 0)
   or (DIRECTION = 'DOWN' and DAILY_CHANGE >= 0)
   or (DIRECTION = 'FLAT' and DAILY_CHANGE <> 0)
   or DIRECTION is null
      
    ) dbt_internal_test