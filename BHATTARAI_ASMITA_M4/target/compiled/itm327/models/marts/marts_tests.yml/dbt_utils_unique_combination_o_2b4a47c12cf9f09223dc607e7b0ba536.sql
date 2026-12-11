





with validation_errors as (

    select
        SYMBOL, TRADE_DATE
    from PROJECT_DB.MODELED.stock_news_daily_BHATTARAI_A
    group by SYMBOL, TRADE_DATE
    having count(*) > 1

)

select *
from validation_errors


