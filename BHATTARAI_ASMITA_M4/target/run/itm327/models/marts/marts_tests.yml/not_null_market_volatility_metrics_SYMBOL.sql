select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
    



select SYMBOL
from PROJECT_DB.MODELED.market_volatility_metrics_BHATTARAI_A
where SYMBOL is null



      
    ) dbt_internal_test